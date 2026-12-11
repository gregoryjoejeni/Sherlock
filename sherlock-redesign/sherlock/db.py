import os, json, sqlite3, threading
from pathlib import Path

DEFAULTS = {
    "screen": True, "autoAnswers": True, "cpu": True, "ram": True,
    "battery": True, "network": True, "autoOptimize": True, "startup": True,
    "disk": True, "processes": True, "notifications": True,
    "automation_mode": "automatic", "periodic_screen": False, "screen_interval": 15,
    "local_ai_enabled": True,
    "bot_name": "Sherlock", "bot_avatar": "🕵️", "theme": "Midnight"
}

def data_dir():
    if os.name == "nt":
        path = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming")) / "Sherlock"
    else:
        path = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share")) / "sherlock"
    path.mkdir(parents=True, exist_ok=True)
    return path

class SettingsStore:
    def __init__(self, db_path=None):
        self.path = str(db_path or data_dir() / "sherlock.db")
        self.lock = threading.RLock()
        with self._connect() as con:
            con.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
            con.execute("CREATE TABLE IF NOT EXISTS metrics(id INTEGER PRIMARY KEY,ts REAL,cpu REAL,ram REAL,disk REAL,battery REAL,tx REAL,rx REAL)")
            con.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,ts REAL,category TEXT,message TEXT)")
            for k,v in DEFAULTS.items():
                con.execute("INSERT OR IGNORE INTO settings(key,value) VALUES(?,?)",(k,json.dumps(v)))

    def _connect(self): return sqlite3.connect(self.path, timeout=10)

    def all(self):
        with self.lock, self._connect() as con:
            rows=con.execute("SELECT key,value FROM settings").fetchall()
        out=dict(DEFAULTS); out.update({k:json.loads(v) for k,v in rows}); return out

    def get(self,key,default=None): return self.all().get(key,default)

    def set(self,key,value):
        with self.lock, self._connect() as con:
            con.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(key,json.dumps(value)))

    def save_metrics(self,x):
        with self.lock, self._connect() as con:
            con.execute("INSERT INTO metrics(ts,cpu,ram,disk,battery,tx,rx) VALUES(?,?,?,?,?,?,?)",
                        (x.get("timestamp"),x.get("cpu"),x.get("ram"),x.get("disk"),x.get("battery"),x.get("net_sent_rate"),x.get("net_recv_rate")))
            con.execute("DELETE FROM metrics WHERE id NOT IN (SELECT id FROM metrics ORDER BY id DESC LIMIT 720)")

    def log_event(self,category,message):
        import time
        with self.lock, self._connect() as con:
            con.execute("INSERT INTO events(ts,category,message) VALUES(?,?,?)",(time.time(),category,message[:1000]))
