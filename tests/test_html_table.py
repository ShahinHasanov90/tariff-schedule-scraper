"""Tests for the HTML-table source adapter."""

from __future__ import annotations

from pathlib import Path

import httpx
import respx

from tariff_scraper.crawler import PoliteClient
from tariff_scraper.sources.html_table import HtmlTableSource


FIXTURE = Path(__file__).parent / "fixtures" / "sample_tariff.html"
ROBOTS_ALLOW = "User-agent: *\nAllow: /\n"


def test_parse_extracts_header_keyed_rows() -> None:
    src = HtmlTableSource(source_id="t1", url="https://example.gov.xx/s", table_selector="table.tariff")
    rows = src.parse(FIXTURE.read_text(encoding="utf-8"))
    assert len(rows) == 3
    assert rows[0]["hs_code"] == "010121"
    assert rows[0]["rate"] == "5%"
    assert rows[2]["rate"] == "Free"


def test_parse_empty_when_selector_missing() -> None:
    src = HtmlTableSource(source_id="t1", url="https://example.gov.xx/s", table_selector="table.missing")
    assert src.parse(FIXTURE.read_text(encoding="utf-8")) == []


@respx.mock
def test_fetch_pulls_via_client() -> None:
    respx.get("https://example.gov.xx/robots.txt").mock(
        return_value=httpx.Response(200, text=ROBOTS_ALLOW)
    )
    respx.get("https://example.gov.xx/schedule").mock(
        return_value=httpx.Response(200, text=FIXTURE.read_text(encoding="utf-8"))
    )
    client = PoliteClient(user_agent="tariff-scraper-test/0.1", rate_per_sec=1000, sleep=lambda _s: None)
    src = HtmlTableSource(
        source_id="t1",
        url="https://example.gov.xx/schedule",
        table_selector="table.tariff",
    )
    try:
        rows = list(src.fetch(client))
    finally:
        client.close()
    assert len(rows) == 3
    assert rows[1]["description"] == "Other live horses"
