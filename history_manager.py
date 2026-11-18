import os
import json
import time
import tempfile
import threading
from typing import List, Dict

HISTORY_FILE = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.dirname(os.path.abspath(__file__))),
    "NTBrowser", "history.json"
)

_history_lock = threading.Lock()

class HistoryManager:
    def __init__(self):
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
        self.history: List[Dict] = []
        self.recently_closed: List[Dict] = []
        self._load()

    def _load(self):
        with _history_lock:
            if os.path.exists(HISTORY_FILE):
                try:
                    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        self.history = data.get("history", [])
                        self.recently_closed = data.get("recently_closed", [])
                except Exception:
                    self.history = []
                    self.recently_closed = []
            else:
                self.history = []
                self.recently_closed = []

    def _save(self):
        """Gravação atômica: imune a corrupções por interrupção ou queda de energia."""
        with _history_lock:
            try:
                dir_path = os.path.dirname(HISTORY_FILE)
                os.makedirs(dir_path, exist_ok=True)
                payload = {
                    "history": self.history[:1000],  # Limite de 1000 itens
                    "recently_closed": self.recently_closed[:100]
                }
                with tempfile.NamedTemporaryFile("w", dir=dir_path, delete=False, encoding="utf-8") as tf:
                    json.dump(payload, tf, ensure_ascii=False, indent=2)
                    temp_path = tf.name
                os.replace(temp_path, HISTORY_FILE)
            except Exception as e:
                print(f"[History] Erro ao salvar atômico: {e}")

    def add_visit(self, url: str, title: str, icon_url: str = ""):
        if not url or url.startswith("file://") or url == "about:blank":
            return
        
        # Não duplica visitas consecutivas do mesmo site nos últimos 10 segundos
        now = time.time()
        if self.history:
            last = self.history[0]
            if last.get("url") == url and (now - last.get("timestamp", 0)) < 10:
                if title and not last.get("title"):
                    last["title"] = title
                    self._save()
                return

        item = {
            "url": url,
            "title": title or url,
            "timestamp": now,
            "icon_url": icon_url
        }
        self.history.insert(0, item)
        self._save()

    def add_recently_closed(self, url: str, title: str):
        if not url or url.startswith("file://") or url == "about:blank":
            return
        item = {
            "url": url,
            "title": title or url,
            "timestamp": time.time()
        }
        self.recently_closed.insert(0, item)
        self._save()

    def get_history(self, search: str = "", limit: int = 200) -> List[Dict]:
        search = search.lower().strip()
        if not search:
            return self.history[:limit]
        res = []
        for item in self.history:
            t = (item.get("title") or "").lower()
            u = (item.get("url") or "").lower()
            if search in t or search in u:
                res.append(item)
                if len(res) >= limit:
                    break
        return res

    def get_recently_closed(self, search: str = "", limit: int = 50) -> List[Dict]:
        search = search.lower().strip()
        if not search:
            return self.recently_closed[:limit]
        res = []
        for item in self.recently_closed:
            t = (item.get("title") or "").lower()
            u = (item.get("url") or "").lower()
            if search in t or search in u:
                res.append(item)
                if len(res) >= limit:
                    break
        return res

    def remove_item(self, url: str, timestamp: float = 0):
        self.history = [h for h in self.history if not (h.get("url") == url and (timestamp == 0 or abs(h.get("timestamp", 0) - timestamp) < 1))]
        self.recently_closed = [h for h in self.recently_closed if not (h.get("url") == url and (timestamp == 0 or abs(h.get("timestamp", 0) - timestamp) < 1))]
        self._save()

    def clear_all(self):
        self.history.clear()
        self.recently_closed.clear()
        self._save()

    def clear_time_range(self, seconds: float = 0):
        if seconds <= 0:
            self.clear_all()
            return
        cutoff = time.time() - seconds
        self.history = [h for h in self.history if h.get("timestamp", 0) < cutoff]
        self.recently_closed = [h for h in self.recently_closed if h.get("timestamp", 0) < cutoff]
        self._save()

_history_instance = None

def get_history_manager() -> HistoryManager:
    global _history_instance
    if _history_instance is None:
        _history_instance = HistoryManager()
    return _history_instance
