"""Server-sent event helpers."""

from __future__ import annotations

import json
from typing import Any


def sse_json(data: dict[str, Any]) -> str:
    return f"data: {json.dumps(data, ensure_ascii=True)}\n\n"
