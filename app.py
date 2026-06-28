import unicodedata
from datetime import date, datetime
from pathlib import Path

import folium
import polars as pl
import streamlit as st
from streamlit.components.v1 import html as st_html

from gtfs_project import load_gtfs, get_stop_schedule, get_trip_shape

DATA_DIR = Path("data/raw/gtfs_transilien")

st.set_page_config(page_title="Transilien Schedule", layout="wide")
st.title("Transilien — Station Schedule")


@st.cache_resource
def load_data():
    return load_gtfs(DATA_DIR)


gtfs = load_data()

# Only parent stations (location_type == 1) are selectable
stations = (
    gtfs.stops
    .filter(pl.col("location_type") == 1)
    .select(["stop_id", "stop_name", "stop_lat", "stop_lon"])
    .sort("stop_name")
)
name_to_id = dict(zip(stations["stop_name"].to_list(), stations["stop_id"].to_list()))
all_station_names = stations["stop_name"].to_list()


def _normalize(text: str) -> str:
    # NFD splits accented characters into base + combining mark; we then drop the marks
    return "".join(
        c for c in unicodedata.normalize("NFD", text)
        if unicodedata.category(c) != "Mn"
    ).lower()


normalized_names = {name: _normalize(name) for name in all_station_names}


def _to_date(date_int: int) -> date:
    return datetime.strptime(str(date_int), "%Y%m%d").date()


# Derive the date range covered by the data
min_date = _to_date(min(
    gtfs.calendar["start_date"].min(),
    gtfs.calendar_dates["date"].min(),
))
max_date = _to_date(max(
    gtfs.calendar["end_date"].max(),
    gtfs.calendar_dates["date"].max(),
))

col_left, col_right = st.columns([1, 2])

with col_left:
    search_query = st.text_input("Search station", placeholder="e.g. chatelet, epinay…")
    filtered_names = (
        [n for n in all_station_names if _normalize(search_query) in normalized_names[n]]
        if search_query
        else all_station_names
    )
    if not filtered_names:
        st.warning("No station matches your search.")
        st.stop()
    selected_name = st.selectbox("Station", filtered_names)
    selected_date = st.date_input(
        "Date",
        value=min(date.today(), max_date),
        min_value=min_date,
        max_value=max_date,
    )

selected_id = name_to_id[selected_name]
selected_row = stations.filter(pl.col("stop_id") == selected_id).row(0, named=True)
lat, lon = selected_row["stop_lat"], selected_row["stop_lon"]

# Schedule for the selected station
schedule = get_stop_schedule(gtfs, selected_id, selected_date)

with col_left:
    st.subheader(f"Departures — {selected_name}")
    if schedule.is_empty():
        st.info("No departures found for this date.")
    else:
        display = (
            schedule
            .select(["departure_time", "route_short_name", "trip_headsign", "direction_id"])
            .rename({
                "departure_time": "Departure",
                "route_short_name": "Line",
                "trip_headsign": "Headsign",
                "direction_id": "Dir",
            })
        )
        st.dataframe(display.to_pandas(), use_container_width=True, height=500)

# Map
with col_right:
    st.subheader("Map")

    m = folium.Map(location=[lat, lon], zoom_start=11, tiles="CartoDB positron")

    # One representative trip per route serving this station on this date
    if not schedule.is_empty():
        representative_trips = (
            schedule
            .group_by("route_short_name")
            .agg(pl.col("trip_id").first(), pl.col("route_color").first())
        )
        for row in representative_trips.iter_rows(named=True):
            color = f"#{row['route_color']}" if row["route_color"] else "#888888"
            trip_shape = get_trip_shape(gtfs, row["trip_id"])
            coords = list(zip(trip_shape["stop_lat"].to_list(), trip_shape["stop_lon"].to_list()))

            folium.PolyLine(coords, color=color, weight=3, tooltip=row["route_short_name"]).add_to(m)

            for stop in trip_shape.iter_rows(named=True):
                folium.CircleMarker(
                    location=[stop["stop_lat"], stop["stop_lon"]],
                    radius=4,
                    popup=f"{stop['stop_name']} — dep {stop['departure_time']}",
                    color=color,
                    fill=True,
                    fill_opacity=0.8,
                ).add_to(m)

    # Selected station marker on top
    folium.Marker(
        location=[lat, lon],
        tooltip=selected_name,
        icon=folium.Icon(color="red", icon="train", prefix="fa"),
    ).add_to(m)

    st_html(m._repr_html_(), height=600)
