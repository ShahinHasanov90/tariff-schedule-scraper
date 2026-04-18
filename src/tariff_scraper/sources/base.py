"""Protocol all tariff sources must implement."""

from __future__ import annotations

from typing import Iterable, Protocol, runtime_checkable

from tariff_scraper.crawler import PoliteClient
from tariff_scraper.schema import RawRow


@runtime_checkable
class TariffSource(Protocol):
    source_id: str

    def fetch(self, client: PoliteClient) -> Iterable[RawRow]:
        ...
