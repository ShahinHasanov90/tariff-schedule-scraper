"""Snapshot persistence."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from tariff_scraper.schema import TariffSnapshot


class SnapshotStore(Protocol):
    def latest(self, source_id: str) -> TariffSnapshot | None: ...
    def write(self, snapshot: TariffSnapshot) -> None: ...


class InMemoryStore:
    def __init__(self) -> None:
        self._latest: dict[str, TariffSnapshot] = {}

    def latest(self, source_id: str) -> TariffSnapshot | None:
        return self._latest.get(source_id)

    def write(self, snapshot: TariffSnapshot) -> None:
        self._latest[snapshot.source_id] = snapshot


class JsonLinesStore:
    """Append-only JSON-lines file per source under a directory."""

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path(self, source_id: str) -> Path:
        safe = "".join(c if c.isalnum() or c in "-_" else "_" for c in source_id)
        return self.root / f"{safe}.jsonl"

    def latest(self, source_id: str) -> TariffSnapshot | None:
        p = self._path(source_id)
        if not p.exists():
            return None
        last: str | None = None
        with p.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if line:
                    last = line
        if last is None:
            return None
        return TariffSnapshot.model_validate_json(last)

    def write(self, snapshot: TariffSnapshot) -> None:
        p = self._path(snapshot.source_id)
        with p.open("a", encoding="utf-8") as f:
            f.write(snapshot.model_dump_json())
            f.write("\n")
