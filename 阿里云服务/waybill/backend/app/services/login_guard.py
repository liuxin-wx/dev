import threading
import time
from typing import Dict, List


class LoginGuard:
    def __init__(self, limit: int = 8, window: int = 600) -> None:
        self.limit = limit
        self.window = window
        self._hits: Dict[str, List[float]] = {}
        self._lock = threading.Lock()

    def blocked(self, key: str, now: float = None) -> bool:
        moment = time.time() if now is None else now
        with self._lock:
            return len(self._fresh(key, moment)) >= self.limit

    def fail(self, key: str, now: float = None) -> None:
        moment = time.time() if now is None else now
        with self._lock:
            hits = self._fresh(key, moment)
            hits.append(moment)
            self._hits[key] = hits

    def reset(self, key: str) -> None:
        with self._lock:
            self._hits.pop(key, None)

    def _fresh(self, key: str, now: float) -> List[float]:
        hits = [item for item in self._hits.get(key, []) if now - item < self.window]
        if hits:
            self._hits[key] = hits
        else:
            self._hits.pop(key, None)
        return hits


guard = LoginGuard()


def login_key(account: str, ip: str) -> str:
    return "%s\n%s" % (account, ip)
