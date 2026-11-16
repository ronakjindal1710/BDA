"""Streamlit dashboard: GO-MO 2024 smart urban traffic congestion analysis.

Run: streamlit run dashboard/app.py
It reads only dashboard/data/*.parquet (produced once by Spark), so filters are
instant and do not need Spark/HDFS/MongoDB.
"""
import os

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="GO-MO 2024 Traffic Congestion", layout="wide")
D = os.path.join(os.path.dirname(__file__), "data")
REPORTS = os.path.join(os.path.dirname(__file__), "..", "reports")


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(os.path.join(D, name + ".parquet"))


def mean(numerator, denominator):
    return numerator / denominator.clip(lower=1)


hourly = load("hourly")
dh = load("dow_hour")
sh = load("sensor_hour")
sm = load("sensor_month")
corr = load("corr")
dist_speed, dist_flow, dist_occ = load("dist_speed"), load("dist_flow"), load("dist_occupancy")
daytype = load("daytype_hour") if os.path.exists(os.path.join(D, "daytype_hour.parquet")) else None

st.title("Smart Urban Traffic Congestion Analysis: GO-MO 2024")
st.caption("Madrid 15-minute traffic sensors · Spark SQL · Parquet · MongoDB · Streamlit/Plotly")

# ---------------- filters ----------------
months = st.sidebar.multiselect("Months", list(range(1, 13)), default=list(range(1, 13)))
day = st.sidebar.radio("Day type", ["All", "Weekday", "Weekend"])
min_eval = st.sidebar.slider("Min evaluated readings per sensor", 0, 10000, 2000, 500)
st.sidebar.caption("KPIs are recomputed from additive counts/sums, never from raw rows.")

h = hourly[hourly.month.isin(months)]
if day != "All":
    h = h[h.is_weekend == (day == "Weekend")]
T = h[["n", "n_f", "sum_speed_f", "sum_flow", "sum_occ", "n_eval", "n_mod", "n_heavy"]].sum()

c1, c2, c3, c4 = st.columns(4)
c1.metric("Valid readings", f"{int(T.n):,}")
c2.metric("Mean speed (positive speeds)", f"{T.sum_speed_f / max(T.n_f, 1):.1f} km/h")
c3.metric("Mean flow", f"{T.sum_flow / max(T.n, 1):.1f} veh/h")
c4.metric("Congested share", f"{100 * (T.n_mod + T.n_heavy) / max(T.n_eval, 1):.2f}%")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    ["Temporal", "Congestion", "Sensors", "Hotspot map", "Statistics", "Observations"])

with tab1:
    g = h.groupby("hour")[["n", "n_f", "sum_speed_f", "sum_flow", "sum_occ"]].sum().reset_index()
    g["Mean flow"] = mean(g.sum_flow, g.n)
    g["Mean speed"] = mean(g.sum_speed_f, g.n_f)
    st.plotly_chart(px.line(g, x="hour", y=["Mean flow", "Mean speed"], markers=True,
                            title="Hourly profile (filtered)"), use_container_width=True)
    m = h.groupby("month")[["n", "sum_flow", "sum_speed_f", "n_f"]].sum().reset_index()
    m["Mean flow"] = mean(m.sum_flow, m.n)
    m["Mean speed"] = mean(m.sum_speed_f, m.n_f)
    st.plotly_chart(px.bar(m, x="month", y="Mean flow", title="Monthly mean flow (filtered)"),
                    use_container_width=True)
    if daytype is not None:
        d = daytype[daytype.hour.notna()].copy()
        d["Mean flow"] = mean(d.sum_flow, d.n)
        d["Day type"] = d.is_weekend.map({True: "Weekend", False: "Weekday"})
        st.plotly_chart(px.line(d, x="hour", y="Mean flow", color="Day type", markers=True,
                                title="Weekday vs weekend hourly flow"), use_container_width=True)

with tab2:
    d = dh[dh.month.isin(months)].groupby(["dow", "hour"])[["n_eval", "n_mod", "n_heavy"]].sum().reset_index()
    d["pct"] = 100 * (d.n_mod + d.n_heavy) / d.n_eval.clip(lower=1)
    st.plotly_chart(px.density_heatmap(d, x="hour", y="dow", z="pct", histfunc="avg",
                                       color_continuous_scale="YlOrRd",
                                       title="% congested readings by weekday (1=Mon) and hour"),
                    use_container_width=True)
    mm = h.groupby("month")[["n_eval", "n_mod", "n_heavy"]].sum().reset_index()
    st.plotly_chart(px.bar(mm, x="month", y=["n_mod", "n_heavy"],
                           title="Congested readings by month (moderate/heavy)"),
                    use_container_width=True)

s = sm[sm.month.isin(months)].groupby("sensor_id").agg(
    n_eval=("n_eval", "sum"), n_mod=("n_mod", "sum"), n_heavy=("n_heavy", "sum"),
    **({"lat": ("lat", "first"), "lon": ("lon", "first")} if "lat" in sm.columns else {})
).reset_index()
s = s[s.n_eval >= min_eval].copy()
s["pct_congested"] = 100 * (s.n_mod + s.n_heavy) / s.n_eval.clip(lower=1)
s["pct_heavy"] = 100 * s.n_heavy / s.n_eval.clip(lower=1)

with tab3:
    top = s.sort_values("pct_congested", ascending=False).head(20)
    st.plotly_chart(px.bar(top, x="pct_congested", y="sensor_id", orientation="h",
                           title="Top 20 sensors by congestion frequency (filtered)"),
                    use_container_width=True)
    if len(s):
        pick = st.selectbox("Sensor drill-down", sorted(s.sensor_id.unique()))
        p = sh[sh.sensor_id == pick].copy()
        p["Mean speed"] = mean(p.sum_speed_f, p.n_f)
        p["% congested"] = 100 * (p.n_mod + p.n_heavy) / p.n_eval.clip(lower=1)
        st.plotly_chart(px.line(p, x="hour", y=["Mean speed", "% congested"], markers=True,
                                title=f"Sensor {pick}: hourly profile"), use_container_width=True)
    if "district_month" in [f[:-8] for f in os.listdir(D) if f.endswith(".parquet")]:
        dm = pd.read_parquet(os.path.join(D, "district_month.parquet"))
        dm = dm[dm.month.isin(months)].groupby("district")[["n_eval", "n_mod", "n_heavy"]].sum().reset_index()
        dm["pct_congested"] = 100 * (dm.n_mod + dm.n_heavy) / dm.n_eval.clip(lower=1)
        st.plotly_chart(px.bar(dm.sort_values("pct_congested", ascending=False),
                               x="district", y="pct_congested",
                               title="Congestion share by Madrid district"), use_container_width=True)

with tab4:
    if "lat" in s.columns and s.lat.notna().any():
        gm = s[s.lat.notna()].copy()
        fig = px.scatter_map(gm, lat="lat", lon="lon", color="pct_congested",
                             size="pct_congested", hover_name="sensor_id", zoom=10,
                             map_style="open-street-map", color_continuous_scale="YlOrRd",
                             title="Congestion hotspot map (sensor = point)")
        fig.update_layout(height=650)
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Hotspots are sensors with high congestion frequency, not verified road segments.")
    else:
        st.info("No sensor coordinates in the metadata, so no map is shown (see report section 19).")

with tab5:
    a, b, c = st.columns(3)
    for col, area in zip(["speed", "flow", "occupancy"], [a, b, c]):
        area.plotly_chart(px.bar(load("dist_" + col), x="bin", y="n",
                                 title=f"{col} distribution", log_y=True),
                          use_container_width=True)
    st.dataframe(corr.T.rename(columns={0: "value"}))

with tab6:
    p = os.path.join(REPORTS, "observations.md")
    st.markdown(open(p, encoding="utf-8").read() if os.path.exists(p) else "Write findings in reports/observations.md.")
    st.caption("Data: GO-MO (CC-BY 4.0). Analysis window: calendar year 2024, Madrid local time.")
