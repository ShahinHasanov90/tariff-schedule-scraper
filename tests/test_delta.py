"""Tests for the delta engine."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal

from tariff_scraper.delta import AddedRecord, ChangedRecord, DeltaEngine, RemovedRecord
from tariff_scraper.schema import DutyRate, HsCode, TariffRow, TariffSnapshot


def _row(code: str, pct: str = "5", desc: str = "x", origin: str = "ALL") -> TariffRow:
    return TariffRow(
        source_id="s1",
        hs_code=HsCode(code=code),
        description=desc,
        duty=DutyRate(kind="ad_valorem", percent=Decimal(pct)),
        origin=origin,
    )


def _snap(source: str, rows: list[TariffRow]) -> TariffSnapshot:
    return TariffSnapshot(
        source_id=source,
        fetched_at=datetime(2025, 1, 1, tzinfo=timezone.utc),
        rows=rows,
    )


def test_no_prior_emits_all_added() -> None:
    engine = DeltaEngine()
    current = _snap("s1", [_row("010121"), _row("010129", pct="10")])
    deltas = engine.diff(None, current)
    assert len(deltas) == 2
    assert all(isinstance(d, AddedRecord) for d in deltas)


def test_detects_added_and_removed() -> None:
    engine = DeltaEngine()
    prior = _snap("s1", [_row("010121"), _row("010129")])
    current = _snap("s1", [_row("010121"), _row("010130")])
    deltas = engine.diff(prior, current)
    kinds = {(d.kind, _code(d)) for d in deltas}
    assert ("added", "010130") in kinds
    assert ("removed", "010129") in kinds
    assert not any(d.kind == "changed" for d in deltas)


def test_detects_changed_duty() -> None:
    engine = DeltaEngine()
    prior = _snap("s1", [_row("010121", pct="5")])
    current = _snap("s1", [_row("010121", pct="7.5")])
    deltas = engine.diff(prior, current)
    assert len(deltas) == 1
    d = deltas[0]
    assert isinstance(d, ChangedRecord)
    assert "duty" in d.fields
    assert d.prior.duty.percent == Decimal("5")
    assert d.current.duty.percent == Decimal("7.5")


def test_diff_is_sorted_by_hs_code() -> None:
    engine = DeltaEngine()
    current = _snap("s1", [_row("010200"), _row("010121"), _row("010129")])
    deltas = engine.diff(None, current)
    codes = [_code(d) for d in deltas]
    assert codes == sorted(codes)


def _code(d: object) -> str:
    if isinstance(d, (AddedRecord, RemovedRecord)):
        return d.row.hs_code.code
    if isinstance(d, ChangedRecord):
        return d.current.hs_code.code
    raise TypeError(d)
