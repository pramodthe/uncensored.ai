"""FastAPI application entrypoint."""

from __future__ import annotations

from fastapi import FastAPI

from app.api.routes.chat import router as chat_router
from app.api.routes.health import router as health_router
from app.api.routes.zeroclick import router as zeroclick_router
from app.api.routes.insight import router as insight_router
from app.core.config import get_settings
from app.core.cors import configure_cors
from app.core.lifespan import lifespan


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    description='LangChain/LangGraph powered search API',
    version=settings.app_version,
    lifespan=lambda application: lifespan(application, settings),
)

configure_cors(app, settings)
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(zeroclick_router)
app.include_router(insight_router)


@app.get('/favicon.ico', include_in_schema=False)
async def favicon():
    return None


if __name__ == '__main__':
    import uvicorn

    uvicorn.run('app.main:app', host='0.0.0.0', port=8000, reload=True)
