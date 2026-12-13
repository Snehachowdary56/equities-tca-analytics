"""
Export a formatted Excel TCA report into outputs/TCA_Report.xlsx.

Sheets: Summary, By Venue, By Strategy, By Symbol, By Size, Order Sample.
Run: python src/export_excel.py   (run analysis.py first)
"""
from __future__ import annotations

import os
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows

import analysis

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "outputs")

NAVY = "1F3864"
HEADER_FILL = PatternFill("solid", fgColor=NAVY)
HEADER_FONT = Font(color="FFFFFF", bold=True, name="Calibri")
TITLE_FONT = Font(color=NAVY, bold=True, size=14, name="Calibri")
THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def _write_table(ws, df: pd.DataFrame, start_row: int = 1, title: str | None = None) -> int:
    row = start_row
    if title:
        ws.cell(row=row, column=1, value=title).font = TITLE_FONT
        row += 2
    header_row = row
    for r in dataframe_to_rows(df, index=False, header=True):
        for c_idx, value in enumerate(r, start=1):
            cell = ws.cell(row=row, column=c_idx, value=value)
            cell.border = BORDER
            if row == header_row:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
                cell.alignment = Alignment(horizontal="center")
        row += 1
    # column widths
    for c_idx, col in enumerate(df.columns, start=1):
        width = max(len(str(col)), *(len(str(v)) for v in df[col].astype(str))) + 2
        ws.column_dimensions[get_column_letter(c_idx)].width = min(width, 40)
    return row


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    orders = pd.read_csv(os.path.join(DATA_DIR, "orders.csv"), parse_dates=["arrival_time"])
    execs = pd.read_csv(os.path.join(DATA_DIR, "executions.csv"), parse_dates=["timestamp"])
    order_tca = analysis.build_order_tca(orders, execs)
    aggs = analysis.sql_aggregations(order_tca, execs)
    s = analysis.summarise(order_tca)

    wb = Workbook()

    # Summary sheet
    ws = wb.active
    ws.title = "Summary"
    ws.cell(row=1, column=1, value="Equities Execution — TCA Report").font = TITLE_FONT
    summary_df = pd.DataFrame({
        "Metric": [
            "Orders analysed", "Total notional (CAD)", "Avg implementation shortfall (bps)",
            "Median implementation shortfall (bps)", "Avg slippage vs VWAP (bps)",
            "Avg effective spread (bps)", "Avg fill rate (%)", "Orders beating VWAP (%)",
        ],
        "Value": [
            f"{s['orders']:,}", f"${s['total_notional']:,.0f}", f"{s['avg_is_bps']:.2f}",
            f"{s['median_is_bps']:.2f}", f"{s['avg_vwap_slippage_bps']:.2f}",
            f"{s['avg_eff_spread_bps']:.2f}", f"{s['avg_fill_rate_pct']:.1f}",
            f"{s['pct_orders_beating_vwap']:.1f}",
        ],
    })
    _write_table(ws, summary_df, start_row=3)

    # Aggregate sheets
    _write_table(wb.create_sheet("By Venue"), aggs["by_venue"], title="Execution quality by venue")
    _write_table(wb.create_sheet("By Strategy"), aggs["by_strategy"], title="TCA by execution strategy")
    _write_table(wb.create_sheet("By Symbol"), aggs["by_symbol"], title="TCA by symbol")
    _write_table(wb.create_sheet("By Size"), aggs["by_size_bucket"], title="TCA by order-size bucket")

    # Order sample
    sample_cols = ["order_id", "symbol", "side", "strategy", "order_qty", "arrival_price",
                   "avg_exec_price", "is_bps", "vwap_slippage_bps", "fill_rate"]
    sample = order_tca[sample_cols].head(100).round(4)
    _write_table(wb.create_sheet("Order Sample"), sample, title="Order-level TCA (first 100 orders)")

    out = os.path.join(OUT_DIR, "TCA_Report.xlsx")
    wb.save(out)
    print(f"Wrote {out} with sheets: {wb.sheetnames}")


if __name__ == "__main__":
    main()
