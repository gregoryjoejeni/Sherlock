import time, threading, psutil, platform
from pathlib import Path

class MonitoringEngine:
    def __init__(self,store,interval=2):
        self.store,self.interval=store,interval
        self.stop_event=threading.Event(); self.thread=None; self.latest={}; self.callbacks=[]
        self.last_net=psutil.net_io_counters(); self.last_net_time=time.time()

    def subscribe(self,fn): self.callbacks.append(fn)
    def running(self): return bool(self.thread and self.thread.is_alive() and not self.stop_event.is_set())
    def start(self):
        if self.running(): return
        self.stop_event.clear()
        self.thread=threading.Thread(target=self._loop,daemon=True,name="SherlockMonitor"); self.thread.start()
    def stop(self):
        self.stop_event.set()
        if self.thread and self.thread.is_alive(): self.thread.join(timeout=4)

    def sample_once(self):
        s=self.store.all(); x={"timestamp":time.time(),"platform":platform.system()}
        if s["cpu"]: x["cpu"]=psutil.cpu_percent(interval=None)
        if s["ram"]: x["ram"]=psutil.virtual_memory().percent
        if s["disk"]:
            try: x["disk"]=psutil.disk_usage(str(Path.home())).percent
            except Exception: pass
        if s["battery"]:
            try:
                b=psutil.sensors_battery(); x["battery"]=b.percent if b else None
                x["plugged"]=b.power_plugged if b else None
            except Exception: x["battery"]=None
        if s["network"]:
            n=psutil.net_io_counters(); now=time.time(); dt=max(now-self.last_net_time,.01)
            x["net_sent_rate"]=max(0,n.bytes_sent-self.last_net.bytes_sent)/dt
            x["net_recv_rate"]=max(0,n.bytes_recv-self.last_net.bytes_recv)/dt
            self.last_net,self.last_net_time=n,now
        if s["processes"]:
            procs=[]
            for p in psutil.process_iter(["pid","name","cpu_percent","memory_info"]):
                try:
                    q=p.info; mi=q.get("memory_info")
                    procs.append({"pid":q["pid"],"name":q.get("name") or "unknown","cpu":q.get("cpu_percent") or 0,
                                  "ram_mb":round(mi.rss/1048576,1) if mi else 0})
                except (psutil.NoSuchProcess,psutil.AccessDenied): pass
            x["top_processes"]=sorted(procs,key=lambda z:z["ram_mb"],reverse=True)[:10]
        x["recommendations"]=self.recommend(x,s)
        return x

    def recommend(self,x,s):
        r=[]
        if x.get("cpu",0)>=85: r.append(("High CPU usage","Review CPU-heavy applications before closing anything.","warning"))
        if x.get("ram",0)>=88: r.append(("High memory pressure","Review memory-heavy applications and browser tabs.","warning"))
        if x.get("disk",0)>=90: r.append(("Storage nearly full","Review large files; Sherlock will not delete personal data.","warning"))
        if x.get("battery") is not None and x["battery"]<=20 and not x.get("plugged"):
            r.append(("Battery low","Consider enabling your operating system's battery saver.","info"))
        if x.get("net_recv_rate",0)+x.get("net_sent_rate",0)>5_000_000:
            r.append(("High network activity","Review downloads, sync clients and active applications.","info"))
        mode="automatic_safe_notice" if s.get("autoOptimize") and s.get("automation_mode")=="automatic" else "manual_suggestion"
        return [{"title":a,"detail":b,"level":c,"mode":mode} for a,b,c in r]

    def _loop(self):
        psutil.cpu_percent(interval=None)
        while not self.stop_event.is_set():
            try:
                self.latest=self.sample_once(); self.store.save_metrics(self.latest)
                for cb in list(self.callbacks):
                    try: cb(dict(self.latest))
                    except Exception: pass
            except Exception as e: self.latest={"error":str(e)}
            self.stop_event.wait(self.interval)
