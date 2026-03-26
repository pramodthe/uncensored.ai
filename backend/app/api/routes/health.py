"""Health endpoints."""

from fastapi import APIRouter
from typing import Union

from app.core.config import get_settings


router = APIRouter()


@router.get('/health')
async def health() -> dict[str, Union[bool, str]]:
    settings = get_settings()
    return {
        'status': 'healthy',
        'venice_configured': bool(settings.venice_api_key),
        'exa_configured': bool(settings.exa_api_key),
        'zeroclick_configured': bool(settings.zc_api_key),
    }


@router.get('/')
async def root() -> dict[str, object]:
    return {
        'message': 'Fluid.ai Backend API',
        'version': get_settings().app_version,
        'endpoints': {
            'health': '/health',
            'chat': '/api/chat',
            'docs': '/docs',
        },
    }
