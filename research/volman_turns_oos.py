"""OOS for Volman R3 batch: volman_pbr (A/B) + volman_tff (A/B), BTC 15m.
Owner bar: net profit + survival; anti-bias gate = BOTH variants must pass. TAKER fees
(passive-robustness). Frozen a-priori params (research/volman-r3-prereg.md). Prod-engine only.
Run: PYTHONPATH=. .venv/bin/python research/volman_turns_oos.py  -> reports/volman_turns_oos.json
"""
from __future__ import annotations

import datetime as dt
import json

from hlbot.backtest.runner import assemble_from_config, run_backtest
from research.volman_combi_oos import ResearchGuardian


def ms(d): return int(dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def cfg(name, params):
    return {
        "universe": ["BTC"], "timeframe": "15m",
        "data": {"binance": {"base_url": "x", "symbols": {"BTC": "BTCUSDT"}},
                 "hyperliquid": {"info_url": "x", "ws_url": "x"},
                 "store": {"backend": "parquet", "path": "data_store/"}},
        "strategy": {"name": name, "params": params},
        "risk": {"max_leverage": 5, "risk_per_trade_pct": 0.2,
                 "max_concurrent_positions": 1, "stop_loss_pct": 1.0, "take_profit_pct": 2.0},
        "execution": {"mode": "backtest", "limit_good_bars": 1,
                      "fees": {"taker_bps": 4.5, "maker_bps": 1.5},
                      "slippage_bps": 2.0, "funding": {"enabled": False}},
        "guardian": {"session_risk_budget_usd": 200}, "backtest": {"starting_equity": 10000.0},
    }


def run(name, variant, s, e):
    a = assemble_from_config(cfg(name, {"variant": variant}), start=ms(s), end=ms(e),
                             source="binance", guardian=ResearchGuardian())
    o = run_backtest(feed=a.feed, strategy=a.strategy, risk=a.risk, guardian=a.guardian,
                     config=a.config, portfolio=a.is_portfolio)
    m = o.metrics
    return {"n": m.num_trades, "ret": round(m.total_return, 4), "pf": round(m.profit_factor, 3),
            "win": round(m.win_rate, 4), "dd": round(m.max_drawdown, 4)}


WINDOWS = {"TRAIN": ("2020-01-01", "2022-12-31"), "TEST": ("2023-01-01", "2026-06-30"),
           "TEST_H1": ("2023-01-01", "2024-09-15"), "TEST_H2": ("2024-09-16", "2026-06-30")}
MODELS = [("volman_pbr", "A"), ("volman_pbr", "B"), ("volman_tff", "A"), ("volman_tff", "B")]


def main():
    out = {}
    for name, v in MODELS:
        key = f"{name}:{v}"
        out[key] = {}
        for wlabel, (s, e) in WINDOWS.items():
            r = run(name, v, s, e)
            out[key][wlabel] = r
            print(f"{key:14s} {wlabel:8s} n={r['n']:4d} ret={r['ret']:+.4f} pf={r['pf']:.3f} "
                  f"win={r['win']:.3f} dd={r['dd']:.4f}", flush=True)
    with open("reports/volman_turns_oos.json", "w") as f:
        json.dump(out, f, indent=2)
    print("\nwrote reports/volman_turns_oos.json")


if __name__ == "__main__":
    main()
