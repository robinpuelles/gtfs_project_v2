from datetime import date

import polars as pl


_DAY_COLUMNS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def get_active_service_ids(
    calendar: pl.DataFrame,
    calendar_dates: pl.DataFrame,
    on_date: date,
) -> set[str]:
    """Return the set of service_ids running on a given date.

    GTFS defines service availability in two layers:
    - calendar.txt: weekly pattern with a start/end date range (base schedule)
    - calendar_dates.txt: per-date exceptions that add or remove a service_id
    The final active set is: (base schedule) UNION (added exceptions) MINUS (removed exceptions).
    """
    # calendar.txt stores dates as integers (YYYYMMDD)
    date_int = int(on_date.strftime("%Y%m%d"))
    day_col = _DAY_COLUMNS[on_date.weekday()]

    # Base schedule: service runs this weekday and the date falls within its validity range
    active_set = set(
        calendar.filter(
            (pl.col("start_date") <= date_int)
            & (pl.col("end_date") >= date_int)
            & (pl.col(day_col) == 1)
        )
        .get_column("service_id")
        .to_list()
    )

    # Exceptions for this specific date (exception_type 1 = added, 2 = removed)
    exceptions = calendar_dates.filter(pl.col("date") == date_int)
    added = set(exceptions.filter(pl.col("exception_type") == 1).get_column("service_id").to_list())
    removed = set(exceptions.filter(pl.col("exception_type") == 2).get_column("service_id").to_list())

    return (active_set | added) - removed
