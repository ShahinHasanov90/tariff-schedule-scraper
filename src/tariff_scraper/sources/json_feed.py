"""JSON feed source."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

from tariff_scraper.crawler import PoliteClient
from tariff_scraper.schema import RawRow


@dataclass(slots=True)
class JsonFeedSource:
    source_id: str
    url: str
    row_path: str = "items"

    def fetch(self, client: PoliteClient) -> Iterable[RawRow]:
        resp = client.get(self.url)
        payload = resp.json()
        return self.parse(payload)

    def parse(self, payload: Any) -> list[RawRow]:
        node: Any = payload
        for part in self.row_path.split("."):
            if part == "":
                continue
            if isinstance(node, dict):
                node = node.get(part)
            else:
                return []
            if node is None:
                return []
        if not isinstance(node, list):
            return []
        return [r for r in node if isinstance(r, dict)]
