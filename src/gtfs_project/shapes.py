import polars as pl

from .loader import GTFSData


def get_route_shape(gtfs: GTFSData, route_id: str) -> pl.DataFrame:
    """Return the union of all stops served by a route, across all trips and directions.

    Each row is a unique stop with its name and coordinates.
    Use this to draw the full extent of a line on a map.
    """
    trip_ids = gtfs.trips.filter(pl.col("route_id") == route_id).get_column("trip_id")

    return (
        gtfs.stop_times.filter(pl.col("trip_id").is_in(trip_ids))
        .join(gtfs.stops.select(["stop_id", "stop_name", "stop_lat", "stop_lon"]), on="stop_id")
        .select(["stop_id", "stop_name", "stop_lat", "stop_lon"])
        .unique(subset=["stop_id"])
        .sort("stop_name")
    )


def get_trip_shape(gtfs: GTFSData, trip_id: str) -> pl.DataFrame:
    """Return the ordered stop sequence for a single trip with coordinates.

    Each row is one stop in the trip, sorted by stop_sequence.
    Use this to draw the path of a specific train run on a map or render a timetable row.
    """
    return (
        gtfs.stop_times.filter(pl.col("trip_id") == trip_id)
        .join(gtfs.stops.select(["stop_id", "stop_name", "stop_lat", "stop_lon"]), on="stop_id")
        .select([
            "stop_sequence",
            "stop_id",
            "stop_name",
            "stop_lat",
            "stop_lon",
            "arrival_time",
            "departure_time",
        ])
        .sort("stop_sequence")
    )
