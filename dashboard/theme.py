"""dashboard/theme.py -- Professional design system, Lucide icons, and Plotly theming.

Provides:
- Lucide SVG icon generators (clean, scalable, stroke-based vector icons)
- Global CSS design system (Linear / Stripe / Vercel-inspired clean aesthetics)
- Plotly chart theme standardizer
- Reusable UI component blocks (Metric Cards, Callouts, Insight Banners)
"""
import plotly.graph_objects as go
import streamlit as st


# ==============================================================================
# 1. LUCIDE SVG ICONS
# ==============================================================================
def lucide_icon(name: str, size: int = 16, color: str = "currentColor", stroke_width: float = 2.0) -> str:
    """Return inline SVG for requested Lucide icon."""
    paths = {
        "activity": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
        "alert-triangle": '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
        "alert-circle": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>',
        "arrow-up-right": '<line x1="7" y1="17" x2="17" y2="7"/><polyline points="7 7 17 7 17 17"/>',
        "arrow-down-right": '<line x1="7" y1="7" x2="17" y2="17"/><polyline points="17 7 17 17 7 17"/>',
        "bar-chart-2": '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>',
        "bar-chart-3": '<path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/>',
        "calendar": '<rect width="18" height="18" x="3" y="4" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
        "check-circle": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
        "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
        "cpu": '<rect width="16" height="16" x="4" y="4" rx="2"/><rect width="6" height="6" x="9" y="9" rx="1"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/>',
        "database": '<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/><path d="M3 12c0 1.66 4 3 9 3s9-1.34 9-3"/>',
        "filter": '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>',
        "gauge": '<path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
        "hard-drive": '<line x1="22" y1="12" x2="2" y2="12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><line x1="6" y1="16" x2="6.01" y2="16"/><line x1="10" y1="16" x2="10.01" y2="16"/>',
        "info": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
        "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
        "map-pin": '<path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/>',
        "shield-check": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>',
        "trending-up": '<polyline points="23 6 13.5 15.5 8.5 10.5 1 18"/><polyline points="17 6 23 6 23 12"/>',
        "trending-down": '<polyline points="23 18 13.5 8.5 8.5 13.5 1 6"/><polyline points="17 18 23 18 23 12"/>',
        "zap": '<polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>',
        "sliders": '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>',
        "file-text": '<path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/><line x1="10" y1="9" x2="8" y2="9"/>',
        "terminal": '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>',
        "compass": '<circle cx="12" cy="12" r="10"/><polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76"/>',
        "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
        "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
        "git-compare": '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/><path d="M13 6h3a2 2 0 0 1 2 2v7"/><path d="M11 18H8a2 2 0 0 1-2-2V9"/>',
    }
    inner = paths.get(name, '<circle cx="12" cy="12" r="10"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="{stroke_width}" '
        f'stroke-linecap="round" stroke-linejoin="round" class="lucide lucide-{name}" '
        f'style="display:inline-block; vertical-align: -2px; flex-shrink: 0;">'
        f'{inner}</svg>'
    )


# ==============================================================================
# 2. GLOBAL CSS DESIGN SYSTEM
# ==============================================================================
GLOBAL_CSS = """
<style>
/* --- Font & Base Layout --- */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif !important;
    letter-spacing: -0.011em;
    color: #0F172A;
}

.hero-stat-value, div[data-testid="stMetricValue"], .sidebar-stat-value {
    font-variant-numeric: tabular-nums;
}

/* Subtle page background */
.stApp {
    background-color: #F8FAFC;
}

/* Hide default streamlit clutter */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
header[data-testid="stHeader"] {
    background: transparent !important;
}

/* Main Container Padding */
.main .block-container {
    padding-top: 1.5rem !important;
    padding-bottom: 3rem !important;
    max-width: 1400px;
}

/* --- Professional Top Hero Header --- */
.dashboard-header-container {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 20px 24px;
    margin-bottom: 24px;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
}
.dashboard-badge-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
}
.system-tag {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #475569;
    background: #F1F5F9;
    padding: 3px 8px;
    border-radius: 4px;
    border: 1px solid #E2E8F0;
}
.status-indicator {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background-color: #10B981;
    display: inline-block;
}
.dashboard-title {
    font-size: 22px;
    font-weight: 700;
    color: #0F172A;
    margin: 0 0 6px 0;
    letter-spacing: -0.025em;
    line-height: 1.25;
}
.dashboard-subtitle {
    font-size: 13px;
    color: #64748B;
    margin: 0;
    line-height: 1.4;
}

/* --- Metric Cards --- */
div[data-testid="stMetric"] {
    background-color: #FFFFFF !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 8px !important;
    padding: 16px 18px !important;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03) !important;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
div[data-testid="stMetric"]:hover {
    border-color: #CBD5E1 !important;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05) !important;
}
div[data-testid="stMetricLabel"] {
    font-size: 12px !important;
    font-weight: 600 !important;
    text-transform: uppercase !important;
    letter-spacing: 0.04em !important;
    color: #64748B !important;
    margin-bottom: 6px !important;
}
div[data-testid="stMetricValue"] {
    font-size: 24px !important;
    font-weight: 700 !important;
    color: #0F172A !important;
    letter-spacing: -0.02em !important;
}
div[data-testid="stMetricDelta"] {
    font-size: 12px !important;
    font-weight: 500 !important;
}

/* Custom Hero Stat Card */
.hero-stat-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 16px 20px;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
    height: 100%;
}
.hero-stat-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 8px;
}
.hero-stat-label {
    font-size: 12px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #64748B;
}
.hero-stat-value {
    font-size: 24px;
    font-weight: 700;
    color: #0F172A;
    letter-spacing: -0.02em;
    line-height: 1.1;
    margin-bottom: 4px;
}
.hero-stat-caption {
    font-size: 11px;
    color: #94A3B8;
}

/* --- Clean Modern Tabs --- */
.stTabs [data-baseweb="tab-list"] {
    gap: 24px;
    border-bottom: 1px solid #E2E8F0;
    background-color: transparent;
    padding-bottom: 2px;
    margin-bottom: 20px;
}
.stTabs [data-baseweb="tab"] {
    height: 42px;
    padding: 8px 4px !important;
    background-color: transparent !important;
    border: none !important;
    font-size: 13.5px !important;
    font-weight: 500 !important;
    color: #64748B !important;
    border-bottom: 2px solid transparent !important;
    border-radius: 0 !important;
    transition: color 0.15s ease, border-color 0.15s ease !important;
}
.stTabs [data-baseweb="tab"]:hover {
    color: #0F172A !important;
}
.stTabs [aria-selected="true"] {
    color: #2563EB !important;
    font-weight: 600 !important;
    border-bottom: 2px solid #2563EB !important;
}

/* --- Section Headers --- */
.section-header {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 16px;
    font-weight: 600;
    color: #0F172A;
    letter-spacing: -0.015em;
    margin: 20px 0 6px 0;
}
.section-subtitle {
    font-size: 13px;
    color: #64748B;
    margin-bottom: 16px;
    line-height: 1.4;
}

/* --- Callout Banners --- */
.custom-callout {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    padding: 12px 16px;
    border-radius: 6px;
    font-size: 13px;
    line-height: 1.5;
    margin: 14px 0;
}
.callout-info {
    background-color: #F8FAFC;
    border: 1px solid #E2E8F0;
    color: #334155;
}
.callout-note {
    background-color: #F8FAFC;
    border-left: 3px solid #2563EB;
    border-top: 1px solid #E2E8F0;
    border-right: 1px solid #E2E8F0;
    border-bottom: 1px solid #E2E8F0;
    color: #334155;
}
.callout-alert {
    background-color: #FEF2F2;
    border-left: 3px solid #EF4444;
    border-top: 1px solid #FEE2E2;
    border-right: 1px solid #FEE2E2;
    border-bottom: 1px solid #FEE2E2;
    color: #991B1B;
}

/* --- Sidebar Styling --- */
section[data-testid="stSidebar"] {
    background-color: #F8FAFC !important;
    border-right: 1px solid #E2E8F0 !important;
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 2rem !important;
    padding-left: 1.25rem !important;
    padding-right: 1.25rem !important;
}
.sidebar-section-title {
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #64748B;
    margin: 18px 0 10px 0;
    display: flex;
    align-items: center;
    gap: 6px;
}
.sidebar-stat-box {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 6px;
    padding: 10px 12px;
    margin: 12px 0;
}
.sidebar-stat-label {
    font-size: 11px;
    font-weight: 600;
    text-transform: uppercase;
    color: #64748B;
    display: flex;
    align-items: center;
    gap: 6px;
}
.sidebar-stat-value {
    font-size: 16px;
    font-weight: 700;
    color: #0F172A;
    margin-top: 3px;
}

/* --- DataFrames & Tables --- */
[data-testid="stDataFrame"] {
    border: 1px solid #E2E8F0 !important;
    border-radius: 6px !important;
    overflow: hidden;
}

/* --- Buttons --- */
button[kind="primary"] {
    background-color: #2563EB !important;
    color: #FFFFFF !important;
    border-radius: 6px !important;
    font-weight: 500 !important;
    font-size: 13px !important;
    border: none !important;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05) !important;
}
button[kind="secondary"] {
    background-color: #FFFFFF !important;
    color: #0F172A !important;
    border: 1px solid #E2E8F0 !important;
    border-radius: 6px !important;
    font-weight: 500 !important;
    font-size: 13px !important;
}
button[kind="secondary"]:hover {
    border-color: #CBD5E1 !important;
    background-color: #F8FAFC !important;
}

/* --- Insight Cards Grid --- */
.insight-card {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 8px;
    padding: 16px 18px;
    margin-bottom: 14px;
    box-shadow: 0 1px 2px rgba(0, 0, 0, 0.02);
}
.insight-tag {
    font-size: 10.5px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 3px 8px;
    border-radius: 4px;
    margin-bottom: 8px;
}
.insight-tag-danger {
    background-color: #FEF2F2;
    color: #DC2626;
    border: 1px solid #FEE2E2;
}
.insight-tag-success {
    background-color: #F0FDF4;
    color: #16A34A;
    border: 1px solid #DCFCE7;
}
.insight-tag-warning {
    background-color: #FFFBEB;
    color: #D97706;
    border: 1px solid #FEF3C7;
}
.insight-tag-info {
    background-color: #EFF6FF;
    color: #2563EB;
    border: 1px solid #DBEAFE;
}
.insight-body {
    font-size: 13.5px;
    color: #1E293B;
    line-height: 1.55;
    margin: 0;
}
</style>
"""


def inject_theme():
    """Inject global CSS rules into the Streamlit session."""
    st.markdown(GLOBAL_CSS, unsafe_allow_html=True)


# ==============================================================================
# 3. PLOTLY THEME STANDARDIZATION
# ==============================================================================
PALETTE_PRIMARY = "#2563EB"
PALETTE_SECONDARY = "#64748B"
PALETTE_SUCCESS = "#10B981"
PALETTE_WARNING = "#F59E0B"
PALETTE_DANGER = "#EF4444"

# Refined sequential and diverging scales (no generic turbo/rainbow)
SCALE_CONGESTION = ["#FEF2F2", "#FECACA", "#F87171", "#DC2626", "#991B1B"]
SCALE_FLOW = ["#EFF6FF", "#BFDBFE", "#60A5FA", "#2563EB", "#1E40AF"]
SCALE_UTILIZATION = ["#F8FAFC", "#CBD5E1", "#94A3B8", "#F59E0B", "#EF4444"]
SCALE_HEATMAP = ["#F8FAFC", "#E2E8F0", "#94A3B8", "#475569", "#0F172A"]
SCALE_VIRIDIS_CLEAN = ["#F0FDF4", "#BBF7D0", "#34D399", "#059669", "#064E3B"]


def style_plot(fig: go.Figure, height: int = 380, title: str = None) -> go.Figure:
    """Apply professional, publication-grade styling to any Plotly chart."""
    font_family = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"

    layout_update = dict(
        font=dict(family=font_family, size=12, color="#475569"),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(l=44, r=24, t=48 if title else 24, b=40),
        height=height,
        hoverlabel=dict(
            bgcolor="#0F172A",
            font_size=12,
            font_family=font_family,
            font_color="#FFFFFF",
            bordercolor="#0F172A",
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
            font=dict(size=11, color="#475569"),
            bgcolor="rgba(255,255,255,0.85)",
        ),
    )

    if title:
        layout_update["title"] = dict(
            text=title,
            font=dict(size=13.5, color="#0F172A", family=font_family, weight=600),
            x=0,
            xanchor="left",
            y=0.98,
        )

    fig.update_layout(**layout_update)
    fig.update_xaxes(
        gridcolor="#F1F5F9",
        linecolor="#E2E8F0",
        zerolinecolor="#E2E8F0",
        tickfont=dict(size=11, color="#64748B"),
        title_font=dict(size=12, color="#334155", family=font_family),
    )
    fig.update_yaxes(
        gridcolor="#F1F5F9",
        linecolor="#E2E8F0",
        zerolinecolor="#E2E8F0",
        tickfont=dict(size=11, color="#64748B"),
        title_font=dict(size=12, color="#334155", family=font_family),
    )
    return fig


# ==============================================================================
# 4. REUSABLE UI BLOCKS
# ==============================================================================
def render_hero_header(
    title: str = "Smart Urban Traffic Congestion Analysis",
    subtitle: str = "GO-MO Madrid Traffic Big Data Pipeline · Apache Spark 3.5 · Parquet Lake · MongoDB Serving",
    badge_text: str = "2024 Madrid Network Baseline",
    status_text: str = "166.3M Observations Processed"
):
    """Render top hero header block."""
    db_icon = lucide_icon("database", size=13, color="#475569")
    html = f"""
    <div class="dashboard-header-container">
        <div class="dashboard-badge-bar">
            <span class="system-tag"><span class="status-indicator"></span>{status_text}</span>
            <span class="system-tag">{db_icon}{badge_text}</span>
        </div>
        <h1 class="dashboard-title">{title}</h1>
        <p class="dashboard-subtitle">{subtitle}</p>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def render_section_title(title: str, subtitle: str = None, icon_name: str = "bar-chart-2"):
    """Render section title with Lucide icon and subtitle."""
    icon_svg = lucide_icon(icon_name, size=18, color="#2563EB")
    st.markdown(f'<div class="section-header">{icon_svg}<span>{title}</span></div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<div class="section-subtitle">{subtitle}</div>', unsafe_allow_html=True)


def render_callout(text: str, kind: str = "note", icon_name: str = None):
    """Render a clean information callout."""
    if not icon_name:
        icon_name = "alert-triangle" if kind == "alert" else "info"
    color = "#EF4444" if kind == "alert" else "#2563EB"
    icon_svg = lucide_icon(icon_name, size=16, color=color)
    st.markdown(
        f'<div class="custom-callout callout-{kind}">{icon_svg}<div>{text}</div></div>',
        unsafe_allow_html=True
    )
