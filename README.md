# tariff-schedule-scraper

A web scraping pipeline that harvests tariff schedules from public government
customs portals and normalises them into a common schema for downstream
consumption.

## Ethics and legality disclaimer

This tool is a scaffolding for legitimate research and integration work. Before
pointing it at any real site you must:

1. Read and obey the target site's terms of service.
2. Fetch and respect `robots.txt`. The built-in `PoliteClient` refuses to load
   paths disallowed by robots.
3. Identify yourself via a descriptive `User-Agent` that includes a contact
   address.
4. Rate-limit aggressively. Defaults are one request every 2 seconds with
   exponential backoff on 429 and 5xx responses.
5. Cache responses and use conditional requests (`ETag`, `If-Modified-Since`)
   where the server supports them.

No real government URLs are hardcoded in this repository. All example YAML
files reference `example.gov.xx` placeholders. The user is responsible for
configuring real endpoints and for verifying that such use is permitted in
their jurisdiction.

## Architecture

```
+-------------------+      +---------------+      +-----------------+
|   TariffSource    |----->|  Normaliser   |----->|   DeltaEngine   |
| (html/pdf/json)   |      | (canon schema)|      | (added/removed) |
+-------------------+      +---------------+      +-----------------+
         |                                                 |
         v                                                 v
   PoliteClient                                      SnapshotStore
   (httpx + robots                                   (jsonlines / memory)
    + rate-limit + backoff)
```

Pluggable components:

- `TariffSource`: a protocol implemented by adapters (`HtmlTableSource`,
  `PdfTableSource`, `JsonFeedSource`). Each returns an iterable of raw rows.
- `Normaliser`: converts raw rows into `TariffRow` with a canonical
  `HsCode`, `DutyRate`, ISO currency, and `effective_from` date.
- `DeltaEngine`: diffs a current `TariffSnapshot` against a prior one and
  emits `AddedRecord`, `RemovedRecord`, `ChangedRecord` events.
- `SnapshotStore`: either in-memory or `JsonLinesStore` writing one snapshot
  per line under `./snapshots/<source_id>.jsonl`.

## Source-adapter contract

```python
class TariffSource(Protocol):
    source_id: str

    def fetch(self, client: PoliteClient) -> Iterable[RawRow]:
        ...
```

Adapters receive a shared `PoliteClient` so that crawler politeness is enforced
in one place. They yield `RawRow` dictionaries; the `Normaliser` is the only
place that owns the canonical schema.

## Delta engine

Given two snapshots keyed by `(hs_code, origin)` the `DeltaEngine`:

- Emits `AddedRecord` for keys present only in `current`.
- Emits `RemovedRecord` for keys present only in `prior`.
- Emits `ChangedRecord` when the duty rate, unit, or effective date differs.

The diff is deterministic: records are sorted by HS code so snapshots can be
compared byte-for-byte across runs.

## Config example

```yaml
sources:
  - id: "example-ad-valorem"
    kind: "html_table"
    url: "https://customs.example.gov.xx/schedule"
    table_selector: "table.tariff"
  - id: "example-pdf-supplement"
    kind: "pdf_table"
    url: "https://customs.example.gov.xx/supplement.pdf"
  - id: "example-json-feed"
    kind: "json_feed"
    url: "https://customs.example.gov.xx/api/tariff"
```

## CLI

```
tariff-scrape run --sources examples/sources.yaml --out ./snapshots
```

The CLI fetches each configured source, normalises rows, writes the new
snapshot, diffs against the prior snapshot if one exists, and prints a summary
of added/removed/changed HS codes.

## Development

```
pip install -e ".[dev]"
pytest
```

Network traffic in tests is mocked via `respx`. No real endpoints are contacted.
