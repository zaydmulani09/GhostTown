# GhostTown

**Digital archaeology for abandoned websites.** GhostTown unearths a forgotten website's history from the Internet Archive's CDX/Wayback data — earliest and latest snapshots, year-by-year evolution, missing resources, obsolete technologies, external relationship graphs, and downloadable HTML + JSON reports.

![Status](https://img.shields.io/badge/status-active-brightgreen) ![License](https://img.shields.io/badge/license-MIT-blue) ![Tests](https://img.shields.io/badge/tests-passing-brightgreen)

## Features

- **Domain archaeology** — earliest/latest snapshots, status codes and a chronological timeline (CDX + Wayback)
- **Website evolution** — year-by-year snapshot/link/availability trends with title and link signals
- **Digital fossils** — technologies, file formats and disappeared links across sampled snapshots
- **Relationship mapping** — external domains referenced from archived pages, with link counts
- **Historical reconstruction** — visual timeline with side-by-side snapshot comparison
- **Archaeology reports** — downloadable HTML and JSON reports in `reports/`
- **Local TTL cache** — file-backed SHA256 cache (default 24h) to avoid hammering the archive
- **Robust error handling** — unavailable snapshots, network failures and incomplete archive data handled gracefully

## Architecture overview

```
templates/index.html   ──  static/css/style.css   ──  static/js/app.js
        │
        ▼
   Flask app (ghosttown/app.py)
        │
   ┌────┴─────────┐
   │  Archiver    │  CDX + Wayback (requests, retry backoff)
   │  Analyzer    │  evolution / fossils / relationships / compare
   │  Reporter    │  HTML + JSON reports
   │  Cache       │  file-backed SHA256 TTL cache
   └──────────────┘
```

- **Backend** — Python / Flask (`ghosttown/` package)
- **Data source** — Internet Archive CDX/Wayback (`web.archive.org`) — no API keys required
- **Cache** — file-backed, SHA256-keyed, 24h default TTL (`data/cache/`)
- **Reports** — generated under `reports/` (HTML + JSON)

## Installation

```bash
cd GhostTown
python3 -m pip install -r requirements.txt
```

## Launch instructions

```bash
python3 -m ghosttown.app
```

Then open:

- Interface: `http://127.0.0.1:5050/`
- API: `http://127.0.0.1:5050/api/archaeology/example.com`

## API endpoint documentation

| Endpoint | Description |
| --- | --- |
| `GET /api/archaeology/<domain>` | Snapshot summary: earliest/latest, status codes, timeline |
| `GET /api/evolution/<domain>?max_snapshots=N` | Year-by-year evolution + sampled pages |
| `GET /api/fossils/<domain>?max_snapshots=N` | Technologies, formats, disappeared links |
| `GET /api/relationships/<domain>?max_snapshots=N` | External domains and link counts |
| `GET /api/compare/<domain>?timestamps=a,b,c` | Side-by-side snapshot comparison |
| `GET /api/report/<domain>?format=both` | Downloadable HTML + JSON report |
| `GET /api/analyze/<domain>?max_snapshots=N` | Full archaeology payload (archaeology + evolution + fossils + relationships) |

## Testing instructions

```bash
python3 -m pytest
```

## Limitations and data-source information

- Archive access is rate-limited and sometimes incomplete — results are labelled as estimates where data is missing.
- No historical information is fabricated: missing snapshots are reported as estimates or noted as unavailable.
- The interface is a demo dashboard; archive retrieval may be slow for obscure domains.

## License

MIT — see [LICENSE](LICENSE).
