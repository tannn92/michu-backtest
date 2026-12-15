"""PRISM book entries (L1/L2/L3 × LONG/SHORT × 1d/4h, book exit E1 + E2 target) re-run on a fresh alt
set (HYPE, SOL, XRP, DOGE, ADA, SUI, AVAX, LINK, ENA, ZEC; HYPE also from Hyperliquid), data to
2026-10-17. Reuses research/prism-2026-09/harness.py machinery unchanged (same exits, same nulls:
N2 = random entry in the same daily phase, N3 = random entry in the same SMA200 state; NET = 5 bps/side
+ funding). Plus a phase-only check: forward 20-bar return by daily phase vs SMA200 state."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "prism-2026-09"))
import harness as H  # noqa: E402

H.CACHE, H.FUND, H.FEATS = HERE / "scratch" / "klines", HERE / "scratch" / "funding", \
    HERE / "scratch" / "feats"
H.VARIANTS = ("base",)
H.PERIODS.update({"FULL": ("2020-01-01", "2026-10-17"), "TEST": ("2024-01-01", "2026-10-17"),
                  "OOS": ("2026-09-01", "2026-10-17")})
SYMS = ["HYPE", "HYPEHL", "SOL", "XRP", "DOGE", "ADA", "SUI", "AVAX", "LINK", "ENA", "ZEC"]
P = H.P


def null_exp(cell, sym, ex, period, kind, n):
    raw = H.null_raw(cell, sym, ex, period, kind, n)
    if raw is None:
        return None
    return raw


def main() -> None:
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=8) as pool:
        list(pool.map(H.stage_a, SYMS))
    rows = []
    for look in H.LOOKS:
        for side in H.SIDES:
            for tf in H.TFS:
                cell = {"id": f"{look}_{side[0]}_{tf}_alts", "look": look, "side": side, "tf": tf,
                        "variant": "base", "ablate": None, "primary": True}
                for ex in ("E1", "E2"):
                    for period in ("FULL", "TEST"):
                        allr, raws = {"N2": [], "N3": []}, []
                        book_all = []
                        for sym in SYMS:
                            tr, _ = H.book_trades(cell, sym, ex)
                            tr = H.slice_period(tr, period)
                            rs = H.r_net(tr, H.FEE)
                            row = {"look": look, "side": side, "tf": tf, "exit": ex,
                                   "period": period, "sym": sym, **H.stats(rs)}
                            for kind in ("N2", "N3"):
                                raw = H.null_raw(cell, sym, ex, period, kind, len(rs))
                                sc = H.null_scores([raw], H.FEE) if raw else {}
                                row[f"{kind}_expR"] = float(np.nanmean(sc["exps"])) if sc else np.nan
                                if raw and sym != "HYPEHL":
                                    allr[kind].append(raw)
                            rows.append(row)
                            if sym != "HYPEHL":
                                book_all.append(rs)
                        rs = np.concatenate(book_all) if book_all else np.array([])
                        row = {"look": look, "side": side, "tf": tf, "exit": ex, "period": period,
                               "sym": "POOL", **H.stats(rs)}
                        for kind in ("N2", "N3"):
                            sc = H.null_scores(allr[kind], H.FEE)
                            if sc:
                                e = sc["exps"]
                                row[f"{kind}_expR"] = float(np.nanmean(e))
                                row[f"{kind}_pct"] = float(np.nanmean(e >= row["expR"])) \
                                    if row["n"] else np.nan   # one-sided p: null ≥ book
                        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(HERE / "results.csv", index=False)

    # phase-only: forward 20-bar return (1d) by daily phase vs SMA200 state
    ph_rows = []
    for sym in SYMS:
        d = H.feats(sym, "1d", "base")
        c = d["c"]
        fwd = np.full(len(c), np.nan)
        fwd[:-20] = c[20:] / c[:-20] - 1
        m = d["warm"] & np.isfinite(fwd)
        up = d["c"] > d["sma"]
        for code, name in enumerate(P.PHASES):
            sel = m & (d["phase"] == code)
            ph_rows.append({"sym": sym, "phase": name, "n": int(sel.sum()),
                            "fwd20": float(np.nanmean(fwd[sel])) if sel.any() else np.nan})
        for lab, sel in (("SMA_UP", m & up), ("SMA_DOWN", m & ~up), ("ALL", m)):
            ph_rows.append({"sym": sym, "phase": lab, "n": int(sel.sum()),
                            "fwd20": float(np.nanmean(fwd[sel]))})
    pd.DataFrame(ph_rows).to_csv(HERE / "phase_fwd.csv", index=False)
    print("done", len(df))


if __name__ == "__main__":
    main()
