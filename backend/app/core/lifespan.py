"""Application lifespan hooks."""

from __future__ import annotations

from contextlib import asynccontextmanager

from app.core.config import Settings


@asynccontextmanager
async def lifespan(_: object, settings: Settings):
    print('Backend server starting...')
    if not settings.venice_api_key:
        print('Warning: VENICE_API_KEY not set')
    if not settings.exa_api_key:
        print('Warning: EXA_API_KEY not set')
    if not settings.zc_api_key:
        print('Warning: ZC_API_KEY not set; ZeroClick ads are disabled')
    yield
    print('Backend server shutting down...')
