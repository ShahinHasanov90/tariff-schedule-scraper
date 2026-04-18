"""Command-line entry point."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from tariff_scraper.config import load_config
from tariff_scraper.crawler import PoliteClient, RobotsDisallowed
from tariff_scraper.delta import DeltaEngine
from tariff_scraper.normaliser import Normaliser
from tariff_scraper.schema import TariffSnapshot
from tariff_scraper.sources import build_source
from tariff_scraper.store import JsonLinesStore


@click.group()
def main() -> None:
    """tariff-scrape."""


@main.command()
@click.option(
    "--sources",
    "sources_path",
    required=True,
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    help="Path to sources YAML.",
)
@click.option(
    "--out",
    "out_path",
    required=True,
    type=click.Path(file_okay=False, path_type=Path),
    help="Snapshot output directory.",
)
def run(sources_path: Path, out_path: Path) -> None:
    """Fetch all configured sources and emit a delta report."""
    cfg = load_config(sources_path)
    store = JsonLinesStore(out_path)
    engine = DeltaEngine()
    exit_code = 0
    with PoliteClient(
        user_agent=cfg.user_agent,
        rate_per_sec=cfg.rate_limit_per_sec,
        timeout_s=cfg.request_timeout_s,
    ) as client:
        for src_cfg in cfg.sources:
            source = build_source(src_cfg)
            normaliser = Normaliser(source_id=source.source_id)
            try:
                raw_rows = list(source.fetch(client))
            except RobotsDisallowed as e:
                click.echo(f"[skip] {source.source_id}: {e}", err=True)
                exit_code = 1
                continue
            rows = normaliser.normalise(raw_rows)
            snapshot = TariffSnapshot.new(source.source_id, rows)
            prior = store.latest(source.source_id)
            deltas = engine.diff(prior, snapshot)
            store.write(snapshot)
            added = sum(1 for d in deltas if d.kind == "added")
            removed = sum(1 for d in deltas if d.kind == "removed")
            changed = sum(1 for d in deltas if d.kind == "changed")
            click.echo(
                f"{source.source_id}: rows={len(rows)} added={added} "
                f"removed={removed} changed={changed}"
            )
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
