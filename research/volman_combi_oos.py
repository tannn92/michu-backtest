"""Pre-registered OOS harness for volman_combi v1 (BTC 15m + 5m).

Runs the strategy through the PRODUCTION engine only (assemble_from_config +
run_backtest), per ADR#001 / xs_momentum lesson. Params are FROZEN a-priori from
``research/volman-combi-prereg.md`` — NO tuning on TRAIN. Reports win-rate (vs the
33.3% break-even for R:R 1:2), payoff, expectancy, profit factor, total return, MAR,
max-DD, trade-count, and buy-and-hold BTC over each identical window.

Run: PYTHONPATH=. .venv/bin/python research/volman_combi_oos.py
Output: reports/volman_combi_oos.json
"""
from __future__ import annotations

import datetime as dt
import glob
import json

import pandas as pd

from hlbot.backtest.runner import assemble_from_config, run_backtest
from hlbot.core.types import GuardianVerdict, PortfolioSnapshot  # noqa: F401

BREAKEVEN_WR = 1.0 / 3.0  # R:R 1:2 -> need win-rate > 33.3%


class ResearchGuardian:
    """No-op guardian for RESEARCH backtests ONLY (owner decision 2026-07-01: "backtest
    bỏ $200 đi"). The $200 Session Risk Budget is a LIVE per-session safety net; applied
    to a multi-YEAR backtest as one session it SAFE-HALTs after the first session's worth
    of drawdown (killed volman_combi v1 after ~2 months of a 3.5y OOS → invalid measure).
    This disables it so the OOS measures the strategy's RAW EDGE. It is defined here in the
    research harness ONLY and injected via assemble_from_config(guardian=...); the live/paper
    path is UNTOUCHED — it still builds a real Guardian clamped to the immutable $200.
    """
    budget_usd = float("inf")
    halted = False

    def allows_open(self) -> bool:
        return True

    def force_halt(self) -> None:  # never latch in research
        return None

    def evaluate(self, snapshot: PortfolioSnapshot) -> GuardianVerdict:
        net_loss = max(0.0, -snapshot.net_pnl)
        return GuardianVerdict(net_loss=net_loss, breached=False, actions=())


def ms(d: str) -> int:
    return int(dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def cfg_for(tf: str) -> dict:
    return {
        "universe": ["BTC"], "timeframe": tf,
        "data": {"binance": {"base_url": "x", "symbols": {"BTC": "BTCUSDT"}},
                 "hyperliquid": {"info_url": "x", "ws_url": "x"},
                 "store": {"backend": "parquet", "path": "data_store/"}},
        "strategy": {"name": "volman_combi", "params": {}},  # frozen defaults = pre-reg
        "risk": {"max_leverage": 5, "risk_per_trade_pct": 0.5,
                 "max_concurrent_positions": 1, "stop_loss_pct": 1.0, "take_profit_pct": 2.0},
        "execution": {"mode": "backtest", "limit_good_bars": 1,
                      "fees": {"taker_bps": 4.5, "maker_bps": 1.5},
                      "slippage_bps": 2.0, "funding": {"enabled": False}},
        "guardian": {"session_risk_budget_usd": 200}, "backtest": {"starting_equity": 10000.0},
    }


def buy_and_hold(tf: str, start: int, end: int) -> float:
    files = sorted(glob.glob(f"data_store/binance/BTC/{tf}/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df = df[(df["ts"] >= start) & (df["ts"] <= end)].sort_values("ts")
    if len(df) < 2:
        return float("nan")
    return float(df["close"].iloc[-1] / df["open"].iloc[0] - 1.0)


def run_window(tf: str, start: int, end: int) -> dict:
    # Research-only: disable the $200 session cap so a multi-year OOS measures raw edge
    # (owner decision 2026-07-01). Live/paper still enforces the immutable $200.
    a = assemble_from_config(cfg_for(tf), start=start, end=end, source="binance",
                             guardian=ResearchGuardian())
    o = run_backtest(feed=a.feed, strategy=a.strategy, risk=a.risk,
                     guardian=a.guardian, config=a.config, portfolio=a.is_portfolio)
    m = o.metrics
    pnls = list(getattr(o.result, "trade_pnls", []) or [])
    n = len(pnls)
    wins = [p for p in pnls if p > 0]
    losses = [p for p in pnls if p < 0]
    win_rate = (len(wins) / n) if n else float("nan")
    avg_win = (sum(wins) / len(wins)) if wins else 0.0
    avg_loss = (-sum(losses) / len(losses)) if losses else 0.0
    payoff = (avg_win / avg_loss) if avg_loss > 0 else float("nan")
    expectancy = (sum(pnls) / n) if n else float("nan")
    mar = (m.total_return / abs(m.max_drawdown)) if m.max_drawdown else float("nan")
    bh = buy_and_hold(tf, start, end)
    return {
        "tf": tf, "n_trades": n,
        "win_rate": round(win_rate, 4), "breakeven_wr": round(BREAKEVEN_WR, 4),
        "payoff": None if payoff != payoff else round(payoff, 3),
        "expectancy_per_trade_usd": None if expectancy != expectancy else round(expectancy, 3),
        "profit_factor": round(m.profit_factor, 3),
        "total_return": round(m.total_return, 4),
        "mar": None if mar != mar else round(mar, 3),
        "max_drawdown": round(m.max_drawdown, 4),
        "sharpe": round(m.sharpe, 3),
        "buy_hold_return": None if bh != bh else round(bh, 4),
        "beats_bh": (None if bh != bh else bool(m.total_return > bh)),
    }


SPLITS = {
    "BTC_15m_TRAIN": ("15m", "2020-01-01", "2022-12-31"),
    "BTC_15m_TEST":  ("15m", "2023-01-01", "2026-06-30"),
    "BTC_5m_TRAIN":  ("5m",  "2025-05-01", "2025-12-31"),
    "BTC_5m_TEST":   ("5m",  "2026-01-01", "2026-06-30"),
}


def main() -> None:
    out = {}
    for label, (tf, s, e) in SPLITS.items():
        print(f"running {label} ({tf} {s}..{e}) ...", flush=True)
        out[label] = run_window(tf, ms(s), ms(e))
        r = out[label]
        print(f"  n={r['n_trades']} win={r['win_rate']} (be {r['breakeven_wr']}) "
              f"payoff={r['payoff']} exp={r['expectancy_per_trade_usd']} pf={r['profit_factor']} "
              f"ret={r['total_return']} mar={r['mar']} dd={r['max_drawdown']} "
              f"B&H={r['buy_hold_return']} beatsBH={r['beats_bh']}", flush=True)
    with open("reports/volman_combi_oos.json", "w") as f:
        json.dump(out, f, indent=2)
    print("\nwrote reports/volman_combi_oos.json")


if __name__ == "__main__":
    main()
