from PIL import Image
import mss
from rapidocr_onnxruntime import RapidOCR

class ScreenAnalyzer:
    def __init__(self, store):
        self.store = store
        self._ocr = None

    def capture_and_ocr(self):
        s = self.store.all()
        if not s.get("screen") or not s.get("autoAnswers"):
            raise PermissionError("Enable Screen intelligence and AI answer generation in Settings.")
        with mss.mss() as capture:
            monitor = capture.monitors[1] if len(capture.monitors) > 1 else capture.monitors[0]
            shot = capture.grab(monitor)
            image = Image.frombytes("RGB", shot.size, shot.rgb)
        if self._ocr is None:
            self._ocr = RapidOCR()
        result, _ = self._ocr(image)
        lines = [item[1] for item in (result or []) if len(item) > 1 and item[1].strip()]
        text = "\n".join(lines).strip()
        return text[:12000] if text else "No readable text detected on the captured screen."
