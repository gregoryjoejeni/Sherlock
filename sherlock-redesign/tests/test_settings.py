import tempfile, unittest
from pathlib import Path
from sherlock.db import SettingsStore

class SettingsTests(unittest.TestCase):
    def test_defaults(self):
        with tempfile.TemporaryDirectory() as d:
            s=SettingsStore(Path(d)/"test.db")
            for k in ("screen","autoAnswers","cpu","ram","battery","network","autoOptimize","startup"):
                self.assertTrue(s.get(k),k)
    def test_persistence(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"test.db"; s=SettingsStore(p); s.set("cpu",False)
            self.assertFalse(SettingsStore(p).get("cpu"))
