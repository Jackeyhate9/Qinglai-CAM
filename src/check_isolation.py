"""Board regression. No live session, microphone or camera."""
import os
import subprocess as sp
import sys
import time
from pathlib import Path
from unittest.mock import patch
from daily import Daily
from desk import Desk
import voice

def launcher():
    return sp.check_output(["pidof","launcher_daemon"]).strip()

def main():
    original=launcher()
    assert not voice.running() and not voice.BUSY.exists()
    assert sp.run(["systemctl","is-active","--quiet","launcher.service"]).returncode==0
    d=Desk(Daily(),3,False)
    command=voice.unit_command
    def fake(work,unit,args):
        assert "--headless" in args
        return command(work,unit,["/bin/sh","-ec",
            'grep -q qinglai-voice /proc/self/cgroup; echo session.created; sleep .7; exit 9'])
    with patch.object(voice,"unit_command",fake):
        d.tap(180,283)
        assert d.voice.active()
        d.draw()
        connected=False
        start=time.monotonic()
        while d.voice.active() and time.monotonic()-start<8:
            if d.voice.status=="已连接":
                connected=True
            time.sleep(.03)
        assert connected and not d.voice.active() and d.voice.status=="连接中断",d.voice.status
        assert launcher()==original
        d.tap(355,346)
        d.tap(42,100)
        assert d.view=="faq" and "12:00" in d.answer
        d.back()
        d.tap(180,283)
        d.tap(180,283)
        d.voice.stop()
        assert not d.voice.active()
    assert not voice.BUSY.exists() and launcher()==original
    print("PASS isolated service failure, FAQ after error, quick stop, same launcher PID",original)

if __name__=="__main__":
    main()
