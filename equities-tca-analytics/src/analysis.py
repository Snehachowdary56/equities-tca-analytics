"""
TCA analysis pipeline: SQL (SQLite) + pandas.

Loads the generated data, computes execution-quality metrics per order, and
produces aggregated views (by venue, strategy, symbol, order-size bucket, day).
Writes results to data/ and prints a headline summary.

Run: python src/analysis.py   (run generate_data.py first)
"""
from __future__ import annotations

import os
import sqlite3
import numpy as np
import pandas as pd

import tca

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def _load() -> tuple[pd.DataFrame, pd.DataFrame]:
    orders = pd.read_csv(os.path.join(DATA_DIR, "orders.csv"), parse_dates=["arrival_time"])
    execs = pd.read_csv(os.path.join(DATA_DIR, "executions.csv"), parse_dates=["timestamp"])
    return orders, execs


def build_order_tca(orders: pd.DataFrame, execs: pd.DataFrame) -> pd.DataFrame:
    """Aggregate fills to one row per order with TCA metrics."""
    execs = execs.copy()
    execs["eff_spread_bps"] = tca.effective_spread_bps(execs["price"], execs["bid"], execs["ask"])
    execs["pv"] = execs["price"] * execs["qty"]

    agg = execs.groupby("order_id").agg(
        filled_qty=("qty", "sum"),
        pv=("pv", "sum"),
        avg_eff_spread_bps=("eff_spread_bps", "mean"),
        n_fills=("fill_id", "count"),
    ).reset_index()
    agg["avg_exec_price"] = agg["pv"] / agg["filled_qty"]

    df = orders.merge(agg, on="order_id", how="inner")
    df["fill_rate"] = (df["filled_qty"] / df["order_qty"]).clip(upper=1.0)
    df["notional"] = df["avg_exec_price"] * df["filled_qty"]
    df["is_bps"] = tca.implementation_shortfall_bps(df["avg_exec_price"], df["arrival_price"], df["side"])
    df["vwap_slippage_bps"] = tca.slippage_vs_vwap_bps(df["avg_exec_price"], df["benchmark_vwap"], df["side"])
    df["trade_date"] = df["arrival_time"].dt.date

    # order-size buckets (shares)
    df["size_bucket"] = pd.cut(
        df["order_qty"],
        bins=[0, 2000, 5000, 10000, np.inf],
        labels=["<2k", "2k-5k", "5k-10k", "10k+"],
    )
    return df


def sql_aggregations(order_tca: pd.DataFrame, execs: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Demonstrate SQL: run aggregate queries against the data via SQLite."""
    con = sqlite3.connect(":memory:")
    order_tca.to_sql("order_tca", con, index=False, if_exists="replace")

    execs = execs.copy()
    execs["eff_spread_bps"] = tca.effective_spread_bps(execs["price"], execs["bid"], execs["ask"])
    execs["notional"] = execs["price"] * execs["qty"]
    execs.to_sql("executions", con, index=False, if_exists="replace")

    out = {}

    out["by_venue"] = pd.read_sql(
        """
        SELECT venue,
               COUNT(*)                         AS fills,
               ROUND(SUM(notional), 0)          AS notional,
               ROUND(AVG(eff_spread_bps), 2)    AS avg_eff_spread_bps
        FROM executions
        GROUP BY venue
        ORDER BY notional DESC
        """, con)

    out["by_strategy"] = pd.read_sql(
        """
        SELECT strategy,
               COUNT(*)                     AS orders,
               ROUND(AVG(is_bps), 2)        AS avg_is_bps,
               ROUND(AVG(vwap_slippage_bps),2) AS avg_vwap_slippage_bps,
               ROUND(AVG(fill_rate)*100, 1) AS avg_fill_rate_pct
        FROM order_tca
        GROUP BY strategy
        ORDER BY avg_is_bps
        """, con)

    out["by_symbol"] = pd.read_sql(
        """
        SELECT symbol,
               COUNT(*)                AS orders,
               ROUND(SUM(notional), 0) AS notional,
               ROUND(AVG(is_bps), 2)   AS avg_is_bps
        FROM order_tca
        GROUP BY symbol
        ORDER BY notional DESC
        """, con)

    out["by_size_bucket"] = pd.read_sql(
        """
        SELECT size_bucket,
               COUNT(*)              AS orders,
               ROUND(AVG(is_bps), 2) AS avg_is_bps,
               ROUND(AVG(avg_eff_spread_bps), 2) AS avg_eff_spread_bps
        FROM order_tca
        GROUP BY size_bucket
        ORDER BY avg_is_bps
        """, con)

    out["daily"] = pd.read_sql(
        """
        SELECT trade_date,
               COUNT(*)                AS orders,
               ROUND(SUM(notional), 0) AS notional,
               ROUND(AVG(is_bps), 2)   AS avg_is_bps
        FROM order_tca
        GROUP BY trade_date
        ORDER BY trade_date
        """, con)

    con.close()
    return out


def summarise(order_tca: pd.DataFrame) -> dict[str, float]:
    return {
        "orders": len(order_tca),
        "total_notional": float(order_tca["notional"].sum()),
        "avg_is_bps": float(order_tca["is_bps"].mean()),
        "median_is_bps": float(order_tca["is_bps"].median()),
        "avg_vwap_slippage_bps": float(order_tca["vwap_slippage_bps"].mean()),
        "avg_eff_spread_bps": float(order_tca["avg_eff_spread_bps"].mean()),
        "avg_fill_rate_pct": float(order_tca["fill_rate"].mean() * 100),
        "pct_orders_beating_vwap": float((order_tca["vwap_slippage_bps"] < 0).mean() * 100),
    }


def main() -> dict[str, float]:
    orders, execs = _load()
    order_tca = build_order_tca(orders, execs)
    aggs = sql_aggregations(order_tca, execs)

    order_tca.to_csv(os.path.join(DATA_DIR, "order_tca.csv"), index=False)
    for name, frame in aggs.items():
        frame.to_csv(os.path.join(DATA_DIR, f"agg_{name}.csv"), index=False)

    s = summarise(order_tca)
    print("=== TCA summary ===")
    print(f"Orders analysed      : {s['orders']:,}")
    print(f"Total notional (CAD) : ${s['total_notional']:,.0f}")
    print(f"Avg implementation shortfall : {s['avg_is_bps']:.2f} bps")
    print(f"Median implementation shortfall: {s['median_is_bps']:.2f} bps")
    print(f"Avg slippage vs VWAP : {s['avg_vwap_slippage_bps']:.2f} bps")
    print(f"Avg effective spread : {s['avg_eff_spread_bps']:.2f} bps")
    print(f"Avg fill rate        : {s['avg_fill_rate_pct']:.1f}%")
    print(f"Orders beating VWAP  : {s['pct_orders_beating_vwap']:.1f}%")
    print()
    print("=== Avg effective spread by venue (SQL) ===")
    print(aggs["by_venue"].to_string(index=False))
    print()
    print("=== TCA by strategy (SQL) ===")
    print(aggs["by_strategy"].to_string(index=False))
    return s


if __name__ == "__main__":
    main()
