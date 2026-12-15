"""Episode / null-check forensics for the XS funding-carry factor.

  [J] shuffled-signal null  : randomise the ranking -> confirms the harness has no bias
  [K] drawdown anatomy      : the worst DD episode, and which names drove it
  [L] leverage reality      : what the pre-reg 'carry only' claim looks like scaled to a
                              target return, and the drawdown you inherit with it

Usage: PYTHONPATH=. .venv/bin/python research/.../episodes.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))

from xs_carry import ANN, TEST, TRAIN, Cfg, build_panel, fmt, run, stats  # noqa: E402


def dd_anatomy(d: pd.DataFrame, picks, label: str) -> None:
    eq = (1 + d["r_net"]).cumprod()
    dd = eq / eq.cummax() - 1
    trough = dd.idxmin()
    peak = eq.loc[:trough].idxmax()
    seg = d.loc[peak:trough]
    print(f"\n   {label}: worst DD {dd.min()*100:.1f}%  from {peak.date()} to {trough.date()} "
          f"({(trough-peak).days}d)")
    print(f"      over the episode: funding={seg['r_fd'].sum()*100:+.2f}%  "
          f"price={seg['r_px'].sum()*100:+.2f}%  cost={seg['r_cost'].sum()*100:+.2f}%")
    inwin = [p for p in picks if peak <= p[0] <= trough]
    if inwin:
        from collections import Counter
        cl = Counter(x for p in inwin for x in p[1])
        cs = Counter(x for p in inwin for x in p[2])
        print(f"      most-held LONG (low-funding) names : {', '.join(f'{k}x{v}' for k, v in cl.most_common(8))}")
        print(f"      most-held SHORT (high-funding) names: {', '.join(f'{k}x{v}' for k, v in cs.most_common(8))}")


def main() -> None:
    panel = build_panel()

    print("=" * 110)
    print("[J] SHUFFLED-SIGNAL NULL CHECK  (random ranking, same machinery — should be ~0 minus costs)")
    print("=" * 110)
    C = panel["close"]
    for tag, per in (("TRAIN", TRAIN), ("TEST", TEST)):
        srs, rets = [], []
        for seed in range(30):
            rng = np.random.default_rng(seed)
            noise = pd.DataFrame(
                rng.standard_normal(C.shape), index=C.index, columns=C.columns
            ).where(panel["fund"].notna())
            p2 = {"close": C, "dvol": panel["dvol"], "fund": noise}
            # price P&L uses real prices; only the RANKING is randomised, so we re-inject
            # the true funding for the P&L by running on a panel whose signal is noise but
            # whose funding accrual is real -> emulated by zeroing the funding component.
            r = run({"close": C, "dvol": panel["dvol"], "fund": noise}, Cfg(), per[0], per[1])
            s = stats(r.daily["r_px"] + r.daily["r_cost"])  # price + cost only (funding is fake)
            srs.append(s["sharpe"])
            rets.append(s["ann_ret"])
        print(f"   {tag}: 30 random rankings -> price+cost SR mean={np.mean(srs):+.2f} "
              f"sd={np.std(srs):.2f} min={np.min(srs):+.2f} max={np.max(srs):+.2f} | "
              f"ann ret mean={np.mean(rets)*100:+.1f}%")
        real = run(panel, Cfg(), per[0], per[1])
        rs = stats(real.daily["r_px"] + real.daily["r_cost"])
        z = (rs["sharpe"] - np.mean(srs)) / (np.std(srs) + 1e-9)
        print(f"        real funding ranking -> price+cost SR={rs['sharpe']:+.2f}  "
              f"(z vs random = {z:+.2f})")

    print("\n" + "=" * 110)
    print("[K] DRAWDOWN ANATOMY (primary spec)")
    print("=" * 110)
    for tag, per in (("TRAIN", TRAIN), ("TEST", TEST)):
        r = run(panel, Cfg(), per[0], per[1])
        dd_anatomy(r.daily, r.picks, tag)

    print("\n" + "=" * 110)
    print("[L] WHAT YOU ACTUALLY HARVEST — carry vs the price risk you must wear")
    print("=" * 110)
    for tag, per in (("TRAIN", TRAIN), ("TEST", TEST)):
        r = run(panel, Cfg(), per[0], per[1])
        d = r.daily
        carry = d["r_fd"] + d["r_cost"]
        cs, ps, ts = stats(carry), stats(d["r_px"]), stats(d["r_net"])
        print(f"\n   {tag}")
        print(f"      carry net of cost : {cs['ann_ret']*100:+6.2f}%/yr  vol={cs['vol']*100:5.2f}%  DD={cs['maxdd']*100:6.2f}%")
        print(f"      price component   : {ps['ann_ret']*100:+6.2f}%/yr  vol={ps['vol']*100:5.2f}%  DD={ps['maxdd']*100:6.2f}%")
        print(f"      total             : {ts['ann_ret']*100:+6.2f}%/yr  vol={ts['vol']*100:5.2f}%  DD={ts['maxdd']*100:6.2f}%")
        need = 0.15 / max(cs["ann_ret"], 1e-9)
        print(f"      leverage needed for a 15%/yr carry-only target: {need:.1f}x gross "
              f"=> price-component DD would become ~{ps['maxdd']*need*100:.0f}%")


if __name__ == "__main__":
    main()
