"""Short-lived, opt-in O5 session. Only fixed state labels leave the log reader."""
import json
import os
import shutil
import time
import subprocess as sp
import threading
from contextlib import contextmanager, nullcontext
from pathlib import Path

APP = Path("/maixapp/modelbest/current/apps/map_omni_cam2")
BUSY = Path("/maixapp/modelbest/run/busy")
RAM = Path("/run/qinglai-demo")
CFG = Path("/root/o5_config.json")


def running():
    return sp.run(["pidof", "o5-harness-rs"], stdout=sp.DEVNULL).returncode != 1


@contextmanager
def exclusive():
    if running():
        raise RuntimeError("Harness active")
    pid = str(os.getpid())
    with BUSY.open("x") as f:
        f.write(pid)
    try:
        yield
    finally:
        if BUSY.exists() and BUSY.read_text().strip() == pid and not running():
            BUSY.replace(Path("/root/qinglai/last-owner"))


def prepare(auto=False):
    if sp.run(["findmnt", "-n", "-o", "FSTYPE", "-T", "/run"],
              capture_output=True, text=True).stdout.strip() != "tmpfs":
        raise RuntimeError("RAM required")
    RAM.mkdir(mode=0o700, exist_ok=True)
    if RAM.is_symlink() or RAM.stat().st_uid or RAM.stat().st_mode & 0o077:
        raise RuntimeError("Unsafe runtime")
    work = RAM / (("watch-" if auto else "") + APP.resolve().parents[1].name)
    if not (work / ".complete").exists():
        shutil.copytree(APP, work, dirs_exist_ok=True)
        for name in ("o5-harness-rs", "o5-axera-capture", "o5-hwref-capture"):
            (work / name).chmod(0o700)
        (work / ".complete").touch()
    cfg = json.loads(CFG.read_text())
    f = cfg["foreground"]
    if f.get("apiKey") or f["protocolVersion"] != "5" or f["omniMode"] != "video" or f["mode"] != "omni":
        raise RuntimeError("Check config")
    if not Path("/root/.config/modelbest/binding.json").is_file():
        raise RuntimeError("Binding missing")
    f["autoStartSession"] = True
    cfg["foregroundMemory"]["enabled"] = cfg["background"]["enabled"] = False
    cfg["audio"].update(micDebugDump=False, echoDebugDump=False, echoTrace=False,
                        maxSessionMinutes=2, outputVolume=32)
    if auto:
        _,sep,tail = f["taskPrompt"].partition("每次一两句")
        if not sep:
            raise ValueError("Check prompt")
        f["taskPrompt"] = ("你是青来民宿前台管家小青。本地已经迎宾。安静等候提问，"
                           "不要主动说话或重复欢迎语，不辨认身份、不描述外貌。"+sep+tail)
        cfg["audio"]["maxSessionMinutes"] = 0
        cfg["video"].update(width=512,height=384,hmirror=False,vflip=False)
        feeder = work / "feeder_camera.py"
        if feeder.is_symlink():
            raise ValueError("Unsafe feeder")
        shutil.copyfile(Path(__file__).with_name("relay.py"),feeder)
        feeder.chmod(0o700)
        cfg["device"]["cameraFeederPath"] = str(feeder)
    cfg["log"].update(level="info", file="/dev/stderr")
    # Prevent arbitrary model-selected URLs or tools in the home demo.
    tools=cfg["tools"]["custom"]
    if tools.get("mcp") or [t["url"] for t in tools["http"]] != ["http://127.0.0.1:8000/lookup"]:
        raise RuntimeError("Check tool routing")
    from urllib.parse import urlsplit
    endpoint=urlsplit(f["endpoint"])
    if endpoint.scheme!="wss" or endpoint.hostname!="api.modelbest.cn":
        raise RuntimeError("Check MAP endpoint")
    (work / "session.json").write_text(json.dumps(cfg, ensure_ascii=False))
    return work



def unit_command(work, unit, args):
    # Never launch O5 inside launcher.service. No on-disk unit or startup change.
    return ["systemd-run", "--quiet", "--wait", "--pipe", "--collect",
            "--unit="+unit, "--working-directory="+str(work),
            "--property=RuntimeMaxSec=120s", "--property=TimeoutStopSec=3s",
            "--property=KillMode=mixed", "--property=KillSignal=SIGINT",
            "--property=LimitCORE=0", "--property=UMask=0077",
            "--property=BindsTo=launcher.service", "--property=After=launcher.service",
            "--property=ReadOnlyPaths=/root /maixapp",
            "--setenv=PYTHONDONTWRITEBYTECODE=1",
            "--setenv=LD_LIBRARY_PATH=/usr/local/lib:/usr/lib:/opt/lib:/opt/usr/lib:/soc/lib",
            "/bin/sh","-ec",
            'if grep -q launcher.service /proc/self/cgroup; then exit 78; fi; exec "$@"',
            "qinglai", *args]


def stop_unit(unit):
    try:
        sp.run(["systemctl","stop","--no-block",unit],stdout=sp.DEVNULL,
               stderr=sp.DEVNULL,timeout=1)
    except (OSError,sp.TimeoutExpired):
        pass


class Voice:
    def __init__(self):
        self.status = "待机"
        self.unit = None
        self.relay = None
        self.last_io = 0
        self.thread = None
        self.cancel = threading.Event()

    def active(self):
        return self.thread is not None and self.thread.is_alive()

    def stale(self,now):
        return now-self.last_io > 120

    def start(self):
        if self.active():
            return
        self.status = "连接中"
        self.cancel.clear()
        self.last_io = time.monotonic()
        self.unit = f"qinglai-voice-{os.getpid()}-{time.monotonic_ns()}.service"
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _run(self):
        try:
            with (nullcontext() if self.relay else exclusive()):
                work = prepare(True) if self.relay else prepare()
                if self.cancel.is_set():
                    return
                args = [str(work/"o5-harness-rs"),"--config",str(work/"session.json"),
                        "--headless","--log-file","/dev/stderr"]
                if self.relay:
                    # Never leave a headless microphone running after the UI dies.
                    args = ["/usr/bin/python3",str(work/"feeder_camera.py"),
                            "--guard", str(os.getpid()), *args]
                cmd = unit_command(work,self.unit,args)
                if self.relay:
                    cmd[cmd.index("--property=RuntimeMaxSec=120s")] = "--property=RuntimeMaxSec=infinity"
                    cmd.insert(1,"--setenv=QL_RELAY="+self.relay)
                with sp.Popen(cmd,stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT) as child:
                    if self.cancel.is_set():
                        stop_unit(self.unit)
                    for line in child.stdout:
                        self.last_io = time.monotonic()
                        line = line.lower()
                        if b"session.created" in line or b"session.queue_done" in line:
                            self.status = "已连接"
                        elif b"tool_result" in line or b"function_call" in line:
                            self.status = "查资料"
                        elif b"response.audio.delta" in line:
                            self.status = "有语音"
                        elif b"queue_position" in line:
                            self.status = "排队中"
                        elif b"status: 429" in line or b"http 429" in line:
                            self.status = "请求受限"
                        elif b"connection refused" in line or b"connect failed" in line:
                            self.status = "请查网络"
                    rc = child.wait()
                    if self.status not in ("请求受限","请查网络"):
                        self.status = "已结束" if rc in (0,124) else "连接中断"
        except Exception:
            self.status = "启动失败"
        finally:
            if self.cancel.is_set():
                self.status = "已停止"

    def request_stop(self):
        self.cancel.set()
        if self.active() and self.status != "停止中":
            self.status = "停止中"
            threading.Thread(target=self._cancel_unit, args=(self.unit,self.thread),daemon=True).start()

    def _cancel_unit(self, unit, thread):
        # Recheck to cover a stop tap during systemd-run registration.
        for _ in range(10):
            if not thread.is_alive():
                return
            stop_unit(unit)
            thread.join(.25)

    def stop(self):
        self.request_stop()
        if self.thread:
            self.thread.join(5)
            if self.active():
                stop_unit(self.unit)
