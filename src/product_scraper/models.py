"""Validated output models (API contract)."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator


class VariationRow(BaseModel):
    combination: dict[str, str] = Field(default_factory=dict)
    price: float | None = None
    availability: str = "Unknown"


class ScrapeMeta(BaseModel):
    source_url: str
    execution_seconds: float
    combination_count: int = 0
    capped: bool = False
    blocked_hint: str | None = None


class ScrapeResult(BaseModel):
    product_name: str
    variations: list[VariationRow]
    meta: ScrapeMeta

    @field_validator("variations")
    @classmethod
    def non_empty_variations(cls, v: list[VariationRow]) -> list[VariationRow]:
        if not v:
            raise ValueError("variations must not be empty")
        return v

    def model_dump_json_compat(self) -> dict[str, Any]:
        return self.model_dump(mode="python")
