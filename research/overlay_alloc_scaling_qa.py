"""Sharpe-preservation + DD-scaling on BTC FULL history (stable Sharpe), alloc f=0.30 vs parity f=1.0."""
import glob, yaml, numpy as np, pandas as pd
from hlbot.backtest.runner import assemble_from_config, run_backtest
def span(sym):
    fs=sorted(glob.glob(f"data_store/binance/{sym}/1d/*.parquet"))
    df=pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("ts").sort_values("ts")
    return int(df.ts.min()), int(df.ts.max())+86_400_000, len(df)
def run(cfg,sym):
    s,e,n=span(sym); a=assemble_from_config(cfg,start=s,end=e,source="binance")
    o=run_backtest(feed=a.feed,strategy=a.strategy,risk=a.risk,guardian=a.guardian,config=a.config,portfolio=a.is_portfolio)
    m=o.metrics
    ratios=[abs(f.qty*f.price)/10000.0 for f in o.result.fills if not getattr(f,"reduce_only",False)][:3]
    return m,ratios,n
live=yaml.safe_load(open("configs/trend_overlay_eth_live.yaml"))
live["universe"]=["BTC"]; live["execution"]["funding"]["enabled"]=False
m,r,n=run(live,"BTC")
print(f"ALLOC f=0.30 BTC full: n={n} tr={m.num_trades} ret={m.total_return:+.3f} DD={m.max_drawdown:+.4f} Sharpe={m.sharpe:.4f} sizing={[round(x,4) for x in r]}")
par=yaml.safe_load(open("configs/trend_overlay_1d.yaml")); par["universe"]=["BTC"]; par["execution"]["slippage_bps"]=2.0
m1,r1,_=run(par,"BTC")
print(f"PARITY f=1.0 BTC full: tr={m1.num_trades} ret={m1.total_return:+.3f} DD={m1.max_drawdown:+.4f} Sharpe={m1.sharpe:.4f}")
print(f"\nSharpe Δ = {m.sharpe-m1.sharpe:+.4f} (expect ~0, f-invariant); DD ratio = {m.max_drawdown/m1.max_drawdown:.3f} (expect ~0.30)")
