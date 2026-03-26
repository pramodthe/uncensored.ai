"""Application configuration and environment loading."""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Optional, Tuple

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = ROOT_DIR / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True)


@dataclass(frozen=True)
class Settings:
    app_name: str = 'Fluid.ai Backend'
    app_version: str = '0.1.0'
    venice_api_key: Optional[str] = os.getenv('VENICE_API_KEY')
    exa_api_key: Optional[str] = os.getenv('EXA_API_KEY')
    zc_api_key: Optional[str] = os.getenv('ZC_API_KEY')
    zc_grouping_id: Optional[str] = os.getenv('ZC_GROUPING_ID')
    zc_llm_model: str = os.getenv('ZC_LLM_MODEL', 'openai/gpt-4o')
    allowed_origins: Tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv(
            'CORS_ALLOW_ORIGINS',
            'http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000,http://127.0.0.1:3000',
        ).split(',')
        if origin.strip()
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
