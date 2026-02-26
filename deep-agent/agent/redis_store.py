"""
Future Redis integration — placeholder / scaffold.

This file is NOT imported or used by the running application.
It provides a skeleton Redis helper that can be wired in later
for caching, pub/sub, and session management.

Requirements (install when ready):
    pip install redis
"""

from __future__ import annotations

import json
import os
from typing import Any, Optional


# ── Default config (not active) ─────────────────────────────
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
DEFAULT_TTL = 3600  # seconds


class RedisStore:
    """Thin wrapper around redis-py for future use."""

    def __init__(self, url: str = REDIS_URL):
        self._url = url
        self._client: Any = None  # will be `redis.Redis` once connected

    # ── Connection ───────────────────────────────────────────
    def connect(self) -> None:
        """Establish a connection to Redis."""
        try:
            import redis  # noqa: F401 — deferred import so the file loads without redis installed
            self._client = redis.Redis.from_url(self._url, decode_responses=True)
            self._client.ping()
        except ImportError:
            raise RuntimeError(
                "redis package is not installed. Run: pip install redis"
            )
        except Exception as exc:
            raise ConnectionError(f"Could not connect to Redis at {self._url}: {exc}")

    def disconnect(self) -> None:
        if self._client:
            self._client.close()
            self._client = None

    @property
    def is_connected(self) -> bool:
        if self._client is None:
            return False
        try:
            self._client.ping()
            return True
        except Exception:
            return False

    # ── Key / Value helpers ──────────────────────────────────
    def set(self, key: str, value: Any, ttl: int = DEFAULT_TTL) -> None:
        """Store a JSON-serialisable value under *key*."""
        self._require_client()
        self._client.setex(key, ttl, json.dumps(value))

    def get(self, key: str) -> Optional[Any]:
        """Return the deserialised value for *key*, or None."""
        self._require_client()
        raw = self._client.get(key)
        return json.loads(raw) if raw else None

    def delete(self, key: str) -> bool:
        self._require_client()
        return bool(self._client.delete(key))

    # ── Pub / Sub (placeholder) ──────────────────────────────
    def publish(self, channel: str, message: Any) -> int:
        """Publish a message to a Redis channel."""
        self._require_client()
        return self._client.publish(channel, json.dumps(message))

    def subscribe(self, channel: str):
        """Return a pubsub object subscribed to *channel*."""
        self._require_client()
        ps = self._client.pubsub()
        ps.subscribe(channel)
        return ps

    # ── Cache decorator (placeholder) ────────────────────────
    def cached(self, prefix: str = "cache", ttl: int = DEFAULT_TTL):
        """Decorator that caches function results in Redis."""
        import functools

        def decorator(fn):
            @functools.wraps(fn)
            def wrapper(*args, **kwargs):
                cache_key = f"{prefix}:{fn.__name__}:{args}:{kwargs}"
                cached_val = self.get(cache_key)
                if cached_val is not None:
                    return cached_val
                result = fn(*args, **kwargs)
                self.set(cache_key, result, ttl=ttl)
                return result
            return wrapper
        return decorator

    # ── Internal ─────────────────────────────────────────────
    def _require_client(self) -> None:
        if self._client is None:
            raise RuntimeError("RedisStore is not connected. Call .connect() first.")


# ── Convenience singleton (not initialised) ──────────────────
_default_store: Optional[RedisStore] = None


def get_redis_store() -> RedisStore:
    """Return (and lazily create) a module-level RedisStore singleton."""
    global _default_store
    if _default_store is None:
        _default_store = RedisStore()
    return _default_store
