"""PDF table source using pdfplumber."""

from __future__ import annotations

import io
from dataclasses import dataclass
from typing import Iterable

import pdfplumber

from tariff_scraper.crawler import PoliteClient
from tariff_scraper.schema import RawRow


@dataclass(slots=True)
class PdfTableSource:
    source_id: str
    url: str

    def fetch(self, client: PoliteClient) -> Iterable[RawRow]:
        resp = client.get(self.url)
        return self.parse(resp.content)

    def parse(self, pdf_bytes: bytes) -> list[RawRow]:
        out: list[RawRow] = []
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                tables = page.extract_tables() or []
                for table in tables:
                    if not table or len(table) < 2:
                        continue
                    headers = [
                        (h or "").strip().lower().replace(" ", "_") or f"col_{i}"
                        for i, h in enumerate(table[0])
                    ]
                    for raw in table[1:]:
                        if not any(raw):
                            continue
                        row: RawRow = {}
                        for i, val in enumerate(raw):
                            key = headers[i] if i < len(headers) else f"col_{i}"
                            row[key] = (val or "").strip()
                        out.append(row)
        return out
