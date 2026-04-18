"""Canonical pydantic schema for tariff records."""

from __future__ import annotations

import re
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


RateKind = Literal["ad_valorem", "specific", "compound", "free"]


RawRow = dict[str, Any]


class HsCode(BaseModel):
    """A harmonised-system code. Digits only, 6-10 chars."""

    model_config = ConfigDict(frozen=True)

    code: str

    @field_validator("code")
    @classmethod
    def _digits(cls, v: str) -> str:
        cleaned = re.sub(r"[^\d]", "", v or "")
        if not (6 <= len(cleaned) <= 10):
            raise ValueError(f"HS code must be 6-10 digits, got {v!r}")
        return cleaned

    def chapter(self) -> str:
        return self.code[:2]

    def heading(self) -> str:
        return self.code[:4]

    def __str__(self) -> str:
        return self.code


class DutyRate(BaseModel):
    """A duty rate expressed either ad-valorem (%) or specific (per unit)."""

    model_config = ConfigDict(frozen=True)

    kind: RateKind
    percent: Decimal | None = None
    amount: Decimal | None = None
    currency: str | None = None
    unit: str | None = None
    note: str | None = None

    @field_validator("currency")
    @classmethod
    def _currency(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if not re.fullmatch(r"[A-Z]{3}", v):
            raise ValueError(f"currency must be ISO-4217 alpha-3, got {v!r}")
        return v


class TariffRow(BaseModel):
    """One normalised tariff line."""

    source_id: str
    hs_code: HsCode
    description: str
    duty: DutyRate
    origin: str = "ALL"
    effective_from: date | None = None

    def key(self) -> tuple[str, str]:
        return (self.hs_code.code, self.origin)


class TariffSnapshot(BaseModel):
    """A full snapshot for a single source at a point in time."""

    source_id: str
    fetched_at: datetime
    rows: list[TariffRow] = Field(default_factory=list)

    @classmethod
    def new(cls, source_id: str, rows: list[TariffRow]) -> "TariffSnapshot":
        return cls(
            source_id=source_id,
            fetched_at=datetime.now(tz=timezone.utc),
            rows=rows,
        )

    def by_key(self) -> dict[tuple[str, str], TariffRow]:
        return {r.key(): r for r in self.rows}
