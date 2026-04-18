"""YAML configuration loader for source definitions."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field


SourceKind = Literal["html_table", "pdf_table", "json_feed"]


class SourceConfig(BaseModel):
    id: str
    kind: SourceKind
    url: str
    table_selector: str | None = None
    row_path: str | None = None
    user_agent: str | None = None
    options: dict[str, Any] = Field(default_factory=dict)


class ScraperConfig(BaseModel):
    sources: list[SourceConfig]
    user_agent: str = "tariff-schedule-scraper/0.1 (+contact: admin@example.org)"
    rate_limit_per_sec: float = 0.5
    request_timeout_s: float = 30.0


def load_config(path: str | Path) -> ScraperConfig:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return ScraperConfig.model_validate(raw)
