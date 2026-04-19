# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup

This project uses `uv` as the package manager.

```bash
uv sync          # install dependencies
```

## Tech Stack

- **Python 3.12+** with `uv` for dependency management
- **Data processing:** polars (preferred for performance), pandas, pyarrow, duckdb
- **Geospatial:** geopandas
- **Visualization:** matplotlib, folium
- **API:** FastAPI + uvicorn

## Data

Raw GTFS data for Transilien (French rail) is in `data/raw/gtfs_transilien/` as `.txt` (CSV) files. See `README.md` for the full data model.

Key notes:
- `calendar` defines weekly patterns; `calendar_dates` overrides per day (exception_type 1 = add, 2 = remove). Active service_ids for a date are resolved in `calendar.py` before any schedule query.
- `stops.parent_station` is a self-reference: physical platforms (`location_type=0`) point to their parent station (`location_type=1`).

## Conventions

- Prefer `polars` over `pandas` for large file processing (`stop_times.txt` has ~725k rows).
- Never filter columns in `loader.py`; document column usage in consuming functions instead.
- Only comment non-obvious logic (e.g. the two-layer calendar resolution).
