"""Chat API schemas."""

from __future__ import annotations

from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class MessageInput(BaseModel):
    role: Optional[str] = 'user'
    content: str


class ChatRequest(BaseModel):
    messages: list[MessageInput]
    mode: str = 'search'


class ChatResponse(BaseModel):
    text: str
    sources: list[dict[str, Any]] = Field(default_factory=list)
    products: list[dict[str, Any]] = Field(default_factory=list)
    sponsoredOffers: list[dict[str, Any]] = Field(default_factory=list)
    sponsoredOffersMeta: Optional[Dict[str, Any]] = None
    followUpSuggestions: list[str] = Field(default_factory=list)
    refinements: list[dict[str, Any]] = Field(default_factory=list)
