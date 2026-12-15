"""QA INDEPENDENT honesty-gate reproduction for S1 (al_brooks_h2), BTC 15m, TAKER.

Separate from any PM runner ON PURPOSE (a bug in PM's harness must not be replicated in
QA's). Mirrors the COUNTERSIGNED config `configs/al_brooks_h2.yaml` params exactly + the
frozen Volman OOS split. PRIMARY bracket = 1:1 (rr=1.0). Owner bar = net profit + survival.
Raw-edge measurement uses ResearchGuardian (no-op) — at max_dd=1.0 the real guardian only
halts at total loss, so for a non-blow-up run n/win match; ret differs only if a halt fired.

Run: PYTHONPATH=. .venv/bin/python research/al_brooks_h2_oos_qa.py -> reports/al_brooks_h2_oos_qa.json
Pre-reg: research/al-brooks-s1-prereg.md · countersign ebdd950 · entry-model A a85c385.
"""
from __future__ import annotations

import datetime as dt
import json

from hlbot.backtest.runner import assemble_from_config, run_backtest
from research.volman_combi_oos import ResearchGuardian


def ms(d): return int(dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def cfg(params):
    return {
        "universe": ["BTC"], "timeframe": "15m",
        "data": {"binance": {"base_url": "x", "symbols": {"BTC": "BTCUSDT"}},
                 "hyperliquid": {"info_url": "x", "ws_url": "x"},
                 "store": {"backend": "parquet", "path": "data_store/"}},
        "strategy": {"name": "al_brooks_h2", "params": params},
        "risk": {"max_leverage": 5, "risk_per_trade_pct": 0.5,
                 "max_concurrent_positions": 1, "stop_loss_pct": 1.0, "take_profit_pct": 2.0},
        "execution": {"mode": "backtest", "limit_good_bars": 1,
                      "fees": {"taker_bps": 4.5, "maker_bps": 1.5},
                      "slippage_bps": 2.0, "funding": {"enabled": False}},
        "guardian": {"session_risk_budget_usd": 200}, "backtest": {"starting_equity": 10000.0},
    }


# countersigned params (configs/al_brooks_h2.yaml); A/B = state_gate on/off. rr=1.0 PRIMARY.
BASE = {"rr": 1.0, "strong_trend_proxy": True, "ema_len": 20, "atr_len": 14,
        "retrace_max": 0.75, "ema_atr_k": 0.5}


def run(state_gate, s, e):
    params = {**BASE, "state_gate": state_gate}
    a = assemble_from_config(cfg(params), start=ms(s), end=ms(e),
                             source="binance", guardian=ResearchGuardian())
    o = run_backtest(feed=a.feed, strategy=a.strategy, risk=a.risk, guardian=a.guardian,
                     config=a.config, portfolio=a.is_portfolio)
    m = o.metrics
    return {"n": m.num_trades, "ret": round(m.total_return, 4), "pf": round(m.profit_factor, 3),
            "win": round(m.win_rate, 4), "dd": round(m.max_drawdown, 4)}


WINDOWS = {"TRAIN": ("2020-01-01", "2022-12-31"),
           "TEST_H1": ("2023-01-01", "2024-09-15"), "TEST_H2": ("2024-09-16", "2026-06-30")}
VARIANTS = [("S1-A", True), ("S1-B", False)]


def main():
    out = {}
    for label, sg in VARIANTS:
        out[label] = {}
        for wlabel, (s, e) in WINDOWS.items():
            r = run(sg, s, e)
            out[label][wlabel] = r
            print(f"{label:5s} {wlabel:8s} n={r['n']:4d} ret={r['ret']:+.4f} pf={r['pf']:.3f} "
                  f"win={r['win']:.3f} dd={r['dd']:.4f}", flush=True)
    with open("reports/al_brooks_h2_oos_qa.json", "w") as f:
        json.dump(out, f, indent=2)
    print("\nwrote reports/al_brooks_h2_oos_qa.json")


if __name__ == "__main__":
    main()
