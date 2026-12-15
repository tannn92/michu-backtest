"""Wyckoff-swing PRISTINE-COIN / EMPTY-SEAT test — see PREREG.txt (frozen first).

Reuses research/wyckoff_swing_test.py VERBATIM (import, zero edits): indicators,
build_flags, find_setup, simulate, constants. Runs the sequential sim per coin on the
survivorship-free 684-perp panel, then assigns each PRIMARY long trade (S1_spring,
S2_sos) to structural cells at its DECISION bar:
  A  = SMA200 exists and close > SMA200   (redundancy zone: overlay is long)
  B1 = SMA200 not yet defined             (pristine early life)
  B2 = SMA200 exists and close <= SMA200  (flat/below zone)
  B  = B1 + B2  (the empty seat — decisive)

Run: PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/wyckoff-pristine/pristine_test.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = ROOT / "research/opus5-sweep-2026-08/listing-drift/scratch/klines_1d"
OUT = Path(__file__).resolve().parent

spec = importlib.util.spec_from_file_location("wst", ROOT / "research/wyckoff_swing_test.py")
wst = importlib.util.module_from_spec(spec)
sys.modules["wst"] = wst
spec.loader.exec_module(wst)

LIQ_PRIMARY = 1_000_000.0   # trailing-30-bar MEDIAN quote volume at decision bar
LIQ_ROBUST = 5_000_000.0
EXCLUDE = {"BTCUSDT", "ETHUSDT"}   # seen by the original campaign


def load_panel_symbol(path: Path) -> pd.DataFrame | None:
    rows = json.load(open(path))
    if not rows:
        return None
    df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close",
                                     "volume", "quote_vol", "trades"])
    for c in ("open", "high", "low", "close", "volume", "quote_vol"):
        df[c] = df[c].astype(float)
    real = (df["volume"] > 0) & (df["trades"] > 0)
    if not real.any():
        return None
    df = df.loc[real.idxmax():]
    df = df[df["trades"] > 0]                      # drop interior halt rows
    df["date"] = pd.to_datetime(df["ts"], unit="ms")
    return df.set_index("date")[["open", "high", "low", "close", "volume", "quote_vol"]]


def run_symbol(sym: str, d: pd.DataFrame) -> list[dict]:
    d = wst.indicators(d.copy())
    # causal trailing-30 median quote volume for the liquidity guard
    d["liq30"] = d["quote_vol"].rolling(30).median().shift(1)
    trades, _F = wst.simulate(d, sym)
    dates = d.index
    pos = {dt: i for i, dt in enumerate(dates)}
    out = []
    for tr in trades:
        i = pos.get(tr["entry_date"])
        if i is None or i == 0:
            continue
        t = i - 1                                   # decision bar
        sma = d["sma200"].iloc[t]
        c = d["close"].iloc[t]
        cell = "B1" if np.isnan(sma) else ("A" if c > sma else "B2")
        tr = dict(tr)
        tr["cell"] = cell
        tr["liq30"] = float(d["liq30"].iloc[t]) if np.isfinite(d["liq30"].iloc[t]) else np.nan
        tr["year"] = tr["entry_date"].year
        out.append(tr)
    return out


def agg(trades: list[dict]) -> dict:
    if not trades:
        return dict(n=0)
    rn = np.array([t["R_net"] for t in trades])
    rg = np.array([t["R_gross"] for t in trades])
    fn = np.array([t["frac_net"] for t in trades])
    pf = lambda x: (x[x > 0].sum() / -x[x < 0].sum()) if (x < 0).any() else float("inf")
    return dict(n=len(trades), win=float((rn > 0).mean()),
                pf_gross=float(pf(rg)), pf_net=float(pf(rn)),
                expR_net=float(rn.mean()), expR_gross=float(rg.mean()),
                medR_net=float(np.median(rn)), sum_frac_net=float(fn.sum()),
                top_share=float(np.max(fn) / fn.sum()) if fn.sum() > 0 else np.nan)


def show(label: str, trades: list[dict]) -> None:
    m = agg(trades)
    if m["n"] == 0:
        print(f"{label:34s} n=0")
        return
    print(f"{label:34s} n={m['n']:4d} win={m['win']:.2f} PFg={m['pf_gross']:5.2f} "
          f"PFn={m['pf_net']:5.2f} expRg={m['expR_gross']:+.3f} expRn={m['expR_net']:+.3f} "
          f"medRn={m['medR_net']:+.3f} sum_frac={m['sum_frac_net']:+.2f} top%={100*m.get('top_share',np.nan):.0f}")


def main() -> None:
    files = sorted(SCRATCH.glob("*.json"))
    all_trades: list[dict] = []
    n_sym = n_used = 0
    for f in files:
        sym = f.stem
        if sym in EXCLUDE:
            continue
        d = load_panel_symbol(f)
        n_sym += 1
        if d is None or len(d) < wst.RANGE_LOOKBACK + wst.ATR_N + 10:
            continue
        trs = run_symbol(sym, d)
        if trs:
            n_used += 1
            all_trades.extend(trs)
    print(f"[panel] {n_sym} symbols scanned, {n_used} produced trades, "
          f"{len(all_trades)} raw trades (all families/sides)")

    prim = [t for t in all_trades if t["fam"] in ("S1_spring", "S2_sos") and t["dir"] == 1]
    print(f"[primary] longs-only S1+S2 raw n={len(prim)}")

    for liq, tag in ((LIQ_PRIMARY, "$1M PRIMARY"), (LIQ_ROBUST, "$5M robust")):
        sel = [t for t in prim if np.isfinite(t["liq30"]) and t["liq30"] >= liq]
        print(f"\n===== liquidity guard {tag}: n={len(sel)} =====")
        for cell in ("A", "B1", "B2"):
            show(f"cell {cell} (S1+S2)", [t for t in sel if t["cell"] == cell])
        B = [t for t in sel if t["cell"] in ("B1", "B2")]
        show("CELL B pooled (DECISIVE)", B)
        for fam in ("S1_spring", "S2_sos"):
            show(f"  B :: {fam}", [t for t in B if t["fam"] == fam])
            show(f"  A :: {fam}", [t for t in sel if t["cell"] == "A" and t["fam"] == fam])
        # leave-top-coin-out on cell B
        if B:
            bysym: dict[str, float] = {}
            for t in B:
                bysym[t["sym"]] = bysym.get(t["sym"], 0.0) + t["frac_net"]
            top = max(bysym, key=bysym.get)
            show(f"  B minus top coin ({top})", [t for t in B if t["sym"] != top])
        # cohort thirds by entry year
        if B:
            yrs = sorted({t["year"] for t in B})
            for third in np.array_split(np.array(yrs), 3):
                if len(third):
                    lab = f"  B years {third[0]}-{third[-1]}"
                    show(lab, [t for t in B if third[0] <= t["year"] <= third[-1]])
        # context only (not verdict): shorts + cell A share of P&L
        sh = [t for t in all_trades if t["dir"] == -1
              and np.isfinite(t["liq30"]) and t["liq30"] >= liq]
        show("  [context] shorts (excluded)", sh)

    df = pd.DataFrame(prim)
    df.to_csv(OUT / "per_event_primary.csv", index=False)
    print(f"\n[write] {OUT/'per_event_primary.csv'} rows={len(df)}")


if __name__ == "__main__":
    main()
