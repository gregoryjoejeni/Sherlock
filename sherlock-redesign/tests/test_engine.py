import tempfile, unittest
from pathlib import Path
from sherlock.db import SettingsStore
from sherlock.engine import MonitoringEngine

class EngineTests(unittest.TestCase):
    def test_disabled_features_not_sampled(self):
        with tempfile.TemporaryDirectory() as d:
            s=SettingsStore(Path(d)/"test.db")
            for k in ("cpu","ram","battery","network","disk","processes"): s.set(k,False)
            x=MonitoringEngine(s).sample_once()
            for k in ("cpu","ram","battery","net_sent_rate","disk","top_processes"):
                self.assertNotIn(k,x)
