"""Diff two tariff snapshots into Added/Removed/Changed records."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

from tariff_scraper.schema import TariffRow, TariffSnapshot


class AddedRecord(BaseModel):
    kind: Literal["added"] = "added"
    row: TariffRow


class RemovedRecord(BaseModel):
    kind: Literal["removed"] = "removed"
    row: TariffRow


class ChangedRecord(BaseModel):
    kind: Literal["changed"] = "changed"
    prior: TariffRow
    current: TariffRow
    fields: list[str]


DeltaRecord = AddedRecord | RemovedRecord | ChangedRecord


_WATCHED_FIELDS = ("duty", "description", "effective_from")


class DeltaEngine:
    def diff(self, prior: TariffSnapshot | None, current: TariffSnapshot) -> list[DeltaRecord]:
        if prior is None:
            return [AddedRecord(row=r) for r in _sorted(current.rows)]
        prior_map = prior.by_key()
        current_map = current.by_key()
        records: list[DeltaRecord] = []
        for key in sorted(current_map.keys() - prior_map.keys()):
            records.append(AddedRecord(row=current_map[key]))
        for key in sorted(prior_map.keys() - current_map.keys()):
            records.append(RemovedRecord(row=prior_map[key]))
        for key in sorted(prior_map.keys() & current_map.keys()):
            old, new = prior_map[key], current_map[key]
            changed = _changed_fields(old, new)
            if changed:
                records.append(ChangedRecord(prior=old, current=new, fields=changed))
        return records


def _changed_fields(a: TariffRow, b: TariffRow) -> list[str]:
    changed: list[str] = []
    for f in _WATCHED_FIELDS:
        if getattr(a, f) != getattr(b, f):
            changed.append(f)
    return changed


def _sorted(rows: list[TariffRow]) -> list[TariffRow]:
    return sorted(rows, key=lambda r: r.key())
