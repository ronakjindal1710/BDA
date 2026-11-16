"""Threshold evidence figures from T01-T03 (guide section 16 / decision record)."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.append(".")
from config.settings import QUERY_OUTPUTS, FIGURES, T_HEAVY, T_MODERATE  # noqa: E402

Q = QUERY_OUTPUTS
os.makedirs(FIGURES, exist_ok=True)


def main():
    t01 = pd.read_csv(os.path.join(Q, "T01.csv"))
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.2))
    ax[0].bar(t01["ratio_bin"], t01["n"], width=0.045)
    ax[0].axvline(T_HEAVY, color="red", linestyle="--", label=f"T_HEAVY={T_HEAVY}")
    ax[0].axvline(T_MODERATE, color="orange", linestyle="--", label=f"T_MODERATE={T_MODERATE}")
    ax[0].set_xlabel("speed / ref_speed (0.05 bins)")
    ax[0].set_ylabel("readings")
    ax[0].set_title("T01 speed-ratio histogram")
    ax[0].legend()
    cum = t01.sort_values("ratio_bin")
    ax[1].plot(cum["ratio_bin"], cum["n"].cumsum() / cum["n"].sum() * 100, marker="o", ms=3)
    ax[1].axvline(T_HEAVY, color="red", linestyle="--")
    ax[1].axvline(T_MODERATE, color="orange", linestyle="--")
    ax[1].set_xlabel("speed / ref_speed")
    ax[1].set_ylabel("cumulative % of readings")
    ax[1].set_title("Cumulative distribution")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES, "T01_ratio_histogram.png"), dpi=200)
    plt.close(fig)

    t02 = pd.read_csv(os.path.join(Q, "T02.csv"))
    fig, ax1 = plt.subplots(figsize=(9, 4.2))
    ax1.plot(t02["ratio_band"], t02["pct_at_or_above_crit"], marker="o", color="tab:red",
             label="% readings at/above occ_crit")
    ax1.set_xlabel("speed / ref_speed band (0.1)")
    ax1.set_ylabel("% at/above critical occupancy")
    ax2 = ax1.twinx()
    ax2.plot(t02["ratio_band"], t02["avg_occ"], marker="s", color="tab:blue",
             alpha=0.6, label="mean occupancy")
    ax2.set_ylabel("mean occupancy (%)")
    ax1.axvline(T_HEAVY, color="red", linestyle="--")
    ax1.axvline(T_MODERATE, color="orange", linestyle="--")
    ax1.set_title("T02 occupancy corroboration by speed-ratio band")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES, "T02_occupancy_corroboration.png"), dpi=200)
    plt.close(fig)

    t03 = pd.read_csv(os.path.join(Q, "T03.csv")).iloc[0]
    cols = [c for c in t03.index if c.startswith("pct_lt_")]
    vals = [float(t03[c]) for c in cols]
    labels = [c.replace("pct_lt_0", "0.").replace("pct_lt_", "") for c in cols]
    plt.figure(figsize=(8, 4))
    plt.bar(labels, vals)
    plt.xlabel("speed-ratio threshold")
    plt.ylabel("% of evaluated readings below threshold")
    plt.title("T03 threshold sensitivity (no cliff between adjacent values)")
    plt.tight_layout()
    plt.savefig(os.path.join(FIGURES, "T03_sensitivity.png"), dpi=200)
    plt.close()
    print("threshold figures written to", FIGURES)


if __name__ == "__main__":
    main()
