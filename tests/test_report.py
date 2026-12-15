"""Tests for hlbot.backtest.report — test-first (TDD).

Report rendering is pure formatting over a Metrics summary plus an equity curve
and a list of trade rows (kept as generic dicts so it does not depend on the
final shared Trade/Order types still under consensus).
"""
import csv

from hlbot.backtest import report as R
from hlbot.backtest.metrics import compute_metrics


def _sample_metrics():
    return compute_metrics(
        equity_curve=[1000, 1010, 1005, 1030],
        trade_pnls=[10, -5, 25],
        timeframe="1h",
    )


# ------------------------------------------------------------- format_summary
def test_format_summary_contains_key_numbers():
    s = R.format_summary(_sample_metrics())
    assert "Sharpe" in s
    assert "Max Drawdown" in s
    assert "1030" in s  # final equity rendered somewhere
    assert "3" in s      # num trades


# -------------------------------------------------------------- equity/trades csv
def test_write_equity_csv(tmp_path):
    p = tmp_path / "equity.csv"
    R.write_equity_csv(p, [(1000, 100.0), (1060, 101.5)])
    rows = list(csv.reader(p.open()))
    assert rows[0] == ["ts", "equity"]
    assert rows[1] == ["1000", "100.0"]
    assert len(rows) == 3  # header + 2


def test_write_trades_csv_unions_keys(tmp_path):
    p = tmp_path / "trades.csv"
    trades = [
        {"symbol": "BTC", "pnl": 10},
        {"symbol": "ETH", "pnl": -5, "reason": "sl"},
    ]
    R.write_trades_csv(p, trades)
    rows = list(csv.DictReader(p.open()))
    assert rows[0]["symbol"] == "BTC"
    assert rows[1]["reason"] == "sl"
    # missing key rendered as empty string, not crash
    assert rows[0].get("reason", "") == ""


def test_write_trades_csv_empty(tmp_path):
    p = tmp_path / "trades.csv"
    R.write_trades_csv(p, [])
    assert p.exists()


# --------------------------------------------------------------------- sparkline
def test_sparkline_scales_points_into_box():
    svg = R._sparkline_svg([0.0, 5.0, 10.0], width=100, height=20)
    assert svg.startswith("<svg")
    assert "polyline" in svg
    # min value maps to bottom (y=height), max to top (y=0)
    assert "0.00,20.00" in svg   # first point at left/bottom
    assert "100.00,0.00" in svg  # last point at right/top


def test_sparkline_flat_series_is_safe():
    svg = R._sparkline_svg([5.0, 5.0, 5.0], width=100, height=20)
    assert svg.startswith("<svg")  # no div-by-zero on flat series


# --------------------------------------------------------------- write_html_report
def test_write_html_report(tmp_path):
    p = tmp_path / "summary.html"
    html = R.write_html_report(
        p, _sample_metrics(), equity_curve=[(0, 1000), (1, 1030)], trades=[{"pnl": 10}]
    )
    assert p.exists()
    text = p.read_text()
    assert text.lstrip().startswith("<!DOCTYPE html>")
    assert "Sharpe" in text
    assert "<svg" in text  # equity sparkline embedded
    assert html == text


# --------------------------------------------------------------------- extras + trades table
def test_html_report_renders_extras_section(tmp_path):
    p = tmp_path / "x.html"
    html = R.write_html_report(
        p, _sample_metrics(), equity_curve=[(0, 1000), (1, 1030)],
        trades=[{"pnl": 10}],
        extras={"Fees paid": "1.23", "Funding paid": "-0.50"},
    )
    assert "Fees paid" in html
    assert "1.23" in html
    assert "Funding paid" in html


def test_html_report_renders_trade_rows(tmp_path):
    p = tmp_path / "t.html"
    trades = [
        {"ts": 1, "symbol": "BTC", "side": "long", "price": 100.0, "realized_pnl": 5.0},
        {"ts": 2, "symbol": "ETH", "side": "short", "price": 50.0, "realized_pnl": -2.0},
    ]
    html = R.write_html_report(
        p, _sample_metrics(), equity_curve=[(0, 1000), (1, 1030)], trades=trades
    )
    assert "BTC" in html and "ETH" in html  # rows rendered, not just a count


def test_html_report_no_extras_is_backward_compatible(tmp_path):
    p = tmp_path / "b.html"
    html = R.write_html_report(
        p, _sample_metrics(), equity_curve=[(0, 1000), (1, 1030)], trades=[]
    )
    assert "Costs" not in html  # extras section omitted when none given


# --------------------------------------------------------------------- write_report
def test_write_report_creates_all_artifacts(tmp_path):
    paths = R.write_report(
        tmp_path,
        _sample_metrics(),
        equity_curve=[(0, 1000), (1, 1010), (2, 1030)],
        trades=[{"symbol": "BTC", "pnl": 10}],
        name="ema_rsi_BTC",
    )
    assert paths["html"].exists()
    assert paths["equity_csv"].exists()
    assert paths["trades_csv"].exists()
    # named after the run
    assert "ema_rsi_BTC" in paths["html"].name
