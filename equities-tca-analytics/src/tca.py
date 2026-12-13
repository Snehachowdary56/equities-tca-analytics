"""
Transaction Cost Analysis (TCA) metric functions.

Pure, vectorized functions (work on floats or pandas/numpy Series) so they are
easy to unit-test. Costs are expressed in basis points (bps); positive = worse
execution (paid more when buying / received less when selling).
"""
from __future__ import annotations

import numpy as np


def side_sign(side):
    """BUY -> +1, SELL -> -1 (accepts a scalar or an array-like of strings)."""
    arr = np.asarray(side)
    return np.where(arr == "BUY", 1.0, -1.0)


def implementation_shortfall_bps(exec_price, arrival_price, side):
    """
    Implementation shortfall vs the arrival (decision) price, in bps.
    For a BUY, paying above arrival is a positive cost; for a SELL, selling
    below arrival is a positive cost.
    """
    sign = side_sign(side)
    return (np.asarray(exec_price) - np.asarray(arrival_price)) / np.asarray(arrival_price) * 1e4 * sign


def slippage_vs_vwap_bps(exec_price, vwap, side):
    """Execution cost vs the interval VWAP benchmark, in bps."""
    sign = side_sign(side)
    return (np.asarray(exec_price) - np.asarray(vwap)) / np.asarray(vwap) * 1e4 * sign


def effective_spread_bps(price, bid, ask):
    """
    Effective spread in bps: 2 * |price - mid| / mid, where mid = (bid+ask)/2.
    A standard microstructure measure of realised trading cost.
    """
    mid = (np.asarray(bid) + np.asarray(ask)) / 2.0
    return 2.0 * np.abs(np.asarray(price) - mid) / mid * 1e4


def notional(price, qty):
    """Traded notional value."""
    return np.asarray(price) * np.asarray(qty)
