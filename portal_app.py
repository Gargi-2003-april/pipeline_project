import time

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

from config import API_URL

st.set_page_config(page_title="Pipeline Mainline Monitoring", layout="wide")


@st.cache_data(ttl=2)
def fetch(endpoint: str):
    try:
        resp = requests.get(f"{API_URL}{endpoint}", timeout=5)
        resp.raise_for_status()
        return resp.json()
    except requests.exceptions.RequestException as e:
        st.error(f"Could not reach backend API at {API_URL}. Is main.py running? ({e})")
        return None


def post(endpoint: str):
    try:
        requests.post(f"{API_URL}{endpoint}", timeout=5)
    except requests.exceptions.RequestException:
        pass


st.title("AI Pipeline Mainline Monitoring System")

with st.sidebar:
    st.header("Controls")
    auto_refresh = st.checkbox("Auto-refresh every 3s", value=True)
    if st.button("Refresh now"):
        st.cache_data.clear()

stations = fetch("/stations")
latest = fetch("/readings/latest")
alerts = fetch("/alerts")

if stations is None:
    st.stop()

latest_by_station = {r["station_id"]: r for r in (latest or [])}

# ---------- Top-level status ----------
active_leaks = [a for a in (alerts or []) if not a["acknowledged"]]
col1, col2, col3 = st.columns(3)
col1.metric("Stations online", f"{len(latest_by_station)}/{len(stations)}")
col2.metric("Unacknowledged alerts", len(active_leaks))
overall_status = "LEAK DETECTED" if active_leaks else "Normal"
col3.metric("Pipeline status", overall_status)

st.divider()

# ---------- Pipeline schematic ----------
st.subheader("Pipeline overview")
fig = go.Figure()
xs = [s["distance_km"] for s in stations]
ys = [0 for _ in stations]
colors = []
labels = []
for s in stations:
    r = latest_by_station.get(s["id"])
    if r is None:
        colors.append("gray")
    elif r["is_anomaly"]:
        colors.append("red")
    else:
        colors.append("green")
    labels.append(f"{s['name']}<br>{s['distance_km']} km")

fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color="lightgray", width=6), showlegend=False))
fig.add_trace(go.Scatter(
    x=xs, y=ys, mode="markers+text", text=[s["id"] for s in stations],
    textposition="top center", marker=dict(size=22, color=colors), showlegend=False,
    hovertext=labels, hoverinfo="text",
))
fig.update_yaxes(visible=False, range=[-1, 1])
fig.update_xaxes(title="Distance along pipeline (km)")
fig.update_layout(height=220, margin=dict(t=10, b=40))
st.plotly_chart(fig, use_container_width=True)

st.divider()

# ---------- Per-station metrics ----------
st.subheader("Station readings")
cols = st.columns(len(stations))
for col, s in zip(cols, stations):
    r = latest_by_station.get(s["id"])
    with col:
        st.markdown(f"**{s['id']}**")
        if r is None:
            st.write("No data yet")
        else:
            delta_color = "inverse" if r["is_anomaly"] else "normal"
            st.metric("Pressure", f"{r['pressure']:.1f}", delta=f"{r['pressure']-s['baseline_pressure']:.1f}")
            st.metric("Flow", f"{r['flow']:.1f}", delta=f"{r['flow']-s['baseline_flow']:.1f}")
            if r["is_anomaly"]:
                st.error("Anomaly")
            else:
                st.success("Normal")

st.divider()

# ---------- History chart ----------
st.subheader("Pressure history")
station_choice = st.selectbox("Select station", [s["id"] for s in stations])
history = fetch(f"/readings/history/{station_choice}?limit=150")
if history:
    df = pd.DataFrame(history)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=df["timestamp"], y=df["pressure"], mode="lines", name="Pressure"))
    anomalies = df[df["is_anomaly"]]
    if not anomalies.empty:
        fig2.add_trace(go.Scatter(
            x=anomalies["timestamp"], y=anomalies["pressure"], mode="markers",
            marker=dict(color="red", size=9), name="Anomaly",
        ))
    fig2.update_layout(height=350, margin=dict(t=10, b=10))
    st.plotly_chart(fig2, use_container_width=True)
else:
    st.write("No history yet for this station.")

st.divider()

# ---------- Alerts ----------
st.subheader("Alerts")
if alerts:
    for a in alerts:
        with st.container(border=True):
            c1, c2 = st.columns([5, 1])
            with c1:
                sev_icon = {"high": "🔴", "medium": "🟠", "low": "🟡"}.get(a["severity"], "⚪")
                st.markdown(
                    f"{sev_icon} **{a['station_id']}** — {a['description']}  \n"
                    f"Estimated location: {a['estimated_location_km']} km · "
                    f"{a['timestamp']} · score {a['anomaly_score']:.3f}"
                )
            with c2:
                if a["acknowledged"]:
                    st.write("Acknowledged")
                else:
                    if st.button("Acknowledge", key=f"ack-{a['id']}"):
                        post(f"/alerts/{a['id']}/acknowledge")
                        st.cache_data.clear()
                        st.rerun()
else:
    st.write("No alerts yet.")

if auto_refresh:
    time.sleep(3)
    st.rerun()
