from types import SimpleNamespace
from unittest.mock import patch
from watch import Gate
from daily import Daily
from desk import Desk

def person(x=220,h=300,score=.9,kind=0):
    return SimpleNamespace(x=x,w=120,h=h,score=score,class_id=kind)

def run():
    gate=Gate()
    for i in range(12):
        assert not gate.update(i*.2,[person(0),person(h=130),person(score=.28),person(kind=1)])
    assert not gate.update(3,[person()])
    assert not gate.update(3.4,[])
    hits=[i for i in range(20,432020) if gate.update(i/5,[person(),person(320)])]
    assert hits==[25]
    assert not gate.update(86414,[]) and gate.present
    assert not gate.update(86416,[]) and not gate.present
    assert sum(gate.update(i/5,[person()]) for i in range(432090,432101))==1
    assert not gate.update(86433,[]) and not gate.present
    assert not any(gate.update(i/5,[person()]) for i in range(432170,432400))
    assert gate.present
    desk=Desk(Daily(),3,False)
    with patch.object(desk.watch,"start") as start:
        desk.tap(540,35)
        start.assert_called_once()
    with patch.object(desk.watch,"active",return_value=True),patch.object(desk.watch,"request_stop") as stop:
        desk.idle=0
        desk.tick()
        assert not desk.closed and desk.draw().size==(640,480)
        desk.tap(300,440)
        assert desk.view=="home"
        desk.tap(210,285)
        stop.assert_called_once()
    from voice import Voice
    import time
    from unittest.mock import MagicMock
    child = MagicMock()
    child.__enter__.return_value=child
    child.stdout=[b"session.created"]
    child.wait.return_value=1
    from pathlib import Path
    voice=Voice()
    voice.unit="dry.service"
    voice.relay="test"
    with patch("voice.prepare",return_value=Path(".")),patch("voice.sp.Popen",return_value=child) as launch:
        voice._run()
        assert "--property=RuntimeMaxSec=infinity" in launch.call_args.args[0]
        assert voice.status=="连接中断" and voice.stale(time.monotonic()+121)
    print("PASS 24h simulated crowd, edges, departure, cooldown, idle and stop")

if __name__=="__main__":
    run()
