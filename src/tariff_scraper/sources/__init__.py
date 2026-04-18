"""Source adapter implementations."""

from tariff_scraper.sources.base import TariffSource
from tariff_scraper.sources.html_table import HtmlTableSource
from tariff_scraper.sources.json_feed import JsonFeedSource
from tariff_scraper.sources.pdf_table import PdfTableSource

__all__ = [
    "HtmlTableSource",
    "JsonFeedSource",
    "PdfTableSource",
    "TariffSource",
    "build_source",
]


def build_source(config: "tariff_scraper.config.SourceConfig") -> TariffSource:
    if config.kind == "html_table":
        return HtmlTableSource(
            source_id=config.id,
            url=config.url,
            table_selector=config.table_selector or "table",
        )
    if config.kind == "pdf_table":
        return PdfTableSource(source_id=config.id, url=config.url)
    if config.kind == "json_feed":
        return JsonFeedSource(
            source_id=config.id,
            url=config.url,
            row_path=config.row_path or "items",
        )
    raise ValueError(f"unknown source kind: {config.kind}")
