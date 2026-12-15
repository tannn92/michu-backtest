"""QA INDEPENDENT #014 parity: does the production ENGINE (Core's config) reproduce MY
pandas overlay on the SAME native-1d bars? Isolates representation from data-source.
Closes the xs_momentum lesson at the execution layer — independently, not trusting Core's report.
Run: PYTHONPATH=. .venv/bin/python <this>
"""
import glob
import datetime as dt
import numpy as np
import pandas as pd
import yaml

from hlbot.backtest.runner import assemble_from_config, run_backtest

FEE = 0.00045  # taker 4.5bps, == pandas study & engine config


def native_1d(sym):
    fs = sorted(glob.glob(f"data_store/binance/{sym}/1d/*.parquet"))
    df = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("ts").sort_values("ts")
    return df.reset_index(drop=True)


def pandas_overlay(df, N=200, fee=FEE):
    c = df.set_index(pd.to_datetime(df["ts"], unit="ms"))["close"]
    r = c.pct_change().fillna(0.0)
    sma = c.rolling(N).mean()
    pos = (c > sma).astype(float).shift(1).fillna(0.0)   # no look-ahead
    sw = int((pos.diff().abs() > 0).sum())
    ret = pos * r - pos.diff().abs().fillna(0.0) * fee
    eq = (1 + ret).cumprod()
    total = eq.iloc[-1] - 1
    dd = (eq / eq.cummax() - 1).min()
    sh = ret.mean() / ret.std() * np.sqrt(365) if ret.std() > 0 else 0.0
    return dict(ret=total, dd=dd, sharpe=sh, switches=sw)


def engine_run(sym):
    cfg = yaml.safe_load(open("configs/trend_overlay_1d.yaml"))
    cfg["universe"] = [sym]
    df = native_1d(sym)
    start, end = int(df["ts"].min()), int(df["ts"].max()) + 86_400_000
    a = assemble_from_config(cfg, start=start, end=end, source="binance")
    o = run_backtest(feed=a.feed, strategy=a.strategy, risk=a.risk, guardian=a.guardian,
                     config=a.config, portfolio=a.is_portfolio)
    m = o.metrics
    return dict(ret=m.total_return, dd=m.max_drawdown, sharpe=m.profit_factor if False else
                (m.sharpe if hasattr(m, "sharpe") else float("nan")),
                n=m.num_trades), m


if __name__ == "__main__":
    sym = "BTC"
    df = native_1d(sym)
    print(f"{sym} native-1d: n={len(df)} "
          f"{pd.to_datetime(df.ts.min(),unit='ms').date()}..{pd.to_datetime(df.ts.max(),unit='ms').date()}")
    p = pandas_overlay(df)
    print(f"PANDAS(mine) ret={p['ret']:+.4f} dd={p['dd']:+.4f} sharpe={p['sharpe']:.4f} sw={p['switches']}")
    e, m = engine_run(sym)
    # dump available metric attrs for sharpe name
    attrs = [a for a in dir(m) if not a.startswith("_")]
    print(f"ENGINE       ret={e['ret']:+.4f} dd={e['dd']:+.4f} sharpe={e['sharpe']} n={e['n']}")
    print(f"  metric attrs: {attrs}")
    print(f"\nΔ ret={e['ret']-p['ret']:+.4f}  Δdd={abs(e['dd'])-abs(p['dd']):+.4f}  "
          f"n_engine={e['n']} vs switches/2={p['switches']/2:.0f}")
