"""ZeroClick endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.domain.offers.targeting import build_request_context, resolve_offer_target
from app.domain.search.normalization import normalize_sources, normalize_tool_runs
from app.integrations.zeroclick.client import fetch_sponsored_offers
from app.services.sponsored_offers_service import select_sponsored_offers


router = APIRouter(prefix='/api/zeroclick')


@router.post('/offers')
async def zeroclick_offers(request: Request):
    settings = get_settings()
    if not settings.zc_api_key:
        raise HTTPException(status_code=503, detail='ZC_API_KEY is not configured')

    body = await request.json()
    query = str(body.get('query') or '').strip()
    if not query:
        raise HTTPException(status_code=400, detail='query is required')

    context = build_request_context(request, settings)
    assistant_text = str(body.get('assistantText') or '')
    raw_sources = body.get('sources') or []
    raw_tool_runs = body.get('toolRuns') or []

    if assistant_text or raw_sources or raw_tool_runs:
        normalized_sources = normalize_sources(raw_sources if isinstance(raw_sources, list) else [])
        normalized_tool_runs = normalize_tool_runs(raw_tool_runs if isinstance(raw_tool_runs, list) else [])
        offer_target = resolve_offer_target(query, assistant_text, normalized_sources, normalized_tool_runs)
        selection = await run_in_threadpool(select_sponsored_offers, offer_target, context, settings)
        return selection.offers

    return await run_in_threadpool(fetch_sponsored_offers, query, context, settings)
