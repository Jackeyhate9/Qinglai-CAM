import json
import os

import signal
import subprocess
import threading
import time
from pathlib import Path
import numpy as np
import ui
import photo
from watch import Watch
from voice import Voice, exclusive
from daily import Daily, runtime_stats
from service import HTTPServer, Handler, knowledge, lookup

ROOT=Path(__file__).resolve().parent

def chime():
    # Synthetic tones, no microphone or audio files.
    t=np.arange(14400)/48000
    tones=np.concatenate([np.sin(2*np.pi*f*t)*np.sin(np.pi*t/.3)**2 for f in (554,740)])
    pcm=np.repeat((4200*tones).astype("<i2"),2)
    with exclusive():
        subprocess.run(["aplay","-q","-D","plughw:0,1","-t","raw","-f","S16_LE",
                        "-r","48000","-c","2"],input=pcm.tobytes(),check=True,timeout=3)

class Desk:
    def __init__(self, stats, phase, saving):
        self.voice=Voice()
        self.watch=Watch()
        self.watching=False
        self.stats=stats
        self.phase=phase
        self.saving=saving
        self.view="home"
        self.card=None
        self.until=0
        self.topic="hours"
        self.answer=""
        self.previous=False
        self.closed=False
        self.note=""
        self.allowed=True
        self.idle=time.monotonic()+180

    def back(self):
        if self.view=="home":
            self.closed=True
        self.view="home"
        self.card=None

    def alert(self,text):
        self.note=text
        self.view="message"
        self.until=time.monotonic()+3

    def tap(self,x,y):
        self.idle=time.monotonic()+180
        if self.view=="preview":
            if ui.hit(ui.DONE,x,y):
                self.back()
            elif self.saving and ui.hit(ui.SAVE,x,y) and time.monotonic()<self.until:
                try:
                    photo.save_approved(self.card,self.saving,True)
                    self.alert("明信片已保存")
                except OSError:
                    self.alert("未能保存，请联系管家")
                finally:
                    self.card=None
            return
        if ui.hit(ui.BACK,x,y):
            self.back()
        elif self.view=="faq":
            for topic,box in ui.TOPIC_BOXES.items():
                if ui.hit(box,x,y):
                    self.topic=topic
                    self.answer=lookup(topic,self.stats if self.phase>=2 else None)
                    break
        elif self.view=="report" and ui.hit(ui.SWITCH,x,y):
            self.previous=not self.previous
        elif self.view=="consent":
            if ui.hit(ui.CANCEL,x,y):
                self.back()
            elif ui.hit(ui.AGREE,x,y):
                self.view="count"
                self.until=time.monotonic()+3
        elif self.view=="home":
            if self.watch.active():
                if ui.hit(ui.TALK,x,y):
                    self.watch.request_stop()
                return
            if ui.hit(ui.WATCH,x,y) and not self.voice.active():
                if self.allowed:
                    self.watch.start()
                    self.watching=True
                else:
                    self.alert("知识库端口已占用")
            elif ui.hit(ui.FAQ,x,y) and not self.voice.active():
                self.view="faq"
                self.topic=None
                self.answer=""
            elif ui.hit(ui.TALK,x,y):
                if self.voice.active():
                    self.voice.request_stop()
                elif self.allowed:
                    self.voice.start()
                else:
                    self.alert("知识库端口已占用")
            elif ui.hit(ui.SOUND,x,y):
                if self.voice.active():
                    self.voice.status="请先停止对话"
                    return
                try:
                    chime()
                    self.voice.status="试音结束"
                except Exception:
                    self.voice.status="试音失败"
            elif self.phase>=3 and ui.hit(ui.PHOTO,x,y):
                if self.voice.active():
                    self.voice.status="请先停止对话"
                else:
                    self.view="consent"
            elif self.phase>=2 and ui.hit(ui.REPORT,x,y):
                if self.voice.active():
                    self.voice.status="请先停止对话"
                else:
                    self.previous=False
                    self.view="report"

    def tick(self):
        now=time.monotonic()
        if self.watching or self.watch.active():
            self.watching=self.watch.active()
            self.idle=now+180
            self.voice.status=self.watch.status
        if now>=self.idle and not self.voice.active():
            self.closed=True
            return
        if self.view=="count" and now>=self.until:
            try:
                self.card=photo.postcard(photo.capture())
                self.view="preview"
                self.until=time.monotonic()+15
            except Exception:
                self.alert("相机暂不可用，请稍后再试")
        elif self.view in ("message","preview") and now>=self.until:
            self.back()

    def token(self):
        return (self.view,self.watch.active(),self.voice.status,self.voice.active(),self.stats.calls,
                self.previous,self.note,self.stats.day,self.topic,self.answer,
                int(self.until-time.monotonic()) if self.view=="count" else None)

    def draw(self):
        if self.view=="faq":
            return ui.questions(self.topic,self.answer)
        if self.view=="report":
            return ui.report(*self.stats.report(self.previous),self.previous)
        if self.view=="consent":
            return ui.consent(self.saving)
        if self.view=="count":
            return ui.message("准备拍照  "+str(max(1,int(self.until-time.monotonic())+1)))
        if self.view=="preview":
            return ui.preview(self.card,self.saving)
        if self.view=="message":
            return ui.message(self.note)
        return ui.home(self.voice.status,self.voice.active(),self.stats.calls,self.phase,self.watch.active())

def main():
    import resource
    from maix import display, image, app, touchscreen, key
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    settings=json.loads((ROOT/"settings.json").read_text())
    phase=settings["phase"]
    stats=runtime_stats() if phase>=2 else Daily()
    desk=Desk(stats,phase,settings.get("allow_save") is True)
    from voice import RAM
    RAM.mkdir(mode=0o700, exist_ok=True)
    if RAM.is_symlink() or RAM.stat().st_uid or RAM.stat().st_mode & 0o077:
        return
    Handler.stats=stats if phase>=2 else None
    server=None
    worker=None
    exit_key=threading.Event()
    signal.signal(signal.SIGTERM,lambda *_: exit_key.set())
    lcd=display.Display()
    keys=touch=None
    try:
        try:
            keys=key.Key(lambda code,state: exit_key.set() if state==1 and code!=116 else None)
        except Exception:
            pass
        try:
            touch=touchscreen.TouchScreen()
        except Exception:
            pass
        if keys is None and touch is None:
            return
        try:
            knowledge()
            server=HTTPServer(("127.0.0.1",8000),Handler)
            worker=threading.Thread(target=server.serve_forever,daemon=True)
            worker.start()
        except (OSError,ValueError):
            desk.allowed=False
            desk.voice.status="服务异常"
        pressed=True
        last=None
        next_tick=0
        refresh=0
        frame=None
        guard=time.monotonic()+.35
        while not app.need_exit() and not exit_key.is_set() and not desk.closed:
            if touch is not None:
                x,y,down=touch.read()
                if down and not pressed and time.monotonic()>=guard:
                    desk.tap(x,y)
                    guard=time.monotonic()+(1.0 if desk.view=="consent" else .30)
                pressed=bool(down)
            if desk.closed:
                break
            desk.tick()
            if time.monotonic()>=next_tick:
                stats.tick()
                next_tick=time.monotonic()+1
            token=desk.token()
            changed=token!=last
            if changed:
                frame=image.cv2image(np.array(desk.draw()),bgr=False,copy=True)
            if changed or time.monotonic()>=refresh:
                lcd.show(frame)
                refresh=time.monotonic()+.75
            if changed:
                last=token
                if Path("/run/qinglai-demo").is_dir():
                    try:
                        Path("/run/qinglai-demo/status").write_text(json.dumps(
                            [os.getpid(),desk.view,desk.voice.status,desk.voice.active() or desk.watch.active(),stats.calls],
                            ensure_ascii=False))
                    except OSError:
                        pass
            exit_key.wait(.035)
    finally:
        desk.card=None
        desk.watch.stop()
        desk.voice.stop()
        if server:
            if worker and worker.is_alive():
                server.shutdown()
            server.server_close()
        lcd.close()
