"""Pydantic request schemas for Phase 5 AI Research Agent API endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AgentResearchRequest(BaseModel):
    mode: Literal["RESEARCH", "OPTIMIZATION"] = "RESEARCH"
    symbols: list[str] | None = None
    timeframes: list[str] = Field(default_factory=lambda: ["15m", "1h", "4h"])
    strategy_families: list[str] | None = None
    fee_rate: float = Field(default=0.001, ge=0.0, le=0.02)
    slippage_bps: float = Field(default=5.0, ge=0.0, le=100.0)
    research_capital: float = Field(default=1000.0, ge=100.0, le=100000.0)
    max_experiments: int = Field(default=30, ge=1, le=60)
    random_seed: int = Field(default=42, ge=0, le=999999)
    skip_duplicates: bool = True


class AgentChatRequest(BaseModel):
    question: str = Field(min_length=2, max_length=600)
    session_id: str = Field(default="default", min_length=1, max_length=64)
