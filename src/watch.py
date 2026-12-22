"""Local person gate. No tracking, frame archive or persistent event log."""
import os
import secrets
import socket
import struct
import subprocess
import threading
import time
from pathlib import Path
from voice import Voice, exclusive

class Gate:
    def __init__(self):
        self.enter = self.last = self.sent = None
        self.present = False

    def update(self, now, boxes):
        margin, height = (.12, .30) if self.present else (.20, .42)
        seen = any(o.class_id == 0 and o.score >= (.23 if self.present else .33)
                   and margin <= (o.x + o.w / 2) / 640 <= 1 - margin
                   and o.h >= height * 480 for o in boxes)
        if not seen:
            self.enter = None
            if self.present and now - self.last >= 12:
                self.present = False
            return False
        if self.last is None or now - self.last > .8:
            self.enter = now
        self.last = now
        if self.enter is None:
            self.enter = now
        if self.present or now - self.enter < 1:
            return False
        self.present = True
        if self.sent is not None and now - self.sent < 45:
            return False
        self.sent = now
        return True


class Watch:
    def __init__(self):
        self.thread = None
        self.cancel = threading.Event()
        self.status = "待机"
        self.voice = Voice()
        self.gate = Gate()
        self.greetings = 0
        self.frames = 0

    def active(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self):
        if self.active() or self.voice.active():
            return
        try:
            from maix import camera, image, nn  # signal handlers need main thread
        except Exception:
            self.status = "相机启动失败"
            return
        self.cancel.clear()
        self.status = "相机启动中"
        self.gate = Gate()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def request_stop(self):
        self.cancel.set()
        self.status = "停止中"

    def stop(self):
        self.request_stop()
        if self.thread:
            self.thread.join(7)

    def run(self):
        try:
            with exclusive(), socket.socket(socket.AF_UNIX) as listener:
                name = "qinglai-" + secrets.token_hex(16)
                listener.bind("\0" + name)
                listener.listen(1)
                listener.setblocking(False)
                self.voice.relay = name
                try:
                    while not self.cancel.is_set():
                        try:
                            self.monitor(listener)
                        except Exception:
                            self.status = "检测重试中"
                            self.gate.present = False
                            self.gate.enter = None
                            self.voice.stop()
                            self.cancel.wait(5)
                finally:
                    self.voice.stop()
        except Exception:
            self.status = "请退出其他对话"
        if self.cancel.is_set():
            self.status = "已停止"

    def monitor(self, listener):
        from maix import camera, image, nn
        model = nn.YOLO11("/root/models/yolo11s_pose.mud", dual_buff=False)
        cam = camera.Camera(640,480,image.Format.FMT_RGB888)
        conn = player = None
        voice = self.voice
        next_check = retry = started = 0
        delay = 2
        last_frame = time.monotonic()
        try:
            while not self.cancel.is_set():
                now = time.monotonic()
                frame = cam.read(block=False)
                if frame is None:
                    if now - last_frame > 4:
                        raise TimeoutError
                    self.cancel.wait(.02)
                    continue
                last_frame = now
                if now >= next_check:
                    next_check = now + .2
                    boxes = model.detect(frame, conf_th=.22, iou_th=.45)
                    greet = self.gate.update(now, boxes)
                    if greet and not self.cancel.is_set() and not voice.active() and player is None:
                        self.status = "欢迎光临"
                        player = subprocess.Popen(["aplay","-q","-D","plughw:0,1",
                            str(Path(__file__).with_name("welcome.wav"))],
                            stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                        play_start = now
                if player is not None:
                    if player.poll() is not None:
                        if player.returncode == 0:
                            self.greetings += 1
                        player = None
                    elif now - play_start > 8:
                        player.kill()
                        player.wait()
                        player = None
                if not self.gate.present:
                    if voice.active() and not voice.cancel.is_set():
                        voice.request_stop()
                    if conn:
                        conn.close()
                        conn = None
                    self.status = "待客中"
                    retry = started = 0
                    delay = 2
                elif player is None:
                    if not voice.active():
                        if conn:
                            conn.close()
                            conn = None
                        if started:
                            delay = 2 if now-started > 60 else min(60,delay*2)
                            retry, started = now+delay, 0
                        if now >= retry and not self.cancel.is_set():
                            voice.start()
                            started = now
                        else:
                            self.status = "重连中 · 请洽前台"
                    if voice.active():
                        self.status = voice.status
                        if not conn:
                            try:
                                peer,_ = listener.accept()
                                if struct.unpack("3i",peer.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]:
                                    peer.close()
                                else:
                                    conn = peer
                                    conn.settimeout(.3)
                            except BlockingIOError:
                                pass
                        if conn:
                            try:
                                data = frame.resize(512,384).to_bytes()
                                conn.sendall(struct.pack("<I",len(data))+data)
                                self.frames += 1
                            except OSError:
                                conn.close()
                                conn = None
                        if ((now-started > 35 and (not conn or voice.status in
                            ("连接中","请查网络","请求受限"))) or voice.stale(now)):
                            if not voice.cancel.is_set():
                                voice.request_stop()
                del frame
                self.cancel.wait(.06 if conn else .12)
        finally:
            if conn:
                conn.close()
            if player is not None and player.poll() is None:
                player.kill()
                player.wait()
            cam.close()
