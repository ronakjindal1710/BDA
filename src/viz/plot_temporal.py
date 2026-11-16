"""Static temporal figures from the query catalogue (guide section 18)."""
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
    b01 = read("B01")
    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    for a, (c, t) in zip(ax, [("avg_flow", "Mean flow"), ("avg_speed", "Mean speed"),
                              ("avg_occ", "Mean occupancy")]):
        a.plot(b01["hour"], b01[c], marker="o")
        a.set_title(t + " by hour")
        a.set_xlabel("Hour of day")
        a.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(f"{FIGURES}/B01_hourly.png", dpi=200)
    plt.close(fig)

    b05 = read("B05")
    plt.figure(figsize=(8, 4))
    plt.plot(b05["hour"], b05["wkday_flow"], label="Weekday", marker="o")
    plt.plot(b05["hour"], b05["wkend_flow"], label="Weekend", marker="o")
    plt.xlabel("Hour")
    plt.ylabel("Mean flow (veh/h)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/B05_weekday_weekend.png", dpi=200)
    plt.close()

    b06 = read("B06")
    plt.figure(figsize=(9, 4))
    plt.bar(b06["month"], b06["avg_flow"])
    plt.xlabel("Month")
    plt.ylabel("Mean flow (veh/h)")
    plt.xticks(range(1, 13))
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/B06_monthly.png", dpi=200)
    plt.close()

    b09 = read("B09").pivot(index="dow", columns="hour", values="pct_congested")
    plt.figure(figsize=(12, 3.8))
    sns.heatmap(b09, cmap="YlOrRd", cbar_kws={"label": "% readings congested"})
    plt.ylabel("Weekday (1=Mon)")
    plt.xlabel("Hour")
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/B09_heatmap.png", dpi=200)
    plt.close()

    b04 = read("B04_mod").pivot(index="dow", columns="hour", values="avg_flow")
    plt.figure(figsize=(12, 3.8))
    sns.heatmap(b04, cmap="magma")
    plt.ylabel("Weekday (1=Mon)")
    plt.xlabel("Hour")
    plt.title("Mean flow by weekday and hour")
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/B04_dow_hour_heatmap.png", dpi=200)
    plt.close()

    b07 = read("B07").copy()
    b07["period"] = b07["period"] + " (" + b07["is_weekend"].map({False: "weekday", True: "weekend"}) + ")"
    plt.figure(figsize=(9, 4))
    plt.bar(b07["period"], b07["avg_flow"])
    plt.ylabel("Mean flow (veh/h)")
    plt.xticks(rotation=20, ha="right")
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/B07_peaks.png", dpi=200)
    plt.close()

    c02 = read("C02")
    plt.figure(figsize=(9, 4))
    plt.plot(c02["hour"], c02["pct_moderate"], marker="o", label="moderate")
    plt.plot(c02["hour"], c02["pct_heavy"], marker="o", label="heavy")
    plt.xlabel("Hour")
    plt.ylabel("% of evaluated readings")
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/C02_congestion_by_hour.png", dpi=200)
    plt.close()

    c05 = read("C05")
    plt.figure(figsize=(9, 4))
    plt.bar(c05["month"], c05["pct_moderate"], label="moderate", alpha=0.8)
    plt.bar(c05["month"], c05["pct_heavy"], bottom=c05["pct_moderate"], label="heavy", alpha=0.8)
    plt.xlabel("Month")
    plt.ylabel("% of evaluated readings")
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/C05_congestion_by_month.png", dpi=200)
    plt.close()

    f09 = read("F09")
    f09["d"] = pd.to_datetime(f09["d"])
    plt.figure(figsize=(12, 4))
    plt.plot(f09["d"], f09["daily_avg"], alpha=0.4, label="daily mean")
    plt.plot(f09["d"], f09["ma7"], linewidth=2, label="7-day moving average")
    plt.xlabel("Date")
    plt.ylabel("Mean speed (km/h)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/F09_moving_average.png", dpi=200)
    plt.close()

    a10 = read("A10")
    plt.figure(figsize=(9, 4))
    plt.plot(a10["month"], a10["avg_flow"], marker="o")
    plt.xticks(range(1, 13))
    plt.xlabel("Month")
    plt.ylabel("Mean flow (veh/h)")
    plt.tight_layout()
    plt.savefig(f"{FIGURES}/A10_monthly_flow.png", dpi=200)
    plt.close()
    print("temporal figures written to", FIGURES)


if __name__ == "__main__":
    main()
