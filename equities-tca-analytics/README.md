# Equities Execution & Transaction-Cost Analytics (TCA)

A data-analytics project on **equities execution quality**: it simulates a month of
equity order/fill data, measures **transaction costs** with standard methods, and
turns the results into clear takeaways — using **SQL, Python, Excel, and data
visualization** end to end.

> Portfolio project built to practise the analytical reporting an execution-consulting / markets data team does. **All data is simulated.** AI-assisted during development, then built, verified, and interpreted by me.

---

## Why this project

It mirrors the work of an equities **Execution Consulting / TCA** desk: take large
volumes of trade data, quantify how well orders were executed versus benchmarks,
compare venues and strategies, and communicate the findings to a non-technical
audience.

## Skills demonstrated

| Area | In this project |
|------|-----------------|
| **SQL** | Aggregations over orders & executions via SQLite (`by venue / strategy / symbol / size / day`) |
| **Python** | pandas + numpy pipeline; vectorized metrics |
| **Large datasets** | ~5,000 parent orders and ~98,000 child fills |
| **Quantitative methods / TCA** | Implementation shortfall, slippage vs VWAP, effective spread |
| **Market microstructure** | Venue-level effective spread, fill rates, order-size effects |
| **Data visualization** | matplotlib charts (distribution, venue, size, daily) |
| **Excel** | Formatted multi-sheet `TCA_Report.xlsx` (openpyxl) |
| **Testing / CI** | pytest unit tests + GitHub Actions running the full pipeline |

## TCA methodology

- **Implementation shortfall (bps)** — execution price vs the arrival (decision) price, signed so positive = cost.
- **Slippage vs VWAP (bps)** — execution price vs the interval VWAP benchmark.
- **Effective spread (bps)** — `2 × |price − mid| / mid`, a standard realised-cost measure.

## Key findings (from one simulated run)

- **5,000 orders**, ~**98,000 fills**, ~**$4.9B** notional over ~1 month.
- Average **implementation shortfall ≈ 2.85 bps**; average **slippage vs VWAP ≈ 0.06 bps**; average **fill rate 99.5%**.
- **Dark venue execution was cheapest**: MATCHNow averaged **0.26 bps** effective spread vs **1.7–2.4 bps** on lit venues — a clear, actionable venue-routing insight.
- Effective spread by venue: MATCHNow 0.26 · NEO-N 1.43 · NEO-L 1.69 · TSX 1.95 · Alpha 2.35 bps.

![Effective spread by venue](outputs/eff_spread_by_venue.png)
![Implementation shortfall distribution](outputs/is_distribution.png)

## Run it

```bash
pip install -r requirements.txt
python src/generate_data.py   # creates data/orders.csv + data/executions.csv
python src/analysis.py        # SQL + pandas TCA; prints summary, writes data/agg_*.csv
python src/visualize.py       # charts -> outputs/*.png
python src/export_excel.py    # outputs/TCA_Report.xlsx
python -m pytest -q           # unit tests
```

## Project layout

```
src/generate_data.py   simulate orders & executions
src/tca.py             TCA metric functions (unit-tested)
src/analysis.py        SQL + pandas pipeline and aggregations
src/visualize.py       matplotlib charts
src/export_excel.py    formatted Excel report
tests/test_tca.py      pytest unit tests
outputs/               charts + TCA_Report.xlsx
```

CI runs the tests and the full pipeline on every push (`.github/workflows/ci.yml`).
