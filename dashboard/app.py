"""Road Safety Intelligence Dashboard (Streamlit).

    pip install streamlit
    streamlit run dashboard/app.py -- --db data/demo.db
"""
import argparse
import sqlite3
import sys

import pandas as pd
import streamlit as st

parser = argparse.ArgumentParser()
parser.add_argument("--db", default="data/demo.db")
args, _ = parser.parse_known_args(sys.argv[1:])

st.set_page_config(page_title="RoadLink 360 Dashboard", layout="wide")
st.title("RoadLink 360 - Road Safety Intelligence Dashboard")
st.caption("Team Technova | Road Safety Hackathon 2027 | prototype")

db_path = st.sidebar.text_input("Events database", args.db)
try:
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query("SELECT * FROM events ORDER BY ts", conn)
except Exception as exc:  # noqa: BLE001 - show a friendly message in the UI
    st.error("Could not read %s: %s" % (db_path, exc))
    st.stop()

if df.empty:
    st.info("No events yet. Run the simulation: python -m roadlink.simulate")
    st.stop()

df["time"] = pd.to_datetime(df["ts"], unit="s")
units = sorted(df["unit_id"].unique())
chosen = st.sidebar.multiselect("Units", units, default=units)
df = df[df["unit_id"].isin(chosen)]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Logged events", len(df))
c2.metric("Speeding advisories", int((df["event_type"] == "SPEEDING").sum()))
c3.metric("Pedestrian warnings", int((df["event_type"] == "PED_WARNING").sum()))
c4.metric("Critical pedestrian warnings", int((df["event_type"] == "PED_CRITICAL").sum()))

left, right = st.columns(2)
with left:
    st.subheader("Events by type")
    st.bar_chart(df["event_type"].value_counts())
with right:
    st.subheader("Speed of flagged vehicles (km/h)")
    st.bar_chart(df["speed_kmh"].round(-1).value_counts().sort_index())

st.subheader("Events by vehicle class")
st.bar_chart(df["vehicle_class"].value_counts())

st.subheader("Unit locations")
st.map(df[["latitude", "longitude"]].dropna().drop_duplicates())

st.subheader("Event log")
st.dataframe(df.drop(columns=["synced", "source_id"]).sort_values("time", ascending=False),
             use_container_width=True)
