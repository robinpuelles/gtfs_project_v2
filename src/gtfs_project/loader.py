from dataclasses import dataclass
from pathlib import Path

import polars as pl


@dataclass
class GTFSData:
    agency: pl.DataFrame
    routes: pl.DataFrame
    trips: pl.DataFrame
    stop_times: pl.DataFrame
    stops: pl.DataFrame
    calendar: pl.DataFrame
    calendar_dates: pl.DataFrame
    transfers: pl.DataFrame


def load_gtfs(data_dir: str | Path) -> GTFSData:
    d = Path(data_dir)
    return GTFSData(
        agency=pl.read_csv(d / "agency.txt"),
        routes=pl.read_csv(d / "routes.txt"),
        trips=pl.read_csv(d / "trips.txt"),
        stop_times=pl.read_csv(d / "stop_times.txt"),
        stops=pl.read_csv(d / "stops.txt"),
        calendar=pl.read_csv(d / "calendar.txt"),
        calendar_dates=pl.read_csv(d / "calendar_dates.txt"),
        transfers=pl.read_csv(d / "transfers.txt"),
    )
