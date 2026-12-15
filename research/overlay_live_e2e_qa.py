"""QA e2e RE-GATE of the LIVE allocation config (#014 overlay-alloc-path).
Runs configs/trend_overlay_eth_live.yaml (f=0.30 allocation-mode) through the production
engine and verifies: (1) sizing = f×equity from fills (NOT 100%-hack), (2) Sharpe PRESERVED
under f-scaling vs the f=1.0 parity, (3) DD scales ~f, (4) no-look-ahead (already code-audited).
funding disabled to match Core's backtest smoke (no live funding_provider seam in backtest).
Run: PYTHONPATH=. .venv/bin/python <this>
"""
import glob
import numpy as np
import pandas as pd
import yaml
from hlbot.backtest.runner import assemble_from_config, run_backtest


def span(sym):
    fs = sorted(glob.glob(f"data_store/binance/{sym}/1d/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("ts").sort_values("ts")
    return int(df.ts.min()), int(df.ts.max()) + 86_400_000, len(df)


def run(cfg, sym):
    s, e, n = span(sym)
    a = assemble_from_config(cfg, start=s, end=e, source="binance")
    o = run_backtest(feed=a.feed, strategy=a.strategy, risk=a.risk, guardian=a.guardian,
                     config=a.config, portfolio=a.is_portfolio)
    m = o.metrics
    # sizing: notional/equity at each opening fill (reduce_only=False)
    ratios = []
    eq = 10000.0
    for f in o.result.fills:
        if not getattr(f, "reduce_only", False):
            notional = abs(f.qty * f.price)
            ratios.append(notional / eq)  # approx vs starting equity (first fills)
    return m, ratios, n


if __name__ == "__main__":
    live = yaml.safe_load(open("configs/trend_overlay_eth_live.yaml"))
    live["execution"]["funding"]["enabled"] = False  # match Core smoke (no backtest funding feed)

    print("=== LIVE alloc config (f=0.30) — ETH native-1d ===")
    m, ratios, n = run(live, "ETH")
    first = ratios[:3] if ratios else []
    print(f"n_bars={n} trades={m.num_trades} ret={m.total_return:+.4f} DD={m.max_drawdown:+.4f} "
          f"Sharpe={m.sharpe:.4f}")
    print(f"opening-fill notional/equity (first 3): {[round(r,4) for r in first]}  (expect ~0.30)")

    # f=1.0 comparison on SAME ETH bars: use the parity 100%-notional config
    par = yaml.safe_load(open("configs/trend_overlay_1d.yaml"))
    par["universe"] = ["ETH"]
    par["execution"]["slippage_bps"] = 2.0  # match live slip so only f differs (fees same)
    print("\n=== PARITY config (f=1.0, 100%-notional) — ETH native-1d, slip matched ===")
    m1, ratios1, _ = run(par, "ETH")
    print(f"trades={m1.num_trades} ret={m1.total_return:+.4f} DD={m1.max_drawdown:+.4f} Sharpe={m1.sharpe:.4f}")

    print("\n=== f-scaling checks ===")
    print(f"Sharpe: live(f=.3)={m.sharpe:.4f} vs parity(f=1)={m1.sharpe:.4f}  Δ={m.sharpe-m1.sharpe:+.4f}  (expect ~0)")
    if m1.max_drawdown != 0:
        print(f"DD ratio live/parity = {m.max_drawdown/m1.max_drawdown:.3f}  (expect ~0.30)")
