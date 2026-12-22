import json, shutil, subprocess
from pathlib import Path
from service import ROOT, knowledge

def configure(c):
    f = c["foreground"]
    if f.get("apiKey") or c.get("background", {}).get("apiKey"):
        raise ValueError("Unexpected credential in example")
    f.update(protocolVersion="5", omniMode="video", mode="omni", autoStartSession=False,
             taskPrompt=(ROOT/"prompt.txt").read_text(encoding="utf8").strip())
    c.setdefault("foregroundMemory", {})["enabled"] = False
    c.setdefault("background", {})["enabled"] = False
    c.setdefault("log", {})["level"] = "warn"
    c["tools"]["custom"] = {"http": [{
        "name":"qinglai_lookup", "url":"http://127.0.0.1:8000/lookup",
        "description":"查青来民宿。location位置 hours入住退房时间 arrival入住流程发票 rooms房型价格 wifi网络 parking停车 projector投屏 facilities设施禁烟宠物 nearby交通便利店 food餐饮 extras延住寄存接送机 human未知或转人工 urgent紧急。",
        "foreground":True, "background":False, "timeoutSeconds":2,
        "parameters":{"type":"object","properties":{"topic":{"type":"string","enum":list(knowledge())}},
                      "required":["topic"],"additionalProperties":False}
    }], "mcp":[]}
    return c

if __name__ == "__main__":
    src = Path("/maixapp/modelbest/current/apps/map_omni_cam2/config.example.json")
    dst = Path("/root/o5_config.json")
    if subprocess.run(["pidof","o5-harness-rs"]).returncode != 1:
        raise SystemExit("Exit Harness first")
    configure(json.loads(src.read_text()))
    with src.open("rb") as template, dst.open("xb") as output:
        dst.chmod(0o600)
        shutil.copyfileobj(template, output)
    updated = configure(json.loads(dst.read_text()))
    tmp = dst.with_suffix(".qinglai-new")
    with tmp.open("x") as output:
        tmp.chmod(0o600)
        json.dump(updated, output, ensure_ascii=False, indent=2)
    tmp.replace(dst)
