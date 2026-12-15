"""Backtest report rendering — CSV + self-contained HTML.

Pure formatting over a :class:`~hlbot.backtest.metrics.Metrics` summary plus an
equity curve (``list[(ts, equity)]``) and trade rows (generic ``list[dict]``, so
this stays decoupled from the final shared Trade/Order types). No external
plotting deps — the equity sparkline is inline SVG.
"""
from __future__ import annotations

import csv
import math
from pathlib import Path

from .metrics import Metrics

_SUMMARY_FIELDS = [
    ("Start Equity", "start_equity", "{:.2f}"),
    ("Final Equity", "final_equity", "{:.2f}"),
    ("Total Return", "total_return", "{:.2%}"),
    ("Num Trades", "num_trades", "{}"),
    ("Win Rate", "win_rate", "{:.2%}"),
    ("Profit Factor", "profit_factor", "{:.2f}"),
    ("Expectancy", "expectancy", "{:.2f}"),
    ("Max Drawdown", "max_drawdown", "{:.2%}"),
    ("Sharpe", "sharpe", "{:.2f}"),
]


def format_summary(metrics: Metrics) -> str:
    """Human-readable multi-line metrics table."""
    lines = []
    for label, attr, fmt in _SUMMARY_FIELDS:
        val = getattr(metrics, attr)
        try:
            rendered = fmt.format(val)
        except (ValueError, TypeError):
            rendered = str(val)
        lines.append(f"{label:<16} {rendered}")
    return "\n".join(lines)


def write_equity_csv(path, equity_curve: list[tuple[int, float]]) -> Path:
    path = Path(path)
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ts", "equity"])
        for ts, eq in equity_curve:
            w.writerow([ts, eq])
    return path


def write_trades_csv(path, trades: list[dict]) -> Path:
    path = Path(path)
    # union of keys, preserving first-seen order
    fields: list[str] = []
    for t in trades:
        for k in t:
            if k not in fields:
                fields.append(k)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for t in trades:
            w.writerow(t)
    return path


def _sparkline_svg(values: list[float], width: int = 600, height: int = 120) -> str:
    """Inline SVG polyline of `values` scaled into a width x height box.

    Min value maps to the bottom (y=height), max to the top (y=0). A flat series
    is drawn as a centred horizontal line (no div-by-zero).
    """
    if not values:
        return f'<svg width="{width}" height="{height}"></svg>'
    lo, hi = min(values), max(values)
    span = hi - lo
    n = len(values)
    pts = []
    for i, v in enumerate(values):
        x = (i / (n - 1) * width) if n > 1 else 0.0
        y = (height / 2) if span == 0 else (height - (v - lo) / span * height)
        pts.append(f"{x:.2f},{y:.2f}")
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'xmlns="http://www.w3.org/2000/svg">'
        f'<polyline fill="none" stroke="#1a7f37" stroke-width="2" '
        f'points="{" ".join(pts)}"/></svg>'
    )


_MAX_TRADE_ROWS = 500  # cap the rendered trade table; CSV always has the full set


def _extras_section(extras: dict | None) -> str:
    """Optional 'Costs & breakdown' table (fees, funding, per-symbol PnL, ...)."""
    if not extras:
        return ""
    rows = "".join(
        f"<tr><td>{label}</td><td>{value}</td></tr>" for label, value in extras.items()
    )
    return f"<h2>Costs &amp; breakdown</h2>\n<table>{rows}</table>"


def _trades_table(trades: list[dict]) -> str:
    """Render trade rows as an HTML table (capped), union-of-keys for columns."""
    if not trades:
        return "<p>0 trade(s).</p>"
    fields: list[str] = []
    for t in trades:
        for k in t:
            if k not in fields:
                fields.append(k)
    shown = trades[:_MAX_TRADE_ROWS]
    head = "".join(f"<th>{f}</th>" for f in fields)
    body = "".join(
        "<tr>" + "".join(f"<td>{t.get(f, '')}</td>" for f in fields) + "</tr>"
        for t in shown
    )
    note = "" if len(trades) <= _MAX_TRADE_ROWS else (
        f"<p>showing first {_MAX_TRADE_ROWS} of {len(trades)} (full set in CSV).</p>"
    )
    return f"<p>{len(trades)} trade(s).</p>\n<table><tr>{head}</tr>{body}</table>{note}"


def research_stats(
    trade_pnls: list[float], *, trial_sharpes: list[float] | None = None,
    n_trials: int | None = None,
) -> dict:
    """López de Prado research stats for the report extras (additive, default PSR-only).

    PSR — P(true Sharpe > 0) — is computed for EVERY run from the per-trade return
    series (a sample-quality check; scale-invariant skew/kurtosis so raw PnL is fine).
    The **Deflated Sharpe** (P[SR > SR0], the multiple-testing-corrected gate) is added
    ONLY when ``trial_sharpes`` is supplied; ``n_trials`` overrides the trial count
    (QA sets the per-strategy multiple-testing budget — never hardcoded here). Returns
    ``{}`` for fewer than 2 trades. Delegates to the canonical ``deflated_sharpe``."""
    from . import deflated_sharpe as ds

    n = len(trade_pnls)
    if n < 2:
        return {}
    sr = ds.observed_sharpe(trade_pnls)
    psr0 = ds.probabilistic_sharpe_ratio(
        sr, n, ds.skewness(trade_pnls), ds.kurtosis(trade_pnls), 0.0
    )
    stats = {
        "Sharpe (per-trade, non-annual)": f"{sr:.3f}",
        "PSR (P[true SR>0])": f"{psr0:.3f}",
    }
    if trial_sharpes:
        res = ds.deflated_sharpe_ratio(trade_pnls, list(trial_sharpes), n_trials=n_trials)
        stats["DSR (P[SR>SR0], multiple-testing)"] = f"{res.dsr:.3f}"
        stats["SR0 (expected max of trials)"] = f"{res.sr0:.3f}"
        stats["n_trials"] = str(res.n_trials)
        stats["research-clear (DSR>0.95)"] = "YES" if res.passes else "NO"
    return stats


def write_html_report(
    path,
    metrics: Metrics,
    equity_curve: list[tuple[int, float]],
    trades: list[dict],
    extras: dict | None = None,
) -> str:
    """Write a self-contained HTML report; return the HTML string.

    ``extras`` (optional) renders a 'Costs & breakdown' table — used to surface
    fees, funding, and per-symbol realized PnL alongside the headline metrics.
    """
    path = Path(path)
    rows = "".join(
        f"<tr><td>{label}</td><td>{_fmt(getattr(metrics, attr), fmt)}</td></tr>"
        for label, attr, fmt in _SUMMARY_FIELDS
    )
    spark = _sparkline_svg([eq for _, eq in equity_curve])
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>michu backtest report</title>
<style>
body{{font-family:system-ui,Arial,sans-serif;margin:2rem;color:#1f2328}}
table{{border-collapse:collapse;margin-bottom:1rem}}
td,th{{padding:.3rem .8rem;border-bottom:1px solid #eee;text-align:left}}
td:first-child{{color:#57606a}} h1{{font-size:1.2rem}} th{{color:#57606a;font-weight:600}}
</style></head><body>
<h1>michu — backtest report</h1>
<h2>Equity curve</h2>
{spark}
<h2>Metrics</h2>
<table>{rows}</table>
{_extras_section(extras)}
<h2>Trades</h2>
{_trades_table(trades)}
</body></html>
"""
    path.write_text(html)
    return html


def write_report(
    out_dir,
    metrics: Metrics,
    equity_curve: list[tuple[int, float]],
    trades: list[dict],
    name: str = "backtest",
    extras: dict | None = None,
) -> dict[str, Path]:
    """Write html + equity.csv + trades.csv for a run into `out_dir`."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "html": out_dir / f"{name}.html",
        "equity_csv": out_dir / f"{name}_equity.csv",
        "trades_csv": out_dir / f"{name}_trades.csv",
    }
    write_html_report(paths["html"], metrics, equity_curve, trades, extras=extras)
    write_equity_csv(paths["equity_csv"], equity_curve)
    write_trades_csv(paths["trades_csv"], trades)
    return paths


def _fmt(val, fmt: str) -> str:
    try:
        if isinstance(val, float) and (math.isinf(val) or math.isnan(val)):
            return str(val)
        return fmt.format(val)
    except (ValueError, TypeError):
        return str(val)
