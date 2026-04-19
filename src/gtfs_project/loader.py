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

    def read(name: str) -> pl.DataFrame:
        return pl.read_csv(d / name, infer_schema_length=0)

    return GTFSData(
        agency=read("agency.txt"),
        routes=read("routes.txt").with_columns(
            pl.col("route_type").cast(pl.Int16),
            pl.col("route_sort_order").cast(pl.Int32, strict=False),
        ),
        trips=read("trips.txt").with_columns(
            pl.col("direction_id").cast(pl.Int8),
            pl.col("wheelchair_accessible").cast(pl.Int8, strict=False),
            pl.col("bikes_allowed").cast(pl.Int8, strict=False),
        ),
        stop_times=read("stop_times.txt").with_columns(
            pl.col("stop_sequence").cast(pl.Int32),
            pl.col("pickup_type").cast(pl.Int8, strict=False),
            pl.col("drop_off_type").cast(pl.Int8, strict=False),
            pl.col("timepoint").cast(pl.Int8, strict=False),
        ),
        stops=read("stops.txt").with_columns(
            pl.col("stop_lat").cast(pl.Float64),
            pl.col("stop_lon").cast(pl.Float64),
            pl.col("location_type").cast(pl.Int8, strict=False),
            pl.col("wheelchair_boarding").cast(pl.Int8, strict=False),
        ),
        calendar=read("calendar.txt").with_columns(
            pl.col("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday").cast(pl.Int8),
            pl.col("start_date", "end_date").cast(pl.Int32),
        ),
        calendar_dates=read("calendar_dates.txt").with_columns(
            pl.col("date").cast(pl.Int32),
            pl.col("exception_type").cast(pl.Int8),
        ),
        transfers=read("transfers.txt").with_columns(
            pl.col("transfer_type").cast(pl.Int8),
            pl.col("min_transfer_time").cast(pl.Int32, strict=False),
        ),
    )
