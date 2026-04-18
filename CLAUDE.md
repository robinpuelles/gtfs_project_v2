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

Raw GTFS data for Transilien (French rail) is in `data/raw/gtfs_transilien/` as `.txt` (CSV) files:
- Core schedule: `agency.txt`, `routes.txt`, `trips.txt`, `stop_times.txt`, `stops.txt`
- Service calendar: `calendar.txt`, `calendar_dates.txt`
- Station connectivity: `transfers.txt`, `pathways.txt`
- Extensions: `stop_extensions.txt`, `ticketing_deep_links.txt`

## Data Model

```mermaid
erDiagram
    agency ||--o{ routes : "agency_id"
    routes ||--o{ trips : "route_id"
    trips ||--o{ stop_times : "trip_id"
    stops ||--o{ stop_times : "stop_id"
    stops ||--o{ stops : "parent_station"
    stops ||--o{ transfers : "from_stop_id / to_stop_id"
    calendar ||--o{ trips : "service_id"
    calendar_dates }o--|| calendar : "service_id"

    agency {
        string agency_id PK
        string agency_name
    }
    routes {
        string route_id PK
        string agency_id FK
        string route_short_name
        string route_long_name
        int route_type
        string route_color
    }
    trips {
        string trip_id PK
        string route_id FK
        string service_id FK
        string trip_headsign
        int direction_id
    }
    stop_times {
        string trip_id FK
        string stop_id FK
        int stop_sequence
        string arrival_time
        string departure_time
    }
    stops {
        string stop_id PK
        string stop_name
        float stop_lat
        float stop_lon
        int location_type
        string parent_station FK
    }
    calendar {
        string service_id PK
        int monday
        int tuesday
        int wednesday
        int thursday
        int friday
        int saturday
        int sunday
        int start_date
        int end_date
    }
    calendar_dates {
        string service_id FK
        int date
        int exception_type
    }
    transfers {
        string from_stop_id FK
        string to_stop_id FK
        int transfer_type
        int min_transfer_time
    }
```

`calendar` defines the weekly pattern; `calendar_dates` overrides it per day (exception_type 1 = add, 2 = remove). The active service_ids for a date are resolved in `calendar.py` before any schedule query.

`stops.parent_station` is a self-reference: physical platforms (`location_type=0`) point to their parent station (`location_type=1`).

## Project Status

When adding code, prefer `polars` over `pandas` for large file processing (`stop_times.txt` has ~725k rows).
