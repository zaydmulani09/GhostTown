"""Local JSON cache with TTL."""
import hashlib
import json
import os
import time
from pathlib import Path

DEFAULT_CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"


class Cache:
    """File-backed cache keyed by a digest, with a TTL."""

    def __init__(self, directory=None, ttl=86400):
        self.dir = Path(directory) if directory else DEFAULT_CACHE_DIR
        self.dir.mkdir(parents=True, exist_ok=True)
        self.ttl = ttl

    def _key(self, key):
        return hashlib.sha256(str(key).encode("utf-8")).hexdigest()

    def get(self, key):
        path = self.dir / f"{self._key(key)}.json"
        if not path.exists():
            return None
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
        if self.ttl and (time.time() - payload["cached_at"] > self.ttl):
            return None
        return payload["data"]

    def set(self, key, data):
        path = self.dir / f"{self._key(key)}.json"
        path.write_text(
            json.dumps({"cached_at": time.time(), "data": data}),
            encoding="utf-8",
        )
        return data

    def clear(self):
        for path in self.dir.glob("*.json"):
            path.unlink()
