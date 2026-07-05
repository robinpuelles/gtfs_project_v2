import polars as pl

from .loader import GTFSData


def get_route_edges(gtfs: GTFSData, route_id: str) -> pl.DataFrame:
    """Return all unique segments (consecutive stop pairs) for a route across all trips.

    Each row is one segment between two adjacent stops with coordinates and names for both
    endpoints. Drawing every edge produces the full route topology including all branches.
    """
    trip_ids = gtfs.trips.filter(pl.col("route_id") == route_id).get_column("trip_id")

    stops_lookup = gtfs.stops.select(["stop_id", "stop_name", "stop_lat", "stop_lon"])

    stop_times_route = (
        gtfs.stop_times.filter(pl.col("trip_id").is_in(trip_ids))
        .select(["trip_id", "stop_id", "stop_sequence"])
        .sort(["trip_id", "stop_sequence"])
    )

    # shift(-1).over("trip_id") puts null at the last stop of each trip, so filtering nulls
    # naturally drops cross-trip pairs
    candidate_edges = (
        stop_times_route
        .with_columns(
            pl.col("stop_id").shift(-1).over("trip_id").alias("next_stop_id")
        )
        .filter(pl.col("next_stop_id").is_not_null())
        .with_columns([
            pl.when(pl.col("stop_id") < pl.col("next_stop_id"))
              .then(pl.col("stop_id")).otherwise(pl.col("next_stop_id")).alias("stop_a"),
            pl.when(pl.col("stop_id") < pl.col("next_stop_id"))
              .then(pl.col("next_stop_id")).otherwise(pl.col("stop_id")).alias("stop_b"),
        ])
        .select(["stop_a", "stop_b"])
        .unique()
    )

    # Express trips create phantom edges: A→B looks consecutive in the express but a local
    # trip has intermediate stops between them (gap > 1). For each candidate edge, compute
    # the sequence gap between A and B in every trip containing both, then discard edges
    # where any trip shows a gap > 1.
    max_gaps = (
        candidate_edges
        .join(stop_times_route.rename({"stop_id": "stop_a", "stop_sequence": "seq_a"}), on="stop_a")
        .join(stop_times_route.rename({"stop_id": "stop_b", "stop_sequence": "seq_b"}), on=["stop_b", "trip_id"])
        .with_columns((pl.col("seq_b") - pl.col("seq_a")).abs().alias("gap"))
        .group_by(["stop_a", "stop_b"])
        .agg(pl.col("gap").max().alias("max_gap"))
    )

    valid_edges = (
        candidate_edges
        .join(max_gaps, on=["stop_a", "stop_b"])
        .filter(pl.col("max_gap") == 1)
        .select(["stop_a", "stop_b"])
    )

    return (
        valid_edges
        .join(
            stops_lookup.rename({"stop_id": "stop_a", "stop_name": "name_a", "stop_lat": "lat_a", "stop_lon": "lon_a"}),
            on="stop_a",
        )
        .join(
            stops_lookup.rename({"stop_id": "stop_b", "stop_name": "name_b", "stop_lat": "lat_b", "stop_lon": "lon_b"}),
            on="stop_b",
        )
    )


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
