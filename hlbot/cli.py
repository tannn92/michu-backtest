"""michu CLI — backtest a single strategy or a multi-model portfolio.

Commands: ``backtest``, ``portfolio``, ``version``. Configs live in ``configs/``.
"""
from __future__ import annotations

import dataclasses
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import typer
import yaml
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    add_completion=False,
    help="michu — event-driven backtester for crypto perps and stocks.",
    no_args_is_help=True,
)
console = Console()
err_console = Console(stderr=True)

DEFAULT_CONFIG = Path("configs/default.yaml")

# Hard-coded fallback so the CLI is honest even with no config file present.
# Owner directive 2026-07-02: the $200 budget is gone. The Guardian now caps
# drawdown at ``max_drawdown_pct`` (default 100%) of starting equity; this key is
# only for the operator-facing summary line (the Guardian owns the real value).
_MAXDD_KEY = ("guardian", "max_drawdown_pct")


class CliError(Exception):
    """Operator-facing error; mapped to a non-zero exit with a clean message."""


def load_config(path: Path = DEFAULT_CONFIG) -> dict[str, Any]:
    """Load a YAML config into a dict. Raises :class:`CliError` if missing/invalid."""
    if not path.exists():
        raise CliError(f"config not found: {path}")
    try:
        data = yaml.safe_load(path.read_text()) or {}
    except yaml.YAMLError as exc:  # pragma: no cover - defensive
        raise CliError(f"invalid YAML in {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise CliError(f"config root must be a mapping: {path}")
    return data


def _dig(cfg: dict[str, Any], *keys: str, default: Any = None) -> Any:
    cur: Any = cfg
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def _budget_line(cfg: dict[str, Any]) -> str:
    pct = _dig(cfg, *_MAXDD_KEY, default=1.0)
    try:
        pct_str = f"{float(pct) * 100:.0f}%"
    except (TypeError, ValueError):
        pct_str = str(pct)
    return f"Guardian: max drawdown {pct_str} of starting equity (no-blow-up cap)"


def _not_wired(component: str, owner: str, task: str) -> "NotImplementedError":
    return NotImplementedError(
        f"{component} not wired yet — pending {owner} ({task}). "
        "CLI parsing + safety gate are live; run path lands with the engine."
    )


@app.command()
def version() -> None:
    """Print the hlbot version."""
    console.print(f"hlbot {_pkg_version()}")


@app.command()
def backtest(
    strategy: str = typer.Option("ema_rsi", "--strategy", "-s", help="Strategy name."),
    symbol: list[str] = typer.Option(None, "--symbol", help="Symbol(s); default = config universe."),
    start: str = typer.Option(None, "--start", help="ISO start date (inclusive)."),
    end: str = typer.Option(None, "--end", help="ISO end date (inclusive)."),
    config: Path = typer.Option(DEFAULT_CONFIG, "--config", "-c", help="Config YAML path."),
    out: Path = typer.Option(Path("reports"), "--out", "-o", help="Report output dir."),
    session_id: str = typer.Option("backtest", "--session-id", help="Run/session id tag."),
    source: str = typer.Option("binance", "--source", help="Data source: binance | hyperliquid."),
    ingest: bool = typer.Option(False, "--ingest", help="Fetch+store missing candles first."),
) -> None:
    """Run a backtest over historical data, write a report, and print metrics."""
    cfg = _load_or_exit(config)
    # The config file is the SSOT; CLI flags only *select* within it.
    cfg.setdefault("strategy", {})["name"] = strategy
    if symbol:
        cfg["universe"] = list(symbol)
    try:
        start_ms, end_ms = _iso_to_ms(start), _iso_to_ms(end)
    except ValueError as exc:
        err_console.print(f"[red]error:[/] bad date: {exc}")
        raise typer.Exit(code=2) from exc

    symbols = cfg.get("universe", ["BTC", "ETH"])
    console.print(f"[bold]backtest[/] strategy={strategy} symbols={symbols} {start}..{end}")

    from hlbot.backtest.runner import run_from_config

    try:
        run = run_from_config(
            cfg, out_dir=out, session_id=session_id,
            start=start_ms, end=end_ms, source=source, ingest=ingest,
        )
    except Exception as exc:  # surface any wiring/data error cleanly, non-zero exit
        err_console.print(f"[red]backtest failed:[/] {type(exc).__name__}: {exc}")
        raise typer.Exit(code=1) from exc

    _print_metrics(run.metrics, getattr(run, "report_paths", {}))


@app.command()
def portfolio(
    config: Path = typer.Option(Path("configs/portfolio.yaml"), "--config", "-c",
                                help="Portfolio YAML (models[] + portfolio.guardian_budget_usd)."),
    start: str = typer.Option(None, "--start", help="ISO start date (inclusive)."),
    end: str = typer.Option(None, "--end", help="ISO end date (inclusive)."),
    out: Path = typer.Option(Path("reports/portfolio"), "--out", "-o", help="Report output dir."),
    source: str = typer.Option("binance", "--source", help="Data source: binance | hyperliquid."),
) -> None:
    """Backtest a MULTI-MODEL portfolio: each model runs independently (own equity +
    Guardian) under one $200 portfolio Guardian that caps total net loss across all."""
    cfg = _load_or_exit(config)
    try:
        start_ms, end_ms = _iso_to_ms(start), _iso_to_ms(end)
    except ValueError as exc:
        err_console.print(f"[red]error:[/] bad date: {exc}")
        raise typer.Exit(code=2) from exc

    from hlbot.backtest.multi_model import run_portfolio, write_portfolio_report

    console.print(f"[bold]portfolio[/] config={config} {start}..{end}")
    try:
        result = run_portfolio(cfg, out_dir=out, source=source, start=start_ms, end=end_ms)
    except Exception as exc:  # surface wiring/data/validation error cleanly
        err_console.print(f"[red]portfolio backtest failed:[/] {type(exc).__name__}: {exc}")
        raise typer.Exit(code=1) from exc

    from rich.table import Table

    table = Table(title="per-model")
    for col in ("model", "strategy", "tf", "ret%", "PF", "trades", "halted"):
        table.add_column(col)
    for r in result.comparison():
        table.add_row(
            str(r["id"]), str(r["strategy"]), str(r["timeframe"]),
            f"{r['total_return'] * 100:+.1f}", f"{r['profit_factor']:.2f}",
            str(r["num_trades"]), str(r["halted"]),
        )
    console.print(table)

    pe = result.portfolio_equity
    if pe:
        eq0, eqn = pe[0][1], pe[-1][1]
        peak, mdd = eq0, 0.0
        for _, e in pe:
            peak = max(peak, e)
            mdd = max(mdd, (peak - e) / peak if peak else 0.0)
        ret = ((eqn / eq0) - 1) * 100 if eq0 else 0.0
        color = "green" if ret >= 0 else "red"
        console.print(
            f"[bold]PORTFOLIO[/] ${eq0:,.0f} → ${eqn:,.0f}  "
            f"ret=[{color}]{ret:+.1f}%[/]  maxDD={mdd * 100:.1f}%"
        )
    paths = write_portfolio_report(result, out)
    console.print(f"[dim]report → {paths}[/]")


def _iso_to_ms(s: str | None) -> int | None:
    """Parse an ISO date/datetime to epoch ms UTC. Naive inputs assumed UTC."""
    if s is None or s == "":
        return None
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def _print_metrics(metrics: Any, report_paths: dict | None = None) -> None:
    """Render run metrics as a table + the written report paths."""
    rows = dataclasses.asdict(metrics) if dataclasses.is_dataclass(metrics) else dict(metrics)
    table = Table(title="backtest metrics")
    table.add_column("metric")
    table.add_column("value", justify="right")
    for k, v in rows.items():
        table.add_row(str(k), f"{v:.4f}" if isinstance(v, float) else str(v))
    console.print(table)
    for label, path in (report_paths or {}).items():
        console.print(f"[green]report[/] {label}: {path}")


def _pkg_version() -> str:
    try:
        import hlbot

        return getattr(hlbot, "__version__", "0.0.1")
    except Exception:  # pragma: no cover - defensive
        return "0.0.1"


def _load_or_exit(config: Path) -> dict[str, Any]:
    try:
        return load_config(config)
    except CliError as exc:
        err_console.print(f"[red]error:[/] {exc}")
        raise typer.Exit(code=2) from exc


def _exit_not_wired(exc: NotImplementedError) -> typer.Exit:
    err_console.print(f"[yellow]not implemented:[/] {exc}")
    return typer.Exit(code=3)


if __name__ == "__main__":  # pragma: no cover
    app()
