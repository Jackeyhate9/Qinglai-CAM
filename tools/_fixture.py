"""Offline fixture for the packaged app. Only run with tools/selfcheck.py."""
import os,json,socket,time,threading,http.client,subprocess,sys
from pathlib import Path
from unittest.mock import patch
from contextlib import nullcontext
from PIL import Image
import service,voice,photo,desk
from daily import Daily
root=Path.cwd()/"fixtures"
root.mkdir(mode=0o700)
data=service.knowledge()
def post(obj,code=200):
    conn=http.client.HTTPConnection(*server.server_address,timeout=2)
    try:
        conn.request("POST","/lookup",json.dumps(obj),{"Content-Type":"application/json"})
        res=conn.getresponse()
        assert res.status==code
        return res.read().decode()
    finally:
        conn.close()
stats=Daily(None if os.name=="nt" else root/"isolated-stats")
class Test(service.Handler):
    pass
Test.stats=stats
with service.HTTPServer(("127.0.0.1",0),Test) as server,patch.object(service,"ROOT",root):
    t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
    file=root/"kb.json"
    file.write_text(json.dumps(data),encoding="utf8")
    assert "12:00" in post({"topic":"hours"})
    data["hours"]=data["hours"].replace("12:00","11:30")
    file.write_text(json.dumps(data),encoding="utf8")
    assert "11:30" in post({"topic":"hours"})
    print("PASS same HTTP process 12:00 -> 11:30")
    marker="QINGLAI_PRIVATE_TEST"
    post({"topic":marker})
    post({"topic":"location","text":marker},400)
    raw=json.dumps({"data":stats.data}) if os.name=="nt" else (root/"isolated-stats/counts.json").read_text()
    info=json.loads(raw)["data"]
    assert marker not in raw and set(info)=={"hours","topics"} and info["topics"]=={"hours":2,"human":1} and sum(info["hours"])==3
    print("PASS daily",info["topics"],"hour bins",len(info["hours"]),"extra rejected")
    server.shutdown();t.join()
assert "12:00" in service.knowledge()["hours"]
d=desk.Desk(Daily(),3,False)
with patch.object(socket,"socket",side_effect=OSError("offline")),patch.object(voice,"exclusive",nullcontext),patch.object(voice,"prepare",return_value=root),patch.object(voice,"unit_command",return_value=[sys.executable,"-c","print('Connection refused');exit(1)"]):
    d.voice.start();d.voice.thread.join(4)
    assert d.voice.status=="请查网络",d.voice.status
    assert d.draw().size==(640,480)
    d.tap(349,348);d.tap(55,100)
    assert "12:00" in d.answer
    print("PASS simulated refusal, local contact screen and FAQ after failure")
card=photo.postcard(Image.new("RGB",(640,480),"#a89878"))
for pair in [(False,True),(True,False),(False,False)]:
    try:photo.save_approved(card,*pair)
    except PermissionError:pass
    else:raise AssertionError()
if os.name=="nt":
    print("PASS deny by default. Filesystem permission test requires Linux.")
    raise SystemExit(0)
def redirect(s):
    assert s=="/root/qinglai-postcards"
    return root/"save-sandbox"
with patch.object(photo,"Path",redirect):
    target=photo.save_approved(card,True,True)
with Image.open(target) as im:
    im.load();assert im.format=="PNG" and im.size==(1200,1600)
print("PASS save policy, synthetic PNG, path redirected to temporary directory",target.suffix)
assert json.loads((service.ROOT/"settings.json").read_text(encoding="utf8"))["allow_save"] is False
