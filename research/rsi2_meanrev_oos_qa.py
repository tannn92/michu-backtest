"""QA INDEPENDENT honesty-gate reproduction for rsi2_meanrev (1h, MAKER), BTC + ETH.
Separate from PM's CLI on purpose. Mirrors configs/rsi2_maker_1h.yaml a-priori params.
Per-symbol × {OOS-h1, OOS-h2, full-cycle, bear} + a TAKER-forced counterfactual to bound
fee-dependence (the maker-fill crux). Owner bar = net profit + survival.
Run: PYTHONPATH=. .venv/bin/python research/rsi2_meanrev_oos_qa.py -> reports/rsi2_meanrev_oos_qa.json
"""
from __future__ import annotations

import datetime as dt
import json

from hlbot.backtest.runner import assemble_from_config, run_backtest
from research.volman_combi_oos import ResearchGuardian


def ms(d): return int(dt.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def cfg(symbol, maker):
    return {
        "universe": [symbol], "timeframe": "1h",
        "data": {"binance": {"base_url": "x", "symbols": {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}},
                 "hyperliquid": {"info_url": "x", "ws_url": "x"},
                 "store": {"backend": "parquet", "path": "data_store/"}},
        "strategy": {"name": "rsi2_meanrev",
                     "params": {"rr": 2.0, "maker_entry": maker, "oversold": 10.0, "exit_level": 60.0}},
        "risk": {"max_leverage": 5, "risk_per_trade_pct": 0.2,
                 "max_concurrent_positions": 2, "stop_loss_pct": 1.0, "take_profit_pct": 2.0},
        "execution": {"mode": "backtest", "limit_good_bars": 1,
                      "fees": {"taker_bps": 4.5, "maker_bps": 1.5},
                      "slippage_bps": 2.0, "funding": {"enabled": False}},
        "guardian": {"session_risk_budget_usd": 200}, "backtest": {"starting_equity": 10000.0},
    }


def run(symbol, maker, s, e):
    a = assemble_from_config(cfg(symbol, maker), start=ms(s), end=ms(e),
                             source="binance", guardian=ResearchGuardian())
    o = run_backtest(feed=a.feed, strategy=a.strategy, risk=a.risk, guardian=a.guardian,
                     config=a.config, portfolio=a.is_portfolio)
    m = o.metrics
    return {"n": m.num_trades, "ret": round(m.total_return, 4), "pf": round(m.profit_factor, 3),
            "win": round(m.win_rate, 4), "dd": round(m.max_drawdown, 4),
            "avg_win": round(getattr(m, "avg_win", float("nan")), 5),
            "avg_loss": round(getattr(m, "avg_loss", float("nan")), 5)}


WINDOWS = {"OOS_h1": ("2023-01-01", "2024-06-30"), "OOS_h2": ("2024-07-01", "2026-06-30"),
           "full": ("2021-01-01", "2024-12-31"), "bear": ("2021-11-01", "2022-12-31")}


def main():
    out = {}
    for maker in (True, False):
        tag = "MAKER" if maker else "TAKER"
        out[tag] = {}
        for sym in ("BTC", "ETH"):
            out[tag][sym] = {}
            for wl, (s, e) in WINDOWS.items():
                r = run(sym, maker, s, e)
                out[tag][sym][wl] = r
                print(f"{tag} {sym} {wl:8s} n={r['n']:4d} ret={r['ret']:+.4f} pf={r['pf']:.3f} "
                      f"win={r['win']:.3f} dd={r['dd']:.4f} aw={r['avg_win']} al={r['avg_loss']}", flush=True)
    with open("reports/rsi2_meanrev_oos_qa.json", "w") as f:
        json.dump(out, f, indent=2)
    print("\nwrote reports/rsi2_meanrev_oos_qa.json")


if __name__ == "__main__":
    main()
