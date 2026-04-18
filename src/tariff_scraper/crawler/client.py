"""httpx wrapper with backoff, robots.txt respect, and rate limiting."""

from __future__ import annotations

import random
import time
import urllib.robotparser as robotparser
from typing import Any
from urllib.parse import urljoin, urlsplit

import httpx

from tariff_scraper.crawler.rate_limit import RateLimiter


class RobotsDisallowed(RuntimeError):
    """Raised when robots.txt disallows the requested URL."""


class PoliteClient:
    """Shared HTTP client enforcing rate limits, backoff, and robots.txt."""

    def __init__(
        self,
        user_agent: str,
        rate_per_sec: float = 0.5,
        timeout_s: float = 30.0,
        max_retries: int = 4,
        transport: httpx.BaseTransport | None = None,
        sleep: callable = time.sleep,
    ) -> None:
        self.user_agent = user_agent
        self._client = httpx.Client(
            headers={"User-Agent": user_agent},
            timeout=timeout_s,
            follow_redirects=True,
            transport=transport,
        )
        self._limiter = RateLimiter(rate_per_sec=rate_per_sec, sleep=sleep)
        self._max_retries = max_retries
        self._sleep = sleep
        self._robots_cache: dict[str, robotparser.RobotFileParser] = {}

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> "PoliteClient":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def _robots_for(self, url: str) -> robotparser.RobotFileParser:
        parts = urlsplit(url)
        root = f"{parts.scheme}://{parts.netloc}"
        cached = self._robots_cache.get(root)
        if cached is not None:
            return cached
        rp = robotparser.RobotFileParser()
        robots_url = urljoin(root, "/robots.txt")
        try:
            resp = self._client.get(robots_url)
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
            else:
                rp.parse([])
        except httpx.HTTPError:
            rp.parse([])
        self._robots_cache[root] = rp
        return rp

    def allowed(self, url: str) -> bool:
        rp = self._robots_for(url)
        return rp.can_fetch(self.user_agent, url)

    def get(self, url: str, **kwargs: Any) -> httpx.Response:
        if not self.allowed(url):
            raise RobotsDisallowed(f"robots.txt disallows {url}")
        self._limiter.acquire()
        delay = 1.0
        last_exc: Exception | None = None
        for attempt in range(self._max_retries + 1):
            try:
                resp = self._client.get(url, **kwargs)
            except httpx.HTTPError as e:
                last_exc = e
            else:
                if resp.status_code < 400:
                    return resp
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < self._max_retries:
                    retry_after = resp.headers.get("Retry-After")
                    wait = float(retry_after) if retry_after and retry_after.replace(".", "", 1).isdigit() else delay
                    self._sleep(wait + random.uniform(0, 0.1))
                    delay = min(delay * 2, 30.0)
                    continue
                resp.raise_for_status()
                return resp
            if attempt < self._max_retries:
                self._sleep(delay + random.uniform(0, 0.1))
                delay = min(delay * 2, 30.0)
        assert last_exc is not None
        raise last_exc
