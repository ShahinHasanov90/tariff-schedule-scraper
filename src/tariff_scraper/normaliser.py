"""Convert raw source rows to canonical `TariffRow` instances."""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Iterable

from tariff_scraper.schema import DutyRate, HsCode, RawRow, TariffRow


_HS_KEYS = ("hs_code", "hs", "code", "tariff_code")
_DESC_KEYS = ("description", "desc", "goods", "name")
_RATE_KEYS = ("rate", "duty", "duty_rate", "percent")
_ORIGIN_KEYS = ("origin", "country", "country_of_origin")
_DATE_KEYS = ("effective_from", "effective", "valid_from", "from_date")


class Normaliser:
    def __init__(self, source_id: str) -> None:
        self.source_id = source_id

    def normalise(self, rows: Iterable[RawRow]) -> list[TariffRow]:
        out: list[TariffRow] = []
        for raw in rows:
            parsed = self._one(raw)
            if parsed is not None:
                out.append(parsed)
        return out

    def _one(self, raw: RawRow) -> TariffRow | None:
        code_val = _first(raw, _HS_KEYS)
        desc_val = _first(raw, _DESC_KEYS) or ""
        rate_val = _first(raw, _RATE_KEYS)
        if not code_val or rate_val is None:
            return None
        try:
            hs = HsCode(code=str(code_val))
        except ValueError:
            return None
        duty = _parse_rate(str(rate_val))
        origin_val = _first(raw, _ORIGIN_KEYS) or "ALL"
        eff = _parse_date(_first(raw, _DATE_KEYS))
        return TariffRow(
            source_id=self.source_id,
            hs_code=hs,
            description=str(desc_val).strip(),
            duty=duty,
            origin=str(origin_val).strip().upper() or "ALL",
            effective_from=eff,
        )


def _first(raw: RawRow, keys: tuple[str, ...]) -> object | None:
    for k in keys:
        if k in raw and raw[k] not in (None, ""):
            return raw[k]
    return None


_PCT = re.compile(r"^\s*([\d.,]+)\s*%")
_SPECIFIC = re.compile(r"^\s*([\d.,]+)\s*([A-Z]{3})\s*/\s*(\S+)")


def _parse_rate(text: str) -> DutyRate:
    t = text.strip()
    if t.lower() in ("free", "0", "0%", "nil"):
        return DutyRate(kind="free", percent=Decimal("0"))
    m = _PCT.match(t)
    if m:
        return DutyRate(kind="ad_valorem", percent=_to_decimal(m.group(1)))
    m = _SPECIFIC.match(t)
    if m:
        return DutyRate(
            kind="specific",
            amount=_to_decimal(m.group(1)),
            currency=m.group(2),
            unit=m.group(3),
        )
    return DutyRate(kind="compound", note=t)


def _to_decimal(v: str) -> Decimal:
    try:
        return Decimal(v.replace(",", "."))
    except InvalidOperation:
        return Decimal("0")


def _parse_date(v: object | None) -> date | None:
    if v is None or v == "":
        return None
    if isinstance(v, date):
        return v
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            from datetime import datetime

            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None
