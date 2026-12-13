"""Unit tests for the TCA metric functions."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import tca  # noqa: E402


def test_side_sign():
    assert tca.side_sign("BUY") == 1.0
    assert tca.side_sign("SELL") == -1.0
    np.testing.assert_array_equal(tca.side_sign(["BUY", "SELL"]), np.array([1.0, -1.0]))


def test_implementation_shortfall_buy_above_arrival_is_positive_cost():
    # Buy at 101 vs arrival 100 -> paid 100 bps more
    assert tca.implementation_shortfall_bps(101.0, 100.0, "BUY") == pytest.approx(100.0)


def test_implementation_shortfall_sell_below_arrival_is_positive_cost():
    # Sell at 99 vs arrival 100 -> received 100 bps less (a cost)
    assert tca.implementation_shortfall_bps(99.0, 100.0, "SELL") == pytest.approx(100.0)


def test_implementation_shortfall_favourable_is_negative():
    # Buy below arrival -> negative cost (saving)
    assert tca.implementation_shortfall_bps(99.0, 100.0, "BUY") == pytest.approx(-100.0)


def test_slippage_vs_vwap():
    assert tca.slippage_vs_vwap_bps(100.5, 100.0, "BUY") == pytest.approx(50.0)
    assert tca.slippage_vs_vwap_bps(99.5, 100.0, "SELL") == pytest.approx(50.0)


def test_effective_spread():
    # price 100.05, bid 99.95, ask 100.05 -> mid 100.00 -> 2*0.05/100*1e4 = 10 bps
    assert tca.effective_spread_bps(100.05, 99.95, 100.05) == pytest.approx(10.0)


def test_notional():
    assert tca.notional(10.0, 500) == pytest.approx(5000.0)
