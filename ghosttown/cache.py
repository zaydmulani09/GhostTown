"""Local JSON cache with TTL."""
import hashlib
import json
import os
import tempfile
import time
from pathlib import Path

DEFAULT_CACHE_DIR = Path(__file__).resolve().parent.parent / "data" / "cache"


class Cache:
    """File-backed cache keyed by a digest, with a TTL."""

    def __init__(self, directory=None, ttl=86400):
        requested = Path(directory) if directory else DEFAULT_CACHE_DIR
        try:
            requested.mkdir(parents=True, exist_ok=True)
            # Probe writability; Vercel mounts a read-only /var/task.
            probe = requested / ".write-test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            self.dir = requested
        except OSError:
            self.dir = Path(tempfile.gettempdir()) / "ghosttown-cache"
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
        try:
            path = self.dir / f"{self._key(key)}.json"
            path.write_text(
                json.dumps({"cached_at": time.time(), "data": data}),
                encoding="utf-8",
            )
        except OSError:
            # Read-only filesystem (serverless): skip persistence; the data
            # still flows back to the caller.
            pass
        return data

    def clear(self):
        for path in self.dir.glob("*.json"):
            try:
                path.unlink()
            except OSError:
                pass
