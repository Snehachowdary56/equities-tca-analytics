"""
Generate TCA charts (PNG) into outputs/.

Run: python src/visualize.py   (run analysis.py first)
"""
from __future__ import annotations

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")

NAVY = "#1f3864"
ACCENT = "#2e75b6"
GOOD = "#2e7d32"
BAD = "#c62828"


def _save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, name), dpi=130, bbox_inches="tight")
    plt.close(fig)


def chart_is_distribution(order_tca: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(order_tca["is_bps"], bins=50, color=ACCENT, edgecolor="white")
    mean = order_tca["is_bps"].mean()
    ax.axvline(mean, color=BAD, linestyle="--", linewidth=1.5, label=f"mean {mean:.2f} bps")
    ax.set_title("Distribution of Implementation Shortfall", color=NAVY, fontweight="bold")
    ax.set_xlabel("Implementation shortfall (bps)")
    ax.set_ylabel("Orders")
    ax.legend()
    _save(fig, "is_distribution.png")


def chart_eff_spread_by_venue() -> None:
    v = pd.read_csv(os.path.join(DATA_DIR, "agg_by_venue.csv")).sort_values("avg_eff_spread_bps")
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(v["venue"], v["avg_eff_spread_bps"], color=NAVY)
    ax.set_title("Average Effective Spread by Venue", color=NAVY, fontweight="bold")
    ax.set_xlabel("Venue")
    ax.set_ylabel("Effective spread (bps)")
    for i, val in enumerate(v["avg_eff_spread_bps"]):
        ax.text(i, val, f"{val:.2f}", ha="center", va="bottom", fontsize=9)
    _save(fig, "eff_spread_by_venue.png")


def chart_is_by_size() -> None:
    b = pd.read_csv(os.path.join(DATA_DIR, "agg_by_size_bucket.csv"))
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(b["size_bucket"].astype(str), b["avg_is_bps"], color=ACCENT)
    ax.set_title("Implementation Shortfall by Order Size", color=NAVY, fontweight="bold")
    ax.set_xlabel("Order size (shares)")
    ax.set_ylabel("Avg implementation shortfall (bps)")
    for i, val in enumerate(b["avg_is_bps"]):
        ax.text(i, val, f"{val:.2f}", ha="center", va="bottom", fontsize=9)
    _save(fig, "is_by_size_bucket.png")


def chart_daily_notional() -> None:
    d = pd.read_csv(os.path.join(DATA_DIR, "agg_daily.csv"))
    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(pd.to_datetime(d["trade_date"]), d["notional"] / 1e6, color=NAVY, marker="o", markersize=3)
    ax.set_title("Daily Notional Traded", color=NAVY, fontweight="bold")
    ax.set_xlabel("Date")
    ax.set_ylabel("Notional (CAD millions)")
    fig.autofmt_xdate()
    _save(fig, "daily_notional.png")


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    order_tca = pd.read_csv(os.path.join(DATA_DIR, "order_tca.csv"))
    chart_is_distribution(order_tca)
    chart_eff_spread_by_venue()
    chart_is_by_size()
    chart_daily_notional()
    print(f"Wrote charts to outputs/: is_distribution, eff_spread_by_venue, is_by_size_bucket, daily_notional")


if __name__ == "__main__":
    main()
