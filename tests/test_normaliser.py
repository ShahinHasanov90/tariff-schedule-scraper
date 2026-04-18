"""Tests for the normaliser."""

from __future__ import annotations

from decimal import Decimal

from tariff_scraper.normaliser import Normaliser


def test_normalise_ad_valorem_row() -> None:
    n = Normaliser(source_id="s1")
    rows = n.normalise([
        {"hs_code": "010121", "description": "Live horses", "rate": "5%", "origin": "ALL"}
    ])
    assert len(rows) == 1
    r = rows[0]
    assert r.hs_code.code == "010121"
    assert r.duty.kind == "ad_valorem"
    assert r.duty.percent == Decimal("5")
    assert r.origin == "ALL"


def test_normalise_specific_and_free_rates() -> None:
    n = Normaliser(source_id="s1")
    rows = n.normalise([
        {"hs_code": "220300", "description": "Beer", "rate": "1.50 EUR/L"},
        {"hs_code": "010130", "description": "Asses", "duty": "Free"},
    ])
    assert rows[0].duty.kind == "specific"
    assert rows[0].duty.amount == Decimal("1.50")
    assert rows[0].duty.currency == "EUR"
    assert rows[0].duty.unit == "L"
    assert rows[1].duty.kind == "free"
    assert rows[1].duty.percent == Decimal("0")


def test_normalise_skips_invalid_hs() -> None:
    n = Normaliser(source_id="s1")
    rows = n.normalise([
        {"hs_code": "X", "description": "bad", "rate": "5%"},
        {"hs_code": "010121", "description": "good", "rate": "5%"},
        {"description": "no code", "rate": "5%"},
    ])
    assert len(rows) == 1
    assert rows[0].hs_code.code == "010121"
