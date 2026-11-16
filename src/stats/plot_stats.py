"""Static statistical figures from the Spark query outputs (guide section 17)."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402

sys.path.append(".")
from config.settings import QUERY_OUTPUTS, FIGURES  # noqa: E402

Q = QUERY_OUTPUTS
os.makedirs(FIGURES, exist_ok=True)
sns.set_theme(style="whitegrid")


def read(name):
    return pd.read_csv(os.path.join(Q, name + ".csv"))


def main():
    r = read("E02").iloc[0]
    v = ["flow", "speed", "occupancy"]
    M = pd.DataFrame(1.0, index=v, columns=v)
    for a, b, k in [("flow", "speed", "r_flow_speed"),
                    ("occupancy", "speed", "r_occ_speed"),
                    ("flow", "occupancy", "r_flow_occ")]:
        M.loc[a, b] = M.loc[b, a] = r[k]
    plt.figure(figsize=(4.8, 4))
    sns.heatmap(M, annot=True, vmin=-1, vmax=1, cmap="coolwarm", fmt=".3f")
    plt.title("Pearson correlation (pooled, speed>0)")
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/E02_corr.png", dpi=200)
    plt.close()

    e8 = read("E08")
    d = e8.pivot(index="speed_bin", columns="occ_bin", values="n").sort_index(ascending=False)
    plt.figure(figsize=(9, 5))
    sns.heatmap(d, cmap="viridis", norm=matplotlib.colors.LogNorm())
    plt.title("Occupancy vs speed: reading counts (2-D Spark bins)")
    plt.xlabel("occupancy bin (%)")
    plt.ylabel("speed bin (km/h)")
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/E08_occ_speed.png", dpi=200)
    plt.close()

    h = read("E06")
    plt.figure(figsize=(8, 4))
    plt.bar(h["speed_bin"], h["n"], width=4.5)
    plt.yscale("log")
    plt.xlabel("speed bin (km/h)")
    plt.ylabel("readings (log)")
    plt.title("Speed distribution (positive speeds, flow>0)")
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/E06_speed_hist.png", dpi=200)
    plt.close()

    # E01 percentiles as a compact table figure
    e1 = read("E01")
    fig, ax = plt.subplots(figsize=(9, 2.6))
    ax.axis("off")
    ax.table(cellText=e1.astype(str).values, colLabels=e1.columns, loc="center")
    ax.set_title("E01 descriptive statistics")
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/E01_descriptive.png", dpi=200)
    plt.close()

    # E03 within-sensor correlation distribution summary
    e3 = read("E03").iloc[0]
    labels = ["occ-speed p10", "occ-speed p50", "occ-speed p90",
              "flow-speed p10", "flow-speed p50", "flow-speed p90"]
    vals = [float(x) for x in e3["occ_speed_p10_p50_p90"].strip("[]").split(",")] + \
           [float(x) for x in e3["flow_speed_p10_p50_p90"].strip("[]").split(",")]
    plt.figure(figsize=(8, 4))
    plt.bar(labels, vals)
    plt.axhline(0, color="black", linewidth=0.8)
    plt.ylabel("within-sensor correlation")
    plt.xticks(rotation=20, ha="right")
    plt.title("E03 distribution of per-sensor correlations")
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/E03_within_sensor_corr.png", dpi=200)
    plt.close()
    print("statistical figures written to", FIGURES)


if __name__ == "__main__":
    main()
