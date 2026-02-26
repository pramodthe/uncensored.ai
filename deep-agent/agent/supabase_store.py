"""
Future Supabase integration — placeholder / scaffold.

This file is NOT imported or used by the running application.
It provides a skeleton Supabase client that can be wired in later
for authentication, metadata storage, and file uploads.

Requirements (install when ready):
    pip install supabase
"""

from __future__ import annotations

import os
from typing import Any, Optional


# ── Default config (not active) ─────────────────────────────
SUPABASE_URL = os.getenv("SUPABASE_URL", "https://your-project.supabase.co")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")
STORAGE_BUCKET = "case-documents"


class SupabaseStore:
    """Thin wrapper around supabase-py for future use."""

    def __init__(
        self,
        url: str = SUPABASE_URL,
        key: str = SUPABASE_SERVICE_KEY or SUPABASE_ANON_KEY,
    ):
        self._url = url
        self._key = key
        self._client: Any = None  # will be `supabase.Client` once connected

    # ── Connection ───────────────────────────────────────────
    def connect(self) -> None:
        """Initialise the Supabase client."""
        try:
            from supabase import create_client  # noqa: F401

            self._client = create_client(self._url, self._key)
        except ImportError:
            raise RuntimeError(
                "supabase package is not installed. Run: pip install supabase"
            )
        except Exception as exc:
            raise ConnectionError(
                f"Could not connect to Supabase at {self._url}: {exc}"
            )

    def disconnect(self) -> None:
        self._client = None

    @property
    def is_connected(self) -> bool:
        return self._client is not None

    # ── Auth helpers ─────────────────────────────────────────
    def sign_up(self, email: str, password: str) -> dict:
        """Create a new user account."""
        self._require_client()
        return self._client.auth.sign_up({"email": email, "password": password})

    def sign_in(self, email: str, password: str) -> dict:
        """Sign in with email & password, returns session with JWT."""
        self._require_client()
        return self._client.auth.sign_in_with_password(
            {"email": email, "password": password}
        )

    def get_user(self, jwt: str) -> dict:
        """Retrieve user details from a JWT."""
        self._require_client()
        return self._client.auth.get_user(jwt)

    def sign_out(self) -> None:
        self._require_client()
        self._client.auth.sign_out()

    # ── Database (Postgres) helpers ──────────────────────────
    def insert(self, table: str, data: dict) -> dict:
        """Insert a row into a Postgres table."""
        self._require_client()
        return self._client.table(table).insert(data).execute().data

    def select(
        self, table: str, columns: str = "*", filters: Optional[dict] = None
    ) -> list[dict]:
        """Select rows from a table with optional eq-filters."""
        self._require_client()
        query = self._client.table(table).select(columns)
        if filters:
            for col, val in filters.items():
                query = query.eq(col, val)
        return query.execute().data

    def update(self, table: str, match: dict, data: dict) -> dict:
        """Update rows matching *match* with *data*."""
        self._require_client()
        query = self._client.table(table).update(data)
        for col, val in match.items():
            query = query.eq(col, val)
        return query.execute().data

    def delete(self, table: str, match: dict) -> dict:
        """Delete rows matching *match*."""
        self._require_client()
        query = self._client.table(table).delete()
        for col, val in match.items():
            query = query.eq(col, val)
        return query.execute().data

    # ── Storage (S3-compatible) helpers ──────────────────────
    def upload_file(
        self,
        path: str,
        file_bytes: bytes,
        bucket: str = STORAGE_BUCKET,
        content_type: str = "application/octet-stream",
    ) -> str:
        """Upload a file and return its public URL."""
        self._require_client()
        self._client.storage.from_(bucket).upload(
            path, file_bytes, {"content-type": content_type}
        )
        return self.get_public_url(path, bucket)

    def get_public_url(self, path: str, bucket: str = STORAGE_BUCKET) -> str:
        """Return the public URL for a stored file."""
        self._require_client()
        return self._client.storage.from_(bucket).get_public_url(path)

    def download_file(self, path: str, bucket: str = STORAGE_BUCKET) -> bytes:
        """Download a file from storage."""
        self._require_client()
        return self._client.storage.from_(bucket).download(path)

    def delete_file(self, paths: list[str], bucket: str = STORAGE_BUCKET) -> dict:
        """Delete one or more files from storage."""
        self._require_client()
        return self._client.storage.from_(bucket).remove(paths)

    # ── Realtime (placeholder) ───────────────────────────────
    def subscribe(self, table: str, callback):
        """Subscribe to INSERT/UPDATE/DELETE events on a table."""
        self._require_client()
        return (
            self._client.channel(f"public:{table}")
            .on_postgres_changes("*", schema="public", table=table, callback=callback)
            .subscribe()
        )

    # ── Internal ─────────────────────────────────────────────
    def _require_client(self) -> None:
        if self._client is None:
            raise RuntimeError(
                "SupabaseStore is not connected. Call .connect() first."
            )


# ── Convenience singleton (not initialised) ──────────────────
_default_store: Optional[SupabaseStore] = None


def get_supabase_store() -> SupabaseStore:
    """Return (and lazily create) a module-level SupabaseStore singleton."""
    global _default_store
    if _default_store is None:
        _default_store = SupabaseStore()
    return _default_store
