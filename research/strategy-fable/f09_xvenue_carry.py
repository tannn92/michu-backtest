"""Idea 9: cross-venue funding-spread carry (Binance vs Hyperliquid), delta-neutral.
Position: if expected spread (hl-bn) > 0: SHORT HL + LONG BN (collect spread), else flip.
Signal: trailing 24h (3-event) mean spread, deadband +-0.2bps/8h (flat inside).
Costs: full switch = 4 maker fills = 6bps of notional; flat<->pos = 3bps... entry/exit
2 legs = 6bps roundtrip counted on entry+exit combined (3bps in, 3bps out).
Not modeled (flagged): venue basis drift, margin funding, liquidation tail.
Split: IS 2023-06->2025-03, OOS 2025-04->2026-07 (spread regime notably weaker OOS).
"""
import numpy as np
import pandas as pd
from lib import load_funding, MAKER_FEE

LEG_COST = 2 * MAKER_FEE  # 2 legs, one side each = 3bps per transition (in OR out)
SPLIT = pd.Timestamp("2025-04-01", tz="UTC")


def spread_series(sym):
    fb = load_funding(sym, "binance")
    fh = load_funding(sym, "hyperliquid")
    fh8 = fh.resample("8h", origin="epoch").sum()
    fb2 = fb.copy()
    fb2.index = (fb2.index - pd.Timedelta("8h")).round("1h")
    df = pd.concat([fb2.rename("bn"), fh8.rename("hl")], axis=1).dropna()
    df = df[df.index >= pd.Timestamp("2023-06-01", tz="UTC")]
    return (df["hl"] - df["bn"]).rename("spread")


def run(sym, deadband=0.2e-4, look=3):
    sp = spread_series(sym)
    sig_raw = sp.rolling(look).mean().shift(1)
    pos = pd.Series(0.0, index=sp.index)
    pos[sig_raw > deadband] = 1.0
    pos[sig_raw < -deadband] = -1.0
    pnl = pos * sp
    switches = pos.diff().abs().fillna(0) / 1.0  # 1 per enter/exit, 2 per flip
    cost = switches * LEG_COST
    net = pnl - cost
    out = {}
    for lbl, m in [("IS", sp.index < SPLIT), ("OOS", sp.index >= SPLIT)]:
        p, n_, c = pnl[m], net[m], cost[m]
        days = (m.sum()) / 3
        ann_g = p.mean() * 3 * 365
        ann_n = n_.mean() * 3 * 365
        t = n_.mean() / n_.sem()
        exposed = (pos[m] != 0).mean()
        nsw = switches[m].sum()
        print(f" {sym} {lbl}: n={m.sum()} exposed={exposed*100:.0f}% switches={nsw:.0f} "
              f"gross={ann_g*100:.2f}%/yr net={ann_n*100:.2f}%/yr t={t:.2f} "
              f"hit={(p[pos[m]!=0]>0).mean()*100:.0f}%")
        out[lbl] = ann_n
    # yearly net
    yr = net.groupby(net.index.year).sum()
    print(f"   yearly net %: {(yr*100).round(2).to_dict()}")
    return out


if __name__ == "__main__":
    for sym in ["BTC", "ETH"]:
        run(sym)
    print("\n(risks not modeled: venue basis drift while in position, margin cost, tail/liquidation)")
