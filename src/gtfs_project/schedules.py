from datetime import date

import polars as pl

from .calendar import get_active_service_ids
from .loader import GTFSData


def get_stop_schedule(gtfs: GTFSData, stop_id: str, on_date: date) -> pl.DataFrame:
    """Return all departures for a stop on a given date, sorted by departure time.

    Joins stop_times → trips → routes to enrich each departure with line name and headsign.
    Only trips whose service_id is active on on_date are included.

    stop_id may be a parent station (location_type=1) or a platform (location_type=0).
    Parent stations are resolved to their child platform stop_ids before querying stop_times,
    since stop_times are only associated with platforms.
    """
    # Resolve parent station to its child platform stop_ids
    children = gtfs.stops.filter(pl.col("parent_station") == stop_id)["stop_id"]
    stop_ids = children if len(children) > 0 else pl.Series([stop_id])

    active_services = get_active_service_ids(gtfs.calendar, gtfs.calendar_dates, on_date)

    # Filter trips to only those running on this date
    active_trips = gtfs.trips.filter(pl.col("service_id").is_in(active_services))

    return (
        gtfs.stop_times.filter(pl.col("stop_id").is_in(stop_ids))
        .join(active_trips, on="trip_id")
        .join(gtfs.routes.select(["route_id", "route_short_name", "route_long_name", "route_color", "route_type"]), on="route_id")
        .select([
            "departure_time",
            "arrival_time",
            "trip_headsign",
            "route_id",
            "route_short_name",
            "route_long_name",
            "route_color",
            "route_type",
            "trip_id",
            "direction_id",
        ])
        .sort("departure_time")
    )


def get_route_schedule(gtfs: GTFSData, route_id: str, on_date: date) -> pl.DataFrame:
    """Return all trips for a route on a given date with their full stop sequences.

    Each row is one stop within one trip, enriched with stop name and coordinates.
    Useful for rendering a timetable: group by trip_id, then sort by stop_sequence.
    """
    active_services = get_active_service_ids(gtfs.calendar, gtfs.calendar_dates, on_date)

    # Filter to active trips on this route
    active_trips = gtfs.trips.filter(
        (pl.col("route_id") == route_id) & pl.col("service_id").is_in(active_services)
    )

    return (
        gtfs.stop_times
        .join(active_trips.select(["trip_id", "trip_headsign", "direction_id", "service_id"]), on="trip_id")
        .join(gtfs.stops.select(["stop_id", "stop_name", "stop_lat", "stop_lon"]), on="stop_id")
        .select([
            "trip_id",
            "trip_headsign",
            "direction_id",
            "stop_sequence",
            "stop_id",
            "stop_name",
            "stop_lat",
            "stop_lon",
            "arrival_time",
            "departure_time",
        ])
        .sort(["trip_id", "stop_sequence"])
    )
