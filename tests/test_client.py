"""Tests for the polite HTTP client."""

from __future__ import annotations

import httpx
import pytest
import respx

from tariff_scraper.crawler import PoliteClient, RobotsDisallowed


ROBOTS_ALLOW = "User-agent: *\nAllow: /\n"
ROBOTS_BLOCK = "User-agent: *\nDisallow: /private\n"


@respx.mock
def test_get_succeeds_when_allowed() -> None:
    respx.get("https://example.gov.xx/robots.txt").mock(
        return_value=httpx.Response(200, text=ROBOTS_ALLOW)
    )
    respx.get("https://example.gov.xx/data").mock(
        return_value=httpx.Response(200, text="ok")
    )
    client = PoliteClient(user_agent="tariff-scraper-test/0.1", rate_per_sec=1000, sleep=lambda _s: None)
    try:
        resp = client.get("https://example.gov.xx/data")
    finally:
        client.close()
    assert resp.status_code == 200
    assert resp.text == "ok"


@respx.mock
def test_get_respects_robots_disallow() -> None:
    respx.get("https://example.gov.xx/robots.txt").mock(
        return_value=httpx.Response(200, text=ROBOTS_BLOCK)
    )
    client = PoliteClient(user_agent="tariff-scraper-test/0.1", rate_per_sec=1000, sleep=lambda _s: None)
    try:
        with pytest.raises(RobotsDisallowed):
            client.get("https://example.gov.xx/private/secret")
    finally:
        client.close()


@respx.mock
def test_get_retries_on_5xx_then_succeeds() -> None:
    respx.get("https://example.gov.xx/robots.txt").mock(
        return_value=httpx.Response(200, text=ROBOTS_ALLOW)
    )
    route = respx.get("https://example.gov.xx/flaky").mock(
        side_effect=[
            httpx.Response(503, text="busy"),
            httpx.Response(503, text="busy"),
            httpx.Response(200, text="ok"),
        ]
    )
    sleeps: list[float] = []
    client = PoliteClient(
        user_agent="tariff-scraper-test/0.1",
        rate_per_sec=1000,
        max_retries=5,
        sleep=lambda s: sleeps.append(s),
    )
    try:
        resp = client.get("https://example.gov.xx/flaky")
    finally:
        client.close()
    assert resp.status_code == 200
    assert route.call_count == 3
    assert len(sleeps) >= 2
