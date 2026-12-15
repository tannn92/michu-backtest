"""OOS for volman_combi v2 (faithful: buildup-gate + loose-inside + frantic + adverse-magnet).

Owner directive 2026-07-02: judge by NET PROFIT, not buy-and-hold. Frozen params from
research/volman-combi-v2-prereg.md (buildup TRAIN-calibrated to ~22% base, TEST untouched).
Prod-engine only. Run: PYTHONPATH=. .venv/bin/python research/volman_combi_v2_oos.py
Output: reports/volman_combi_v2_oos.json
"""
from __future__ import annotations

import datetime as dt
import json

from hlbot.backtest.runner import assemble_from_config, run_backtest
from research.volman_combi_oos import ResearchGuardian

BREAKEVEN_WR = 1.0 / 3.0

V2 = dict(
    buildup_required=True, buildup_win=6, buildup_span_atr=2.0, buildup_ema_atr=1.0,
    inside_strict=False, inside_tol_atr=0.10,
    frantic_skip=True, frantic_win=10, frantic_frac=0.5,
    adverse_skip=True, rn_grid_usd=500.0, adverse_atr=0.25,
)


def ms(d: str) -> int:
    return int(dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def cfg_for(tf: str, params: dict) -> dict:
    return {
        "universe": ["BTC"], "timeframe": tf,
        "data": {"binance": {"base_url": "x", "symbols": {"BTC": "BTCUSDT"}},
                 "hyperliquid": {"info_url": "x", "ws_url": "x"},
                 "store": {"backend": "parquet", "path": "data_store/"}},
        "strategy": {"name": "volman_combi", "params": params},
        "risk": {"max_leverage": 5, "risk_per_trade_pct": 0.5,
                 "max_concurrent_positions": 1, "stop_loss_pct": 1.0, "take_profit_pct": 2.0},
        "execution": {"mode": "backtest", "limit_good_bars": 1,
                      "fees": {"taker_bps": 4.5, "maker_bps": 1.5},
                      "slippage_bps": 2.0, "funding": {"enabled": False}},
        "guardian": {"session_risk_budget_usd": 200}, "backtest": {"starting_equity": 10000.0},
    }


def run_window(tf: str, start: int, end: int, params: dict = None) -> dict:
    p = params if params is not None else V2
    a = assemble_from_config(cfg_for(tf, p), start=start, end=end, source="binance",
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
    return {
        "tf": tf, "n_trades": n,
        "total_return": round(m.total_return, 4),  # HEADLINE (net, after fees)
        "profit_factor": round(m.profit_factor, 3),
        "expectancy_per_trade_usd": None if expectancy != expectancy else round(expectancy, 3),
        "win_rate": round(win_rate, 4), "breakeven_wr": round(BREAKEVEN_WR, 4),
        "payoff": None if payoff != payoff else round(payoff, 3),
        "max_drawdown": round(m.max_drawdown, 4),
        "mar": None if mar != mar else round(mar, 3),
    }


SPLITS = {
    "BTC_15m_TRAIN": ("15m", "2020-01-01", "2022-12-31"),
    "BTC_15m_TEST":  ("15m", "2023-01-01", "2026-06-30"),
    "BTC_15m_TEST_H1": ("15m", "2023-01-01", "2024-09-15"),   # regime-robustness halves
    "BTC_15m_TEST_H2": ("15m", "2024-09-16", "2026-06-30"),
    "BTC_5m_TRAIN":  ("5m",  "2025-05-01", "2025-12-31"),
    "BTC_5m_TEST":   ("5m",  "2026-01-01", "2026-06-30"),
}


def main() -> None:
    out = {}
    for label, (tf, s, e) in SPLITS.items():
        print(f"running {label} ({tf} {s}..{e}) ...", flush=True)
        r = run_window(tf, ms(s), ms(e))
        out[label] = r
        print(f"  n={r['n_trades']} RET={r['total_return']:+} pf={r['profit_factor']} "
              f"exp={r['expectancy_per_trade_usd']} win={r['win_rate']} payoff={r['payoff']} "
              f"dd={r['max_drawdown']} mar={r['mar']}", flush=True)
    with open("reports/volman_combi_v2_oos.json", "w") as f:
        json.dump(out, f, indent=2)
    print("\nwrote reports/volman_combi_v2_oos.json")


if __name__ == "__main__":
    main()
