import datetime as dt
import json
import threading
import http.client
from daily import Daily,TZ,TOPICS
from service import Handler,HTTPServer,knowledge

def test_stats():
    now=[dt.datetime(2026,1,1,23,59,tzinfo=TZ)]
    stats=Daily(clock=lambda:now[0])
    for key in TOPICS:
        stats.record(key)
    stats.record("wifi")
    stats.record("sensitive-text")
    day,data=stats.report()
    assert len(data["top"])==10 and data["total"]==15 and data["peak"]==[23]
    assert "sensitive" not in json.dumps(data)
    now[0]+=dt.timedelta(minutes=1)
    stats.tick()
    assert stats.report(True)[1]==data and stats.report()[1]["total"]==0
    return day,data

def test_lookup():
    class Test(Handler):
        stats=Daily()
    with HTTPServer(("127.0.0.1",0),Test) as server:
        t=threading.Thread(target=server.serve_forever,daemon=True)
        t.start()
        try:
            for k,v in knowledge().items():
                conn=http.client.HTTPConnection(*server.server_address,timeout=3)
                conn.request("POST","/lookup",json.dumps(dict(topic=k)))
                assert conn.getresponse().read().decode()==v
                conn.close()
            assert Test.stats.calls==len(TOPICS)
        finally:
            server.shutdown()
            t.join()

if __name__=="__main__":
    test_stats()
    test_lookup()
    print("PASS 13 topics, HTTP counts, top 10, privacy, peak, midnight rollover")

def test_screen():
    from unittest.mock import patch
    from PIL import Image
    import desk,photo
    for phase in (1,2,3):
        d=desk.Desk(Daily(),phase,False)
        assert d.draw().size==(640,480)
        d.tap(530,420)
        assert d.view==("report" if phase>=2 else "home")
        if phase>=2:
            d.tap(550,40)
            assert d.previous
            d.tap(40,35)
        if phase<3:
            d.tap(320,440)
            assert d.view=="home"
    with patch("photo.capture",return_value=Image.new("RGB",(640,480),"#77aaaa")) as shot:
        d.tap(320,440)
        assert d.view=="consent"
        d.tap(100,380)
        assert d.view=="home"
        d.tap(320,440)
        d.tap(350,390)
        assert d.view=="count"
        d.tap(40,35)
        shot.assert_not_called()
        d.tap(320,440)
        d.tap(350,390)
        d.until=0
        d.tick()
        shot.assert_called_once()
        assert d.view=="preview" and d.card.size==(1200,1600)
        d.tap(403,425)
        assert d.view=="preview"
        d.until=0
        d.tick()
        assert d.view=="home" and d.card is None
    with patch.object(d.voice,"active",return_value=True):
        d.tap(320,440)
        assert d.view=="home" and d.voice.status=="请先停止对话"
    d.back()
    d.tap(40,35)
    assert d.closed
    for enabled,approved in [(False,True),(True,False),(False,False)]:
        try:
            photo.save_approved(None,enabled,approved)
        except PermissionError:
            continue
        raise AssertionError("unexpected save")

if __name__=="__main__":
    test_screen()
    print("PASS phases 1-3, consent, cancel, exclusion, preview expiry, save disabled, exit")
