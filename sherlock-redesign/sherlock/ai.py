import os
import sys
from pathlib import Path

MODEL_FILE = "Qwen3-4B-Q2_K_L.gguf"

def bundled_model_path():
    root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return root / "models" / MODEL_FILE

class LocalAI:
    def __init__(self, store):
        self.store = store
        self._llm = None

    def _load(self):
        if self._llm is not None:
            return self._llm
        model_path = bundled_model_path()
        if not model_path.exists():
            raise FileNotFoundError(f"Bundled AI model is missing: {model_path}")
        from llama_cpp import Llama
        self._llm = Llama(
            model_path=str(model_path),
            n_ctx=4096,
            n_threads=max(2, (os.cpu_count() or 4) - 1),
            n_gpu_layers=0,
            verbose=False,
        )
        return self._llm

    def ask(self, prompt, context=""):
        s = self.store.all()
        if not s.get("local_ai_enabled", True):
            return "Local AI is turned off. Enable it in Personalize & settings."
        if not s.get("autoAnswers", True):
            return "AI answers are disabled in Settings."
        try:
            llm = self._load()
            response = llm.create_chat_completion(
                messages=[
                    {"role": "system", "content": "You are Sherlock, a helpful private desktop assistant. Be accurate, concise, and state uncertainty. You cannot control the computer or change settings unless a feature explicitly provides that action."},
                    {"role": "user", "content": ("Context:\n" + context[:10000] + "\n\nRequest: " + prompt) if context else prompt},
                ],
                temperature=0.6,
                max_tokens=700,
            )
            return response["choices"][0]["message"].get("content", "No response returned.").strip()
        except Exception as exc:
            return f"Sherlock's local AI could not start: {exc}"

    def analyze_screen(self, text):
        return self.ask("Explain the visible content and suggest useful next steps. If it is a question, explain the reasoning.", text)
