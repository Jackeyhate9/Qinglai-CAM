"""Fixed categories only. No transcript, session identifier or individual timestamp."""
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
from threading import Lock
import subprocess

TZ = timezone(timedelta(hours=8))
TOPICS = dict(location="位置", hours="入住退房", arrival="入住发票", rooms="房型价格",
              wifi="无线网络", parking="停车", projector="投屏", facilities="设施规则",
              nearby="周边交通", food="餐饮", extras="增值服务", human="转人工", urgent="紧急")

def blank():
    return {"topics":{}, "hours":[0]*24}

def summary(data):
    hours=data["hours"]
    return {"total":sum(hours), "top":sorted(data["topics"].items(),key=lambda p:(-p[1],p[0]))[:10],
            "hours":hours.copy(), "peak":[i for i,v in enumerate(hours) if v and v==max(hours)]}

class Daily:
    def __init__(self, folder=None, clock=lambda:datetime.now(TZ)):
        self.folder=folder
        self.clock=clock
        self.lock=Lock()
        self.calls=0
        self.day=""
        self.data=blank()
        self.previous=None
        if folder:
            folder.mkdir(mode=0o700,exist_ok=True)
            if folder.is_symlink() or folder.stat().st_mode & 0o077:
                raise RuntimeError("Unsafe report path")
            if (folder/"counts.json").exists():
                state=json.loads((folder/"counts.json").read_text())
                self.day,self.data,self.previous=state["day"],state["data"],state["previous"]
        self.tick()

    def _save(self):
        if self.folder:
            tmp=self.folder/"counts.new"
            tmp.write_text(json.dumps(dict(day=self.day,data=self.data,previous=self.previous)))
            tmp.replace(self.folder/"counts.json")

    def _roll(self, now):
        day=now.date().isoformat()
        if self.day!=day:
            if self.day:
                self.previous=[self.day,summary(self.data)]
            self.day,self.data=day,blank()
            self._save()

    def tick(self):
        with self.lock:
            self._roll(self.clock())

    def record(self, topic):
        with self.lock:
            now=self.clock()
            self._roll(now)
            topic=topic if topic in TOPICS else "human"
            self.calls+=1
            counts=self.data["topics"]
            counts[topic]=counts.get(topic,0)+1
            self.data["hours"][now.hour]+=1
            self._save()

    def report(self, previous=False):
        with self.lock:
            self._roll(self.clock())
            if previous:
                return self.previous or ("暂无历史",summary(blank()))
            return self.day,summary(self.data)

def runtime_stats():
    if subprocess.check_output(["findmnt","-n","-o","FSTYPE","-T","/run"],text=True).strip()!="tmpfs":
        return Daily()
    return Daily(Path("/run/qinglai-reports"))
