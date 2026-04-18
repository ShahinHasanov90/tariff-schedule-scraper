"""HTML table source using selectolax for fast parsing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from selectolax.parser import HTMLParser

from tariff_scraper.crawler import PoliteClient
from tariff_scraper.schema import RawRow


@dataclass(slots=True)
class HtmlTableSource:
    source_id: str
    url: str
    table_selector: str = "table"

    def fetch(self, client: PoliteClient) -> Iterable[RawRow]:
        resp = client.get(self.url)
        yield from self.parse(resp.text)

    def parse(self, html: str) -> list[RawRow]:
        tree = HTMLParser(html)
        table = tree.css_first(self.table_selector)
        if table is None:
            return []
        rows = table.css("tr")
        if not rows:
            return []
        headers: list[str] = []
        header_cells = rows[0].css("th") or rows[0].css("td")
        for cell in header_cells:
            headers.append(cell.text(strip=True).lower().replace(" ", "_"))
        out: list[RawRow] = []
        for tr in rows[1:]:
            cells = [c.text(strip=True) for c in tr.css("td")]
            if not cells:
                continue
            row: RawRow = {}
            for i, val in enumerate(cells):
                key = headers[i] if i < len(headers) else f"col_{i}"
                row[key] = val
            out.append(row)
        return out
