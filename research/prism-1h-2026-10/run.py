"""PRISM book (L1/L2/L3 × LONG/SHORT, book exit E1 + E2 target) on the 1h signal frame for BTC, ETH
+ the prism-alts-2026-10 alt set, data to 2026-10-17. research/prism-2026-09/harness.py + prism.py
are used unchanged; the only additions are what a new frame needs (declared before any result):
  * TF_MS/BARS_PER_DAY gain "1h"; profile bin step for 1h = 0.0025 (4h step 0.005 scaled by
    sqrt(1h/4h) = 1/2, same per-bar-vol logic as 1d→4h);
  * everything else frozen: profile_bars=120 (= 5 days on 1h), daily phase/VA/cycle context, CAP=250
    bars, stop/target rules, nulls N2 (same daily phase) / N3 (same SMA200 state), 200 draws.
NET = 5 bps/side + funding; also fee 0 (gross) to see whether the entry carries any information."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prism-2026-09"))
import harness as H  # noqa: E402

P = H.P
P.TF_MS["1h"], P.BARS_PER_DAY["1h"], H.BARS_PER_YEAR["1h"] = 3_600_000, 24, 24 * 365.0
STEPS = {"1d": P.DEFAULT.step_1d, "4h": P.DEFAULT.step_4h, "1h": 0.0025}
P.Params.step = lambda self, tf: STEPS[tf] if tf != "1d" else self.step_1d
H.CACHE, H.FUND, H.FEATS = HERE / "scratch" / "klines", HERE / "scratch" / "funding", \
    HERE / "scratch" / "feats"
H.VARIANTS = ("base",)
H.PERIODS.update({"FULL": ("2020-01-01", "2026-10-17"), "TEST": ("2024-01-01", "2026-10-17"),
                  "OOS": ("2026-01-01", "2026-10-17")})
SYMS = ["BTC", "ETH", "HYPE", "SOL", "XRP", "DOGE", "ADA", "SUI", "AVAX", "LINK", "ENA", "ZEC"]
TF = "1h"


def stage_a(sym: str) -> str:
    d1, dh = H.load(sym, "1d"), H.load(sym, TF)
    p = P.DEFAULT
    daily = P._daily_block(d1, p)
    f = P.features(dh, d1, TF, p, daily)
    ph = np.array([H.PHASE_CODE.get(str(x), -1) for x in f.phase], dtype=np.int8)
    prev = np.concatenate([np.full(p.ema_rise_bars, np.nan), f.e_m[:-p.ema_rise_bars]])
    rise, fall = f.e_m > prev, f.e_m < prev
    out = {"ts": f.ts, "o": f.o, "h": f.h, "lo": f.lo, "c": f.c, "atr": f.atr,
           "e_m": f.e_m, "sma": f.sma200_1d, "mf": f.mf, "phase": ph,
           "tgt_up": f.st.tgt_up, "tgt_dn": f.st.tgt_dn, "vah": f.st.vah,
           "val": f.st.val, "warm": f.warm,
           "rib_up": (f.d_mid > f.e_m) & (f.e_m > f.e_l) & rise & (f.c >= f.e_m),
           "rib_dn": (f.d_mid < f.e_m) & (f.e_m < f.e_l) & fall & (f.c <= f.e_m)}
    for look in H.LOOKS:
        for side in H.SIDES:
            out[f"sig_{look}_{side}"] = P.detect(f, look, side)
    d = H.FEATS / "base"
    d.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(d / f"{sym}_{TF}.npz", **out)
    return f"{sym} {len(f.c)} bars"


def bps(tr: dict, fee: float) -> float:
    if not len(tr["gross"]):
        return np.nan
    return float(np.mean(tr["gross"] - 2.0 * fee * 1e-4 - tr["fund"]) * 1e4)


def main() -> None:
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=6) as pool:
        for s in pool.map(stage_a, SYMS):
            print(s, flush=True)
    rows = []
    for look in H.LOOKS:
        for side in H.SIDES:
            cell = {"id": f"{look}_{side[0]}_{TF}_1h", "look": look, "side": side, "tf": TF,
                    "variant": "base", "ablate": None, "primary": True}
            for ex in ("E1", "E2"):
                for period in ("FULL", "TEST", "OOS"):
                    allr, book_all, trs = {"N2": [], "N3": []}, [], []
                    for sym in SYMS:
                        tr, _ = H.book_trades(cell, sym, ex)
                        tr = H.slice_period(tr, period)
                        rs = H.r_net(tr, H.FEE)
                        row = {"look": look, "side": side, "exit": ex, "period": period,
                               "sym": sym, **H.stats(rs), "expR_gross": float(np.mean(
                                   H.r_net(tr, 0.0))) if len(rs) else np.nan,
                               "bps_net": bps(tr, H.FEE)}
                        for kind in ("N2", "N3"):
                            raw = H.null_raw(cell, sym, ex, period, kind, len(rs))
                            sc = H.null_scores([raw], H.FEE) if raw else {}
                            row[f"{kind}_expR"] = float(np.nanmean(sc["exps"])) if sc else np.nan
                            if raw:
                                allr[kind].append(raw)
                        rows.append(row)
                        book_all.append(rs)
                        trs.append(tr)
                    rs = np.concatenate(book_all)
                    g = np.concatenate([H.r_net(t, 0.0) for t in trs if len(t["gross"])] or
                                       [np.array([])])
                    row = {"look": look, "side": side, "exit": ex, "period": period,
                           "sym": "POOL", **H.stats(rs),
                           "expR_gross": float(g.mean()) if len(g) else np.nan,
                           "bps_net": float(np.nanmean([bps(t, H.FEE) for t in trs
                                                        if len(t["gross"])]
                                                       or [np.nan]))}
                    for kind in ("N2", "N3"):
                        sc = H.null_scores(allr[kind], H.FEE)
                        sg = H.null_scores(allr[kind], 0.0)
                        if sc:
                            e = sc["exps"]
                            row[f"{kind}_expR"] = float(np.nanmean(e))
                            row[f"{kind}_pct"] = float(np.nanmean(e >= row["expR"])) \
                                if row["n"] else np.nan   # one-sided p: null ≥ book
                            row[f"{kind}_gross"] = float(np.nanmean(sg["exps"]))
                    rows.append(row)
                    print(look, side, ex, period, row["n"], round(row["expR"], 3)
                          if row["n"] else None, flush=True)
    pd.DataFrame(rows).to_csv(HERE / "results.csv", index=False)
    print("done", len(rows))


if __name__ == "__main__":
    main()
