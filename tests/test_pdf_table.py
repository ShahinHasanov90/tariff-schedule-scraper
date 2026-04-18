"""Tests for the PDF-table source adapter."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
import respx

pdfplumber = pytest.importorskip("pdfplumber")

from tariff_scraper.crawler import PoliteClient
from tariff_scraper.sources.pdf_table import PdfTableSource


FIXTURE = Path(__file__).parent / "fixtures" / "sample_tariff.pdf"
ROBOTS_ALLOW = "User-agent: *\nAllow: /\n"


def test_parse_extracts_rows_from_pdf() -> None:
    src = PdfTableSource(source_id="p1", url="https://example.gov.xx/s.pdf")
    rows = src.parse(FIXTURE.read_bytes())
    assert len(rows) == 3
    codes = {r.get("hs_code") for r in rows}
    assert "010121" in codes
    assert "010130" in codes
    by_code = {r["hs_code"]: r for r in rows}
    assert by_code["010121"]["rate"] == "5%"
    assert by_code["010130"]["rate"] == "Free"


@respx.mock
def test_fetch_reads_pdf_bytes_via_client() -> None:
    pdf_bytes = FIXTURE.read_bytes()
    respx.get("https://example.gov.xx/robots.txt").mock(
        return_value=httpx.Response(200, text=ROBOTS_ALLOW)
    )
    respx.get("https://example.gov.xx/s.pdf").mock(
        return_value=httpx.Response(
            200, content=pdf_bytes, headers={"content-type": "application/pdf"}
        )
    )
    client = PoliteClient(user_agent="tariff-scraper-test/0.1", rate_per_sec=1000, sleep=lambda _s: None)
    src = PdfTableSource(source_id="p1", url="https://example.gov.xx/s.pdf")
    try:
        rows = list(src.fetch(client))
    finally:
        client.close()
    assert len(rows) >= 3
    assert any(r.get("hs_code") == "010121" for r in rows)
