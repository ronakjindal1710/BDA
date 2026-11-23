"""Streamlit dashboard: GO-MO 2024 smart urban traffic congestion analysis.

Redesigned with production-grade SaaS aesthetics, Lucide vector icons,
clean typography, and standardized Plotly themes.
"""
import os
import sys

# Ensure both repository root and dashboard directory are on sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
D_DIR = os.path.abspath(os.path.dirname(__file__))
if D_DIR not in sys.path:
    sys.path.insert(0, D_DIR)

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.theme import (
    inject_theme,
    render_hero_header,
    render_section_title,
    render_callout,
    style_plot,
    lucide_icon,
    SCALE_CONGESTION,
    SCALE_FLOW,
    PALETTE_PRIMARY,
    PALETTE_SECONDARY,
    PALETTE_SUCCESS,
    PALETTE_WARNING,
    PALETTE_DANGER,
)

try:
    from dashboard.views import (
        render_persistence_view,
        render_hotspot_evolution_view,
        render_congestion_calendar_view,
        render_capacity_utilization_view,
        render_traffic_efficiency_view,
        render_comparison_engine_view,
        render_anomalies_view,
        render_automated_insights_view,
        render_sensor_health_view,
        render_performance_lab_view,
    )
except ModuleNotFoundError:
    from views import (
        render_persistence_view,
        render_hotspot_evolution_view,
        render_congestion_calendar_view,
        render_capacity_utilization_view,
        render_traffic_efficiency_view,
        render_comparison_engine_view,
        render_anomalies_view,
        render_automated_insights_view,
        render_sensor_health_view,
        render_performance_lab_view,
    )

st.set_page_config(
    page_title="GO-MO 2024 Traffic Intelligence",
    layout="wide"
)

# Apply global CSS design system
inject_theme()

D = os.path.join(os.path.dirname(__file__), "data")
REPORTS = os.path.join(os.path.dirname(__file__), "..", "reports")


@st.cache_data
def load(name: str) -> pd.DataFrame:
    path = os.path.join(D, name + ".parquet")
    if not os.path.exists(path):
        return pd.DataFrame()
    return pd.read_parquet(path)


def mean(numerator, denominator):
    return numerator / denominator.clip(lower=1)


# Load core pre-computed tables
hourly = load("hourly")
dh = load("dow_hour")
sh = load("sensor_hour")
sm = load("sensor_month")
corr = load("corr")
dist_speed, dist_flow, dist_occ = load("dist_speed"), load("dist_flow"), load("dist_occupancy")
daytype = load("daytype_hour")

# Load analytical tables
daily = load("daily_congestion")
ep_summary = load("sensor_episodes")
ep_top = load("episodes_top")
health = load("sensor_health")
cap = load("capacity_utilization")
eff = load("traffic_efficiency")
anom = load("anomalies")
bench = load("benchmarks")
dm = load("district_month")

# Top Hero Header
render_hero_header(
    title="Urban Traffic Congestion & Network Intelligence",
    subtitle="Madrid GO-MO Sensor Pipeline (2024) · Apache Spark 3.5 Core · Columnar Parquet Lake · Rule-Based Congestion Baseline",
    badge_text="2024 Madrid Telemetry Baseline",
    status_text="166,337,089 Readings Processed"
)

# ----------------- SIDEBAR FILTERS & CONTROLS -----------------
filter_icon = lucide_icon("filter", size=13, color="#64748B")
sliders_icon = lucide_icon("sliders", size=13, color="#64748B")

st.sidebar.markdown(f'<div class="sidebar-section-title">{filter_icon} Dataset Filters</div>', unsafe_allow_html=True)

months = st.sidebar.multiselect(
    "Observation Months",
    list(range(1, 13)),
    default=list(range(1, 13)),
    format_func=lambda m: f"Month {m:02d}"
)
if not months:
    months = list(range(1, 13))

day = st.sidebar.radio("Schedule Partition", ["All", "Weekday", "Weekend"])

st.sidebar.markdown(f'<div class="sidebar-section-title">{sliders_icon} Display & Sampling Bounds</div>', unsafe_allow_html=True)

sensor_limit = st.sidebar.slider(
    "Corridor Ranking Limit",
    min_value=5,
    max_value=100,
    value=20,
    step=5,
    help="Limits the number of top sensors displayed in rankings, tables, and hotspot charts."
)

max_possible_eval = max(1000, len(months) * 2880)
default_min_eval = min(2000, max(500, len(months) * 150))
step_eval = max(100, int(max_possible_eval / 20))

min_eval = st.sidebar.slider(
    "Minimum Evaluated Intervals",
    min_value=0,
    max_value=max_possible_eval,
    value=default_min_eval,
    step=step_eval,
    help="Excludes sensors with sparse telemetry during the selected month window."
)

# Compute qualifying sensors safely
if not sm.empty:
    s_raw = sm[sm.month.isin(months)].groupby("sensor_id").agg(
        n_eval=("n_eval", "sum"), n_mod=("n_mod", "sum"), n_heavy=("n_heavy", "sum"),
        **({"lat": ("lat", "first"), "lon": ("lon", "first")} if "lat" in sm.columns else {}),
        **({"district": ("district", "first")} if "district" in sm.columns else {})
    ).reset_index()
    s = s_raw[s_raw.n_eval >= min_eval].copy()
    s["pct_congested"] = 100.0 * (s["n_mod"] + s["n_heavy"]) / s["n_eval"].clip(lower=1)
    s["pct_heavy"] = 100.0 * s["n_heavy"] / s["n_eval"].clip(lower=1)

    pct_active = 100.0 * len(s) / max(len(s_raw), 1)
    activity_icon = lucide_icon("activity", size=13, color="#2563EB")
    st.sidebar.markdown(f"""
    <div class="sidebar-stat-box">
        <div class="sidebar-stat-label">{activity_icon} Qualifying Sensors</div>
        <div class="sidebar-stat-value">{len(s):,} <span style="font-size:12px; font-weight:500; color:#64748B;">/ {len(s_raw):,} ({pct_active:.1f}%)</span></div>
    </div>
    """, unsafe_allow_html=True)
else:
    s = pd.DataFrame()

info_icon = lucide_icon("database", size=12, color="#94A3B8")
st.sidebar.markdown(f"""
<div style="font-size: 11.5px; color: #94A3B8; margin-top: 16px; line-height: 1.4;">
    {info_icon} All aggregations computed additively from pre-partitioned Parquet lake.
</div>
""", unsafe_allow_html=True)

# ----------------- MAIN NAVIGATION -----------------
tabs = st.tabs([
    "Overview & Diurnal Profiles",
    "Congestion Intelligence",
    "Road Performance",
    "Anomaly Detection",
    "Sensor Health",
    "Performance Lab",
    "Observations & Report"
])

# ----------------- TAB 1: OVERVIEW & DIURNAL PROFILES -----------------
with tabs[0]:
    h = hourly[hourly.month.isin(months)]
    if day != "All":
        h = h[h.is_weekend == (day == "Weekend")]
    T = h[["n", "n_f", "sum_speed_f", "sum_flow", "sum_occ", "n_eval", "n_mod", "n_heavy"]].sum()

    # Hero KPI Cards
    valid_readings = int(T.n)
    mean_speed_val = T.sum_speed_f / max(T.n_f, 1)
    mean_flow_val = T.sum_flow / max(T.n, 1)
    congested_pct = 100 * (T.n_mod + T.n_heavy) / max(T.n_eval, 1)

    kpi_col1, kpi_col2, kpi_col3, kpi_col4 = st.columns(4)
    with kpi_col1:
        st.markdown(f"""
        <div class="hero-stat-card">
            <div class="hero-stat-header">
                <span class="hero-stat-label">Valid Observations</span>
                {lucide_icon('database', size=16, color='#64748B')}
            </div>
            <div class="hero-stat-value">{valid_readings:,}</div>
            <div class="hero-stat-caption">Quality-verified 15-min slots</div>
        </div>
        """, unsafe_allow_html=True)
    with kpi_col2:
        st.markdown(f"""
        <div class="hero-stat-card">
            <div class="hero-stat-header">
                <span class="hero-stat-label">Mean Positive Speed</span>
                {lucide_icon('gauge', size=16, color='#2563EB')}
            </div>
            <div class="hero-stat-value">{mean_speed_val:.1f} <span style="font-size:14px; font-weight:500; color:#64748B;">km/h</span></div>
            <div class="hero-stat-caption">Excludes missing zero-encodings</div>
        </div>
        """, unsafe_allow_html=True)
    with kpi_col3:
        st.markdown(f"""
        <div class="hero-stat-card">
            <div class="hero-stat-header">
                <span class="hero-stat-label">Mean Vehicle Flow</span>
                {lucide_icon('activity', size=16, color='#10B981')}
            </div>
            <div class="hero-stat-value">{mean_flow_val:.1f} <span style="font-size:14px; font-weight:500; color:#64748B;">veh/h</span></div>
            <div class="hero-stat-caption">Network-wide average volume</div>
        </div>
        """, unsafe_allow_html=True)
    with kpi_col4:
        st.markdown(f"""
        <div class="hero-stat-card">
            <div class="hero-stat-header">
                <span class="hero-stat-label">Congested Share</span>
                {lucide_icon('alert-triangle', size=16, color='#EF4444')}
            </div>
            <div class="hero-stat-value">{congested_pct:.2f}%</div>
            <div class="hero-stat-caption">Moderate + heavy baseline threshold</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 18px;'></div>", unsafe_allow_html=True)

    render_section_title(
        "Diurnal & Monthly Traffic Profiles",
        "Diurnal curve and seasonal variation across evaluated observation intervals.",
        icon_name="clock"
    )

    g = h.groupby("hour")[["n", "n_f", "sum_speed_f", "sum_flow", "sum_occ"]].sum().reset_index()
    g["Mean flow (veh/h)"] = mean(g.sum_flow, g.n)
    g["Mean speed (km/h)"] = mean(g.sum_speed_f, g.n_f)

    fig_diurnal = px.line(
        g,
        x="hour",
        y=["Mean flow (veh/h)", "Mean speed (km/h)"],
        markers=True,
        color_discrete_sequence=[PALETTE_PRIMARY, PALETTE_SECONDARY],
        labels={"hour": "Hour of Day", "value": "Metric Value", "variable": "Metric"}
    )
    style_plot(fig_diurnal, height=360, title="Hourly Diurnal Traffic Profile (Filtered Window)")
    st.plotly_chart(fig_diurnal, use_container_width=True)

    col_m1, col_m2 = st.columns(2)
    with col_m1:
        m = h.groupby("month")[["n", "sum_flow", "sum_speed_f", "n_f"]].sum().reset_index()
        m["Mean flow"] = mean(m.sum_flow, m.n)
        fig_monthly = px.bar(
            m,
            x="month",
            y="Mean flow",
            color="Mean flow",
            color_continuous_scale=SCALE_FLOW,
            labels={"month": "Month of Year", "Mean flow": "Mean Flow (veh/h)"}
        )
        style_plot(fig_monthly, height=320, title="Monthly Mean Traffic Flow (veh/h)")
        st.plotly_chart(fig_monthly, use_container_width=True)

    with col_m2:
        if not daytype.empty:
            d = daytype[daytype.hour.notna()].copy()
            d["Mean flow"] = mean(d.sum_flow, d.n)
            d["Schedule"] = d.is_weekend.map({True: "Weekend", False: "Weekday"})
            fig_dt = px.line(
                d,
                x="hour",
                y="Mean flow",
                color="Schedule",
                markers=True,
                color_discrete_sequence=[PALETTE_PRIMARY, PALETTE_SECONDARY],
                labels={"hour": "Hour of Day", "Mean flow": "Mean Flow (veh/h)"}
            )
            style_plot(fig_dt, height=320, title="Weekday Commuter Peak vs Weekend Volume")
            st.plotly_chart(fig_dt, use_container_width=True)

    render_section_title(
        "Variable Distributions & Linear Correlation",
        "Parametric distributions and Pearson correlation matrix across traffic intensity variables.",
        icon_name="bar-chart-3"
    )

    a, b, c = st.columns(3)
    if not dist_speed.empty:
        fig_s = px.bar(
            dist_speed, x="bin", y="n", log_y=True,
            color_discrete_sequence=[PALETTE_PRIMARY],
            labels={"bin": "Speed Bin (km/h)", "n": "Count (log)"}
        )
        style_plot(fig_s, height=280, title="Speed Distribution (km/h)")
        a.plotly_chart(fig_s, use_container_width=True)

    if not dist_flow.empty:
        fig_f = px.bar(
            dist_flow, x="bin", y="n", log_y=True,
            color_discrete_sequence=[PALETTE_SECONDARY],
            labels={"bin": "Flow Bin (veh/h)", "n": "Count (log)"}
        )
        style_plot(fig_f, height=280, title="Flow Distribution (veh/h)")
        b.plotly_chart(fig_f, use_container_width=True)

    if not dist_occ.empty:
        fig_o = px.bar(
            dist_occ, x="bin", y="n", log_y=True,
            color_discrete_sequence=["#0D9488"],
            labels={"bin": "Occupancy Bin (%)", "n": "Count (log)"}
        )
        style_plot(fig_o, height=280, title="Occupancy Distribution (%)")
        c.plotly_chart(fig_o, use_container_width=True)

    if not corr.empty:
        st.markdown("**Pearson Linear Correlation Matrix**")
        st.dataframe(
            corr.T.rename(columns={0: "Pearson Correlation r"}),
            use_container_width=True
        )

    # Sensor Drill-down
    render_section_title(
        "Corridor & Sensor Individual Drill-Down",
        "Detailed inspection of individual sensor profiles and congestion ranking.",
        icon_name="compass"
    )

    if not s.empty:
        top_sensors = s.sort_values("pct_congested", ascending=False).head(sensor_limit)
        fig_top = px.bar(
            top_sensors,
            x="pct_congested",
            y="sensor_id",
            orientation="h",
            color="pct_congested",
            color_continuous_scale=SCALE_CONGESTION,
            labels={"pct_congested": "Congested Share (%)", "sensor_id": "Sensor ID"}
        )
        fig_top.update_layout(yaxis=dict(autorange="reversed"))
        style_plot(fig_top, height=max(360, len(top_sensors) * 20), title=f"Top {len(top_sensors)} Congested Corridors (Threshold ≥ {min_eval} readings)")
        st.plotly_chart(fig_top, use_container_width=True)

        pick = st.selectbox("Select Sensor for Diurnal Analysis", sorted(s.sensor_id.unique()))
        p = sh[sh.sensor_id == pick].sort_values("hour").copy()
        if not p.empty:
            p["Mean Speed (km/h)"] = mean(p.sum_speed_f, p.n_f)
            p["Congested Share (%)"] = 100 * (p.n_mod + p.n_heavy) / p.n_eval.clip(lower=1)
            fig_p = px.line(
                p,
                x="hour",
                y=["Mean Speed (km/h)", "Congested Share (%)"],
                markers=True,
                color_discrete_sequence=[PALETTE_PRIMARY, PALETTE_DANGER],
                labels={"hour": "Hour of Day", "value": "Metric", "variable": "Indicator"}
            )
            style_plot(fig_p, height=340, title=f"Sensor {pick}: Hourly Speed vs Congestion Profile")
            st.plotly_chart(fig_p, use_container_width=True)
    else:
        render_callout(f"No sensors satisfy the threshold of ≥ {min_eval} evaluated readings in the selected month window. Adjust the sidebar slider.", kind="alert", icon_name="alert-circle")

# ----------------- TAB 2: CONGESTION INTELLIGENCE -----------------
with tabs[1]:
    sub_tabs = st.tabs(["Persistent Bottlenecks", "Hotspot Evolution & Map", "Congestion Calendar"])
    with sub_tabs[0]:
        if not ep_summary.empty:
            render_persistence_view(ep_summary, ep_top, sensor_limit)
        else:
            render_callout("Episode summary dataset is currently unavailable.", kind="info")
    with sub_tabs[1]:
        if not sm.empty:
            render_hotspot_evolution_view(sm, ep_summary, months, sensor_limit)
        else:
            render_callout("Monthly sensor spatial dataset is currently unavailable.", kind="info")
    with sub_tabs[2]:
        if not daily.empty:
            render_congestion_calendar_view(daily, months)
        else:
            render_callout("Daily congestion calendar dataset is currently unavailable.", kind="info")

# ----------------- TAB 3: ROAD PERFORMANCE -----------------
with tabs[2]:
    sub_perf = st.tabs(["Capacity Utilization", "Traffic Efficiency Index", "Comparison Engine"])
    with sub_perf[0]:
        if not cap.empty:
            render_capacity_utilization_view(cap, sensor_limit)
        else:
            render_callout("Capacity utilization dataset is currently unavailable.", kind="info")
    with sub_perf[1]:
        if not eff.empty:
            render_traffic_efficiency_view(eff, sensor_limit)
        else:
            render_callout("Traffic efficiency dataset is currently unavailable.", kind="info")
    with sub_perf[2]:
        if not dm.empty:
            render_comparison_engine_view(sh, sm, dm)
        else:
            render_callout("District comparison dataset is currently unavailable.", kind="info")

# ----------------- TAB 4: ANOMALY DETECTION -----------------
with tabs[3]:
    sub_anom = st.tabs(["Rule-Based Anomaly Detection", "Automated Insights"])
    with sub_anom[0]:
        if not anom.empty:
            render_anomalies_view(anom, sensor_limit)
        else:
            render_callout("No statistical anomaly outliers detected for the selected threshold.", kind="info")
    with sub_anom[1]:
        if not daily.empty and not ep_summary.empty and not health.empty:
            render_automated_insights_view(daily, ep_summary, health)
        else:
            render_callout("Insufficient summary datasets for automated insights generation.", kind="info")

# ----------------- TAB 5: SENSOR HEALTH -----------------
with tabs[4]:
    if not health.empty:
        render_sensor_health_view(health, sensor_limit)
    else:
        render_callout("Sensor health dataset is currently unavailable.", kind="info")

# ----------------- TAB 6: PERFORMANCE LAB -----------------
with tabs[5]:
    if not bench.empty:
        render_performance_lab_view(bench)
    else:
        render_callout("Benchmark dataset is currently unavailable.", kind="info")

# ----------------- TAB 7: OBSERVATIONS & REPORT -----------------
with tabs[6]:
    render_section_title(
        "Empirical Research Findings & Methodology",
        "Comprehensive synthesis of verified dataset characteristics, analytical derivations, and infrastructure behavior.",
        icon_name="file-text"
    )
    p = os.path.join(REPORTS, "observations.md")
    if os.path.exists(p):
        st.markdown(open(p, encoding="utf-8").read())
    else:
        render_callout("Observations markdown report not located at reports/observations.md.", kind="info")

    st.markdown("""
    <div style="border-top: 1px solid #E2E8F0; padding-top: 14px; margin-top: 28px; font-size: 12px; color: #94A3B8;">
        Madrid GO-MO Traffic Dataset (CC-BY 4.0). Evaluation window: calendar year 2024, Madrid local time (naive UTC session).
    </div>
    """, unsafe_allow_html=True)
