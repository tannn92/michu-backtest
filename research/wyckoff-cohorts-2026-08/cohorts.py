"""WYCKOFF-COHORTS-2026-08 — cohort-extension of the PARKED wyckoff-pristine item.

See PREREG.txt (frozen BEFORE this file produced a number). This script is a
COHORT-EXTENSION, not a redesign: the S2-SOS-long definition, all detector
constants and the 6.5bps/side taker accounting are INHERITED VERBATIM by importing
  research/wyckoff_swing_test.py                        (detector, frozen 2026-07-02)
  research/opus5-sweep-2026-08/wyckoff-pristine/pristine_test.py
      (load_panel_symbol / run_symbol / cell assignment / liquidity guard, frozen 2026-08-26)
Zero parameter of either file is touched.

Cohorts (PREREG §3):
  C0  old published cohort, RE-DERIVED from wyckoff-pristine/per_event_primary.csv
  C1  Binance 684-panel, coins whose first REAL bar >= 2024-01-01 and >= 180 bars
  C2  HL-native panel (176 coins), coins with >= 180 bars (BTC/ETH excluded)

Verdict unit (PREREG §7): S2_sos dir=+1, cell B (=B1+B2, the flat/empty-seat state),
$1M liquidity guard, NET.

Run ONCE:
  PYTHONPATH=. .venv/bin/python research/wyckoff-cohorts-2026-08/cohorts.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent

BINANCE_KLINES = ROOT / "research/opus5-sweep-2026-08/listing-drift/scratch/klines_1d"
HL_KLINES = ROOT / "research/hl-native-panel-2026-08/scratch/hl_klines_1d"
C0_EVENTS = ROOT / "research/opus5-sweep-2026-08/wyckoff-pristine/per_event_primary.csv"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# frozen detector + frozen pristine harness, imported (never edited)
wst = _load_module("wst", ROOT / "research/wyckoff_swing_test.py")
pt = _load_module("pristine_test",
                  ROOT / "research/opus5-sweep-2026-08/wyckoff-pristine/pristine_test.py")
sys.path.insert(0, str(ROOT / "research/alpha-lab"))
import alpha_lib as AL  # noqa: E402  (phase-lens helpers, PREREG §6)

LIQ_LEGS = ((1_000_000.0, "$1M PRIMARY"), (5_000_000.0, "$5M robust"), (0.0, "no-guard context"))
MIN_BARS = 180
C1_FIRST_BAR_MIN = pd.Timestamp("2024-01-01")


# ---------------------------------------------------------------- loaders
def load_hl_symbol(path: Path) -> pd.DataFrame | None:
    """HL candle rows [ts,o,h,l,c,base_vol,qv]; qv = base_vol*close (declared proxy).

    Fetch already dropped n=0 fake candles (hl-native-panel PREREG §A) and the panel
    contains zero zero-volume rows, so day-0 = first row. Output frame is shaped
    exactly like pristine_test.load_panel_symbol so run_symbol() is reused verbatim.
    """
    rows = json.load(open(path))
    if not rows:
        return None
    df = pd.DataFrame(rows, columns=["ts", "open", "high", "low", "close", "volume", "quote_vol"])
    for c in ("open", "high", "low", "close", "volume", "quote_vol"):
        df[c] = df[c].astype(float)
    df = df[df["volume"] > 0]
    if df.empty:
        return None
    df["date"] = pd.to_datetime(df["ts"], unit="ms")
    return df.set_index("date")[["open", "high", "low", "close", "volume", "quote_vol"]]


def build_cohort_c1() -> list[dict]:
    """Binance 684-panel: first real bar >= 2024-01-01 AND >= 180 real bars."""
    trades, scanned, member, traded = [], 0, 0, 0
    for f in sorted(BINANCE_KLINES.glob("*.json")):
        sym = f.stem
        if sym in pt.EXCLUDE:
            continue
        scanned += 1
        d = pt.load_panel_symbol(f)
        if d is None or len(d) < MIN_BARS or d.index[0] < C1_FIRST_BAR_MIN:
            continue
        member += 1
        trs = pt.run_symbol(sym, d)
        if trs:
            traded += 1
            trades.extend(trs)
    print(f"[C1 cohort] {scanned} symbols scanned, {member} qualify "
          f"(first bar >= {C1_FIRST_BAR_MIN.date()} and >= {MIN_BARS} bars), "
          f"{traded} produced trades, {len(trades)} raw trades (all families/sides)")
    return trades


def build_cohort_c2() -> list[dict]:
    """HL-native panel: >= 180 bars, BTC/ETH excluded."""
    trades, scanned, member, traded = [], 0, 0, 0
    for f in sorted(HL_KLINES.glob("*.json")):
        sym = f.stem
        if sym in {"BTC", "ETH"}:
            continue
        scanned += 1
        d = load_hl_symbol(f)
        if d is None or len(d) < MIN_BARS:
            continue
        member += 1
        trs = pt.run_symbol(sym, d)
        if trs:
            traded += 1
            trades.extend(trs)
    print(f"[C2 cohort] {scanned} symbols scanned, {member} qualify (>= {MIN_BARS} bars), "
          f"{traded} produced trades, {len(trades)} raw trades (all families/sides)")
    return trades


def load_cohort_c0() -> list[dict]:
    """C0 = published wyckoff-pristine primary events, re-derived (not re-run)."""
    df = pd.read_csv(C0_EVENTS, parse_dates=["entry_date"])
    recs = df.to_dict("records")
    print(f"[C0 cohort] re-derived from {C0_EVENTS.name}: {len(recs)} primary long events "
          f"(682 Binance perps, published 2026-08-26)")
    return recs


# ---------------------------------------------------------------- metrics (PREREG §6)
def metrics(trades: list[dict]) -> dict:
    if not trades:
        return dict(n=0)
    rn = np.array([t["R_net"] for t in trades], dtype=float)
    rg = np.array([t["R_gross"] for t in trades], dtype=float)
    fn = np.array([t["frac_net"] for t in trades], dtype=float)
    fg = np.array([t["frac_gross"] for t in trades], dtype=float)

    def pf(x):
        neg = -x[x < 0].sum()
        return float(x[x > 0].sum() / neg) if neg > 0 else float("inf")

    dts = pd.to_datetime([t["entry_date"] for t in trades])
    span = max((dts.max() - dts.min()).days / 365.25, 0.5)
    sh_tr = float(rn.mean() / rn.std(ddof=1)) if len(rn) > 1 and rn.std(ddof=1) > 0 else np.nan
    sh_an = sh_tr * np.sqrt(len(rn) / span) if np.isfinite(sh_tr) else np.nan
    # PF in R UNITS — inherited verbatim from pristine_test.agg (PREREG §1 dominates the
    # frac-unit parenthetical of §6; the pre-declared C0 reproduction check enforces this).
    # pf_frac_* is the money-weighted variant (wyckoff_swing_test.agg convention), reported
    # in results.csv only, never used by the judgment rule.
    return dict(n=len(trades), win=float((rn > 0).mean()),
                pf_gross=pf(rg), pf_net=pf(rn),
                pf_frac_gross=pf(fg), pf_frac_net=pf(fn),
                expR_gross=float(rg.mean()), expR_net=float(rn.mean()),
                medR_net=float(np.median(rn)), sum_frac_net=float(fn.sum()),
                top_share=float(np.max(fn) / fn.sum()) if fn.sum() > 0 else np.nan,
                sharpe_trade=sh_tr, sharpe_ann=float(sh_an) if np.isfinite(sh_an) else np.nan,
                years_span=float(span),
                first=str(dts.min().date()), last=str(dts.max().date()))


def line(label: str, trades: list[dict]) -> dict:
    m = metrics(trades)
    if m["n"] == 0:
        print(f"    {label:32s} n=0")
        return m
    print(f"    {label:32s} n={m['n']:4d} win={m['win']:.2f} PFg={m['pf_gross']:5.2f} "
          f"PFn={m['pf_net']:5.2f} expRg={m['expR_gross']:+.3f} expRn={m['expR_net']:+.3f} "
          f"medRn={m['medR_net']:+.3f} sumfrac={m['sum_frac_net']:+7.2f} "
          f"top%={100*m['top_share'] if np.isfinite(m['top_share']) else float('nan'):4.0f} "
          f"ShT={m['sharpe_trade']:+.3f} ShA={m['sharpe_ann']:+.2f}")
    return m


# ---------------------------------------------------------------- phase lens (PREREG §6)
def phase_labels() -> tuple[pd.Series, pd.Series]:
    """halving_band + btc_state (market regime) from the Binance panel's BTCUSDT close."""
    rows = json.load(open(BINANCE_KLINES / "BTCUSDT.json"))
    a = np.array(rows, dtype=float)
    m = (a[:, 5] > 0) & (a[:, 7] > 0)
    btc = pd.Series(a[m, 4], index=pd.to_datetime(a[m, 0], unit="ms")).sort_index()
    return AL.halving_band(btc.index), AL.btc_state(btc)


def phase_breakdown(label: str, trades: list[dict], band: pd.Series, state: pd.Series) -> None:
    if not trades:
        return
    dts = pd.to_datetime([t["entry_date"] for t in trades])
    b = band.reindex(dts, method="ffill").to_numpy()
    s = state.reindex(dts, method="ffill").to_numpy()
    print(f"    -- phase-breakdown [{label}] halving_band x btc_state --")
    for key, vals in (("halving_band", b), ("btc_state", s)):
        buckets: dict[str, list[dict]] = {}
        for t, v in zip(trades, vals):
            buckets.setdefault(str(v), []).append(t)
        for k in sorted(buckets):
            m = metrics(buckets[k])
            print(f"       {key}={k:14s} n={m['n']:4d} PFg={m['pf_gross']:5.2f} "
                  f"PFn={m['pf_net']:5.2f} expRn={m['expR_net']:+.3f} "
                  f"ShA={m['sharpe_ann']:+.2f}")


# ---------------------------------------------------------------- run
def cohort_report(cohort: str, prim: list[dict], band, state, rows: list[dict]) -> dict:
    """Full inherited report table for one cohort. Returns the DECISIVE cell-B S2 metrics."""
    decisive: dict = {}
    for liq, tag in LIQ_LEGS:
        sel = [t for t in prim if np.isfinite(t["liq30"]) and t["liq30"] >= liq]
        print(f"\n  ===== {cohort} :: liquidity guard {tag}: n={len(sel)} =====")
        cells = {"A": [t for t in sel if t["cell"] == "A"],
                 "B1": [t for t in sel if t["cell"] == "B1"],
                 "B2": [t for t in sel if t["cell"] == "B2"]}
        cells["B"] = cells["B1"] + cells["B2"]
        for cname in ("A", "B1", "B2", "B"):
            for fam, flab in (("S1_spring", "S1_spring"), ("S2_sos", "S2_sos"), (None, "S1+S2 pool")):
                sub = [t for t in cells[cname] if fam is None or t["fam"] == fam]
                m = line(f"cell {cname:2s} :: {flab}", sub)
                if m["n"]:
                    rows.append(dict(cohort=cohort, guard=tag, cell=cname, family=flab,
                                     decisive=int(cname == "B" and flab == "S2_sos"
                                                  and tag == "$1M PRIMARY"), **m))
                if cname == "B" and fam == "S2_sos" and tag == "$1M PRIMARY":
                    decisive = m
        # --- inherited diagnostics on the decisive cell family (cell B, S2 long) ---
        b2s = [t for t in cells["B"] if t["fam"] == "S2_sos"]
        if b2s:
            bysym: dict[str, float] = {}
            for t in b2s:
                bysym[t["sym"]] = bysym.get(t["sym"], 0.0) + t["frac_net"]
            top = max(bysym, key=bysym.get)
            line(f"  B/S2 minus top coin ({top})", [t for t in b2s if t["sym"] != top])
            yrs = sorted({pd.Timestamp(t["entry_date"]).year for t in b2s})
            for third in np.array_split(np.array(yrs), 3):
                if len(third):
                    sub = [t for t in b2s
                           if third[0] <= pd.Timestamp(t["entry_date"]).year <= third[-1]]
                    line(f"  B/S2 years {third[0]}-{third[-1]}", sub)
        if tag == "$1M PRIMARY":
            phase_breakdown(f"{cohort} cell B :: S2_sos", b2s, band, state)
            phase_breakdown(f"{cohort} cell A :: S2_sos",
                            [t for t in cells["A"] if t["fam"] == "S2_sos"], band, state)
    return decisive


def classify(m: dict) -> str:
    """PREREG §7 cohort classification."""
    if not m or m.get("n", 0) < 30:
        return "NO-EVIDENCE"
    return "POSITIVE" if (m["expR_net"] > 0 and m["pf_gross"] > 1) else "NEGATIVE"


def main() -> None:
    print("=" * 100)
    print("WYCKOFF-COHORTS-2026-08 — inherited frozen daily S2-SOS-long on 2 new cohorts")
    print("detector: research/wyckoff_swing_test.py (zero edits) | fees 6.5bps/side TAKER both sides")
    print("verdict unit: S2_sos dir=+1, cell B (flat state), $1M guard, NET  [PREREG §7]")
    print("=" * 100)

    band, state = phase_labels()
    rows: list[dict] = []
    dec: dict[str, dict] = {}

    # ---- C0 (re-derivation of the published cohort; abort-check vs out_run1.txt) ----
    print("\n" + "#" * 100 + "\n# C0 — OLD PUBLISHED COHORT (682 Binance perps, re-derived)\n" + "#" * 100)
    c0 = load_cohort_c0()
    dec["C0"] = cohort_report("C0", c0, band, state, rows)
    ok = (dec["C0"].get("n") == 150
          and abs(dec["C0"].get("pf_net", 0) - 1.84) < 0.01
          and abs(dec["C0"].get("expR_net", 0) - 0.545) < 0.001)
    print(f"\n  [C0 REPRODUCTION CHECK vs published out_run1.txt (n=150, PFn 1.84, expRn +0.545)]"
          f" -> {'MATCH' if ok else 'MISMATCH — CAMPAIGN ABORTS'}")
    if not ok:
        print("  ABORT: C0 re-derivation does not reproduce the published figure.")
        return

    # ---- C1 ----
    print("\n" + "#" * 100 + "\n# C1 — BINANCE 2024+ PRISTINE LISTINGS (>=180 bars)\n" + "#" * 100)
    c1_all = build_cohort_c1()
    c1 = [t for t in c1_all if t["fam"] in ("S1_spring", "S2_sos") and t["dir"] == 1]
    print(f"[C1 primary] longs-only S1+S2 raw n={len(c1)}")
    # PREREG §3 nested-cohort reproduction test: every C1 event must exist in C0's file
    c0key = {(t["sym"], str(pd.Timestamp(t["entry_date"]).date()), t["fam"],
              round(float(t["R_net"]), 6)) for t in c0}
    miss = [t for t in c1 if (t["sym"], str(pd.Timestamp(t["entry_date"]).date()), t["fam"],
                              round(float(t["R_net"]), 6)) not in c0key]
    print(f"[C1 nested-cohort check] events not found verbatim in C0 event file: {len(miss)}/{len(c1)}")
    dec["C1"] = cohort_report("C1", c1, band, state, rows)

    # ---- C2 ----
    print("\n" + "#" * 100 + "\n# C2 — HL-NATIVE PANEL (>=180 bars, BTC/ETH excluded)\n" + "#" * 100)
    c2_all = build_cohort_c2()
    c2 = [t for t in c2_all if t["fam"] in ("S1_spring", "S2_sos") and t["dir"] == 1]
    print(f"[C2 primary] longs-only S1+S2 raw n={len(c2)}")
    dec["C2"] = cohort_report("C2", c2, band, state, rows)

    # ---- frozen judgment (PREREG §7) ----
    print("\n" + "=" * 100)
    print("FROZEN JUDGMENT RULE (PREREG §7) — unit: S2_sos long, cell B, $1M guard, NET")
    print("=" * 100)
    cls = {k: classify(v) for k, v in dec.items()}
    for k in ("C0", "C1", "C2"):
        m = dec[k]
        if m.get("n"):
            print(f"  {k}: n={m['n']:4d} expRn={m['expR_net']:+.3f} PFg={m['pf_gross']:.2f} "
                  f"PFn={m['pf_net']:.2f} ShA={m['sharpe_ann']:+.2f} -> {cls[k]}")
        else:
            print(f"  {k}: n=0 -> {cls[k]}")
    stability = sum(1 for k in ("C0", "C1", "C2") if cls[k] == "POSITIVE")
    both_new_neg = cls["C1"] == "NEGATIVE" and cls["C2"] == "NEGATIVE"
    verdict = "PROMISING" if stability >= 2 else ("KILL" if both_new_neg else "STILL-PARKED")
    print(f"\n  cohort-stability count = {stability}/3  (positive: "
          f"{[k for k in ('C0','C1','C2') if cls[k]=='POSITIVE']})")
    print(f"  both new cohorts NEGATIVE = {both_new_neg}")
    print(f"  VERDICT = {verdict}")

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "results.csv", index=False)
    print(f"\n[write] {OUT/'results.csv'} rows={len(df)}")
    pd.DataFrame([t for t in c1 + c2]).to_csv(OUT / "per_event_new_cohorts.csv", index=False)
    print(f"[write] {OUT/'per_event_new_cohorts.csv'} rows={len(c1)+len(c2)}")


if __name__ == "__main__":
    main()
