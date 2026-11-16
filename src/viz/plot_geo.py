"""Geographical hotspot figures from the D-query outputs (guide section 19).

Coordinates are real: metadata join coverage is 100% for the 4,810 reporting
sensors; 115 metadata records have no latitude/longitude and are excluded.
Writes interactive Plotly HTML maps and static PNG fallbacks.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402

sys.path.append(".")
from config.settings import QUERY_OUTPUTS, FIGURES  # noqa: E402

Q = QUERY_OUTPUTS
os.makedirs(FIGURES, exist_ok=True)


def map_scatter(df, lat, lon, color, size, title, out_html, out_png):
    try:
        fig = px.scatter_map(df, lat=lat, lon=lon, color=color, size=size,
                             hover_name="sensor_id" if "sensor_id" in df.columns else None,
                             color_continuous_scale="YlOrRd", zoom=10,
                             map_style="open-street-map", title=title)
    except AttributeError:  # Plotly < 5.5
        fig = px.scatter_mapbox(df, lat=lat, lon=lon, color=color, size=size,
                                hover_name="sensor_id" if "sensor_id" in df.columns else None,
                                color_continuous_scale="YlOrRd", zoom=10,
                                mapbox_style="open-street-map", title=title)
    fig.update_layout(height=700)
    fig.write_html(os.path.join(FIGURES, out_html))

    # Static fallback: no tile layer, but the geographic layout is real.
    plt.figure(figsize=(8, 7))
    sc = plt.scatter(df[lon], df[lat], c=df[color], s=df[size].clip(lower=5) * 4,
                     cmap="YlOrRd", edgecolor="black", linewidth=0.4)
    plt.colorbar(sc, label=color)
    plt.xlabel("Longitude")
    plt.ylabel("Latitude")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES, out_png), dpi=200)
    plt.close()


def main():
    d02 = pd.read_csv(os.path.join(Q, "D02.csv"))
    map_scatter(d02, "lat", "lon", "pct_congested", "pct_congested",
                "Congestion hotspots: top 5% of sensors by congestion frequency",
                "D02_hotspots.html", "D02_hotspots.png")

    d03 = pd.read_csv(os.path.join(Q, "D03.csv"))
    # D03 has grid-cell coordinates, not sensors; label cells by coordinates.
    d03 = d03.rename(columns={"lat_cell": "lat", "lon_cell": "lon"})
    map_scatter(d03, "lat", "lon", "pct_congested", "sensors",
                "Congestion by 0.01-degree grid cell (>= 3 sensors)",
                "D03_grid.html", "D03_grid.png")

    d05 = pd.read_csv(os.path.join(Q, "D05.csv"))
    plt.figure(figsize=(9, 4.5))
    plt.bar(d05["district"].astype(str), d05["pct_congested"])
    plt.xlabel("Madrid district code")
    plt.ylabel("% congested readings")
    plt.title("Congestion share by district")
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES, "D05_district.png"), dpi=200)
    plt.close()
    print("geographical figures written to", FIGURES)


if __name__ == "__main__":
    main()
