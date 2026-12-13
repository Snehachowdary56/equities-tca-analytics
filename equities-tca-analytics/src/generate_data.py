"""
Generate a realistic (simulated) equities execution dataset for TCA analysis.

Produces two CSVs under data/:
  - orders.csv       : parent orders (arrival price, VWAP benchmark, side, qty, strategy)
  - executions.csv   : child fills (timestamp, venue, price, qty, bid, ask)

All data is synthetic. Run: python src/generate_data.py
"""
from __future__ import annotations

import os
import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

# Canadian large-cap tickers with rough base prices (CAD)
SYMBOLS = {
    "RY": 170.0, "TD": 85.0, "SHOP": 95.0, "ENB": 50.0, "CNR": 165.0,
    "BNS": 68.0, "CP": 110.0, "SU": 55.0, "BMO": 130.0, "TRP": 60.0,
}
# Venues (Cboe Canada operates NEO lit/dark books; others included for realism)
VENUES = ["NEO-L", "NEO-N", "MATCHNow", "TSX", "Alpha"]
VENUE_WEIGHTS = [0.26, 0.14, 0.18, 0.30, 0.12]
STRATEGIES = ["VWAP", "TWAP", "IS", "Dark"]
SIDES = ["BUY", "SELL"]

N_ORDERS = 5000
TRADING_DAYS = 21  # ~ one month


def _business_days(n: int) -> pd.DatetimeIndex:
    return pd.bdate_range("2026-02-02", periods=n)


def generate() -> tuple[pd.DataFrame, pd.DataFrame]:
    days = _business_days(TRADING_DAYS)

    # ---- Parent orders ----
    symbols = RNG.choice(list(SYMBOLS.keys()), size=N_ORDERS)
    base = np.array([SYMBOLS[s] for s in symbols])
    # arrival mid price: base drifted a little per order
    arrival_mid = np.round(base * (1 + RNG.normal(0, 0.01, N_ORDERS)), 2)
    side = RNG.choice(SIDES, size=N_ORDERS)
    order_qty = (RNG.integers(1, 40, N_ORDERS) * 500).astype(int)  # 500..19,500 shares
    strategy = RNG.choice(STRATEGIES, size=N_ORDERS, p=[0.4, 0.2, 0.25, 0.15])
    day = RNG.choice(days, size=N_ORDERS)
    # arrival time during the trading day (09:30-16:00)
    secs = RNG.integers(0, int(6.5 * 3600), N_ORDERS)
    arrival_time = pd.to_datetime(day) + pd.to_timedelta(34200 + secs, unit="s")

    orders = pd.DataFrame({
        "order_id": np.arange(1, N_ORDERS + 1),
        "symbol": symbols,
        "side": side,
        "order_qty": order_qty,
        "strategy": strategy,
        "arrival_time": arrival_time,
        "arrival_price": arrival_mid,
    })

    # ---- Child fills ----
    # number of fills per order (more for larger orders)
    n_fills = np.clip((order_qty / 500 * RNG.uniform(0.6, 1.4, N_ORDERS)).astype(int), 1, 45)
    total_fills = int(n_fills.sum())

    oidx = np.repeat(np.arange(N_ORDERS), n_fills)           # row index into orders per fill
    o = orders.iloc[oidx].reset_index(drop=True)
    sign = np.where(o["side"].to_numpy() == "BUY", 1.0, -1.0)

    # intraday price path: small adverse drift + noise (execution a bit worse than arrival)
    progress = RNG.uniform(0, 1, total_fills)
    adverse = sign * o["arrival_price"].to_numpy() * (0.0004 * progress)  # drift against us
    noise = o["arrival_price"].to_numpy() * RNG.normal(0, 0.0012, total_fills)
    mid = o["arrival_price"].to_numpy() + adverse + noise

    # quoted spread (bps) varies by venue; dark venues trade at/inside mid
    venue = RNG.choice(VENUES, size=total_fills, p=VENUE_WEIGHTS)
    half_spread_bps = np.select(
        [venue == "MATCHNow", venue == "NEO-N", venue == "NEO-L", venue == "TSX", venue == "Alpha"],
        [0.2, 1.1, 1.3, 1.5, 1.8], default=1.4,
    )
    half_spread = mid * half_spread_bps / 1e4
    bid = np.round(mid - half_spread, 4)
    ask = np.round(mid + half_spread, 4)
    # execution price: pay (half) the spread in the direction of the trade
    exec_price = np.round(mid + sign * half_spread * RNG.uniform(0.3, 1.0, total_fills), 4)

    # fill quantity: split order roughly across its fills
    raw = RNG.uniform(0.5, 1.5, total_fills)
    per_order_sum = pd.Series(raw).groupby(oidx).transform("sum").to_numpy()
    fill_qty = np.maximum(
        (o["order_qty"].to_numpy() * raw / per_order_sum).round(-2), 100
    ).astype(int)

    # fill timestamps spread through the day after arrival
    offset = (progress * RNG.integers(60, 7200, total_fills)).astype(int)
    fill_time = o["arrival_time"].to_numpy() + pd.to_timedelta(offset, unit="s")

    executions = pd.DataFrame({
        "fill_id": np.arange(1, total_fills + 1),
        "order_id": o["order_id"].to_numpy(),
        "symbol": o["symbol"].to_numpy(),
        "side": o["side"].to_numpy(),
        "timestamp": fill_time,
        "venue": venue,
        "price": exec_price,
        "qty": fill_qty,
        "bid": bid,
        "ask": ask,
    })

    # ---- VWAP benchmark per order (qty-weighted avg fill price + small mkt noise) ----
    vwap = (executions.assign(pv=executions["price"] * executions["qty"])
            .groupby("order_id")
            .apply(lambda g: g["pv"].sum() / g["qty"].sum(), include_groups=False))
    vwap = vwap * (1 + RNG.normal(0, 0.0003, len(vwap)))
    orders = orders.merge(vwap.rename("benchmark_vwap").round(4), on="order_id", how="left")

    return orders, executions


def main() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    orders, executions = generate()
    orders.to_csv(os.path.join(DATA_DIR, "orders.csv"), index=False)
    executions.to_csv(os.path.join(DATA_DIR, "executions.csv"), index=False)
    print(f"Wrote {len(orders):,} orders and {len(executions):,} executions to data/")


if __name__ == "__main__":
    main()
