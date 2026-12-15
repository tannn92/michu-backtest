"""altseason-lens — implements PREREG.txt EXACTLY (frozen 2026-08-30, before any number).

QUESTION: is the regime M7 (HL mom14_h5) and M8 (HL upfrac20_h5) load on identifiable
a-priori as ALT-SEASON (alts outperforming BTC)?

DIAGNOSTIC campaign. Ceiling = a PHASE-LOCAL (FORWARD-ONLY) LENS-NOTE on an existing
monitor. No new candidate, no franchise-overlay claim, no config change.

Frozen design (PREREG §5-§8):
  series (CLOSED, 5) : P1 M7 book, P2 M8 book, P3 mom14 Binance top-50 h5,
                       P4 REF mom7 Binance h1, P5 BTC SMA200 long/flat franchise proxy
  states (a-priori,2): ST1 ETHBTC vs its SMA100 (alt-on/alt-off)
                       ST2 share of PIT top-50 with 20d ret > BTC 20d ret, cut at 0.5
  PIT                : state on close of day t -> pnl of day t+1 (ffill<=5d, then shift 1)
  looks              : 5 x 2 x 2 = 20 conditional looks, CLOSED
  echo test FIRST    : agreement(state, franchise long/flat) > 0.7 => ECHO, stop interpreting
  LENS-NOTE gate     : |D| >= 0.8  AND  consistency == 1.0 with n_epi30 >= 2
                       AND agreement <= 0.7   (all three, P1/P2 only)

Run: PYTHONPATH=. .venv/bin/python research/altseason-lens-2026-08/lens.py
"""
from __future__ import annotations

import importlib.util
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
COST = 6.5e-4
HL_START = "2023-05-01"          # PREREG §5.1: M7/M8 campaign FULL window start
ALT_SIDE = {"ST1_ethbtc_trend": "alt-on", "ST2_alt_breadth": "alts-leading"}
BTC_SIDE = {"ST1_ethbtc_trend": "alt-off", "ST2_alt_breadth": "btc-leading"}
MIN_CELL_DAYS = 60               # PREREG §7.1
MIN_EPI_DAYS = 30                # PREREG §7.1
GATE_D = 0.8                     # PREREG §7.3 L1
GATE_AGREE = 0.7                 # PREREG §7.3 L3


def load_module(name: str, path: str):
    """Import a campaign harness by file path (two files are both named harness.py)."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def sharpe(p: pd.Series) -> float:
    q = p.dropna()
    if len(q) < 2 or q.std() == 0:
        return float("nan")
    return float(q.mean() / q.std() * np.sqrt(365))


def ann(p: pd.Series) -> float:
    q = p.dropna()
    if len(q) == 0:
        return float("nan")
    return float((1 + q).prod() ** (365 / len(q)) - 1)


def trim_leading(p: pd.Series) -> pd.Series:
    """PREREG §5.1 'first day the pnl is defined' = first non-zero, non-NaN day."""
    nz = p.notna() & p.ne(0)
    return p.loc[nz.idxmax():] if bool(nz.any()) else p


def apply_state(state: pd.Series, index: pd.Index) -> pd.Series:
    """PREREG §5.3: ffill(limit=5) -> shift(1) -> reindex, NO fill past panel end."""
    return state.ffill(limit=5).shift(1).reindex(index)


# ---------------------------------------------------------------- episodes
def episodes(pnl: pd.Series, st: pd.Series, side: str):
    """Contiguous runs of `side` on the aligned (pnl, state) frame.

    Returns (list of Sharpe for episodes with >= 30 days, n_short_episodes).
    """
    df = pd.concat({"pnl": pnl, "st": st}, axis=1).dropna()
    if df.empty:
        return [], 0
    grp = (df["st"] != df["st"].shift()).cumsum()
    long_sh, n_short = [], 0
    for _, g in df.groupby(grp):
        if g["st"].iloc[0] != side:
            continue
        if len(g) < MIN_EPI_DAYS:
            n_short += 1
            continue
        long_sh.append(round(sharpe(g["pnl"]), 2))
    return long_sh, n_short


def cell(pnl: pd.Series, st: pd.Series, side: str) -> dict:
    df = pd.concat({"pnl": pnl, "st": st}, axis=1).dropna()
    p = df.loc[df["st"] == side, "pnl"]
    epi, n_short = episodes(pnl, st, side)
    return dict(n_days=len(p), sharpe=sharpe(p), ann=ann(p),
                n_epi30=len(epi), n_epi_short=n_short, epi=epi)


# ---------------------------------------------------------------- main
def main():
    print("=== ALTSEASON-LENS (PREREG frozen 2026-08-30) — DIAGNOSTIC, ceiling = LENS-NOTE ===")
    print("20 conditional looks (5 series x 2 states x 2 sides), CLOSED. TEST runs once.\n")

    hx = load_module("hx_harness", "research/hl-xsmom-2026-08/harness.py")
    hu = load_module("hu_harness", "research/hl-universe-factors-2026-08/harness.py")

    # ---------------- STEP 1: panels
    print("--- STEP 1: panels")
    panel_bn = al.load_panel()
    close_bn = panel_bn["close"]
    print(f"binance: {close_bn.shape[1]} syms x {close_bn.shape[0]} days "
          f"({close_bn.index[0].date()} -> {close_bn.index[-1].date()})")

    panel_hx = hx.load_hl_panel()          # close+qvol (M7 loader, verbatim)
    panel_hu = hu.load_hl_panel()          # ohlc+qvol  (M8 loader, verbatim)
    close_hl = panel_hu["close"]
    print(f"HL     : {close_hl.shape[1]} coins x {close_hl.shape[0]} days "
          f"({close_hl.index[0].date()} -> {close_hl.index[-1].date()})")

    # ---------------- STEP 2: the five series (PREREG §5.1)
    print("\n--- STEP 2: series (net pnl)")

    # P1 = M7 book (hl-xsmom local build_base + funding-aware book, hold 5, direction +)
    base_hx = hx.build_base(panel_hx, 30)
    fund_hx = hx.load_fund_daily(list(panel_hx["close"].columns))
    sig_m7 = panel_hx["close"].pct_change(14, fill_method=None)
    p1_raw, _, _, _ = hx.book_returns(sig_m7, base_hx, fund_hx, hold=5)
    P1 = p1_raw.loc[HL_START:].dropna()

    # P2 = M8 book (alpha_lib build_base top-30 + funding-aware book, hold 5, direction +)
    base_hu = hu.make_base(panel_hu, 30)
    f_sum, _ = hu.load_hl_funding_daily(list(close_hl.columns))
    f_sum = f_sum.reindex(index=base_hu.ret.index, columns=close_hl.columns)
    upfrac20 = hu.per_coin(base_hu.ret,
                           lambda s: (s > 0).astype(float).rolling(20, min_periods=20).mean())
    p2_raw, _, _, _ = hu.book_returns(upfrac20, base_hu, f_sum, hold=5)
    P2 = p2_raw.loc[HL_START:].dropna()

    # P3 = mom14 Binance top-50 hold 5 (alpha_lib canonical) ; P4 = REF mom7 hold 1
    base_bn = al.build_base(panel_bn, top_n=50)
    p3_raw, _ = al.ls_returns(close_bn.pct_change(14, fill_method=None), base_bn, hold=5)
    P3 = trim_leading(p3_raw).dropna()
    P4 = trim_leading(base_bn.mom_pnl).dropna()

    # P5 = franchise proxy: BTC SMA200 long/flat (macro-conditioning definition)
    btc = close_bn["BTCUSDT"]
    sma200 = btc.rolling(200, min_periods=200).mean()
    s_fr = (btc > sma200).astype(float).where(sma200.notna())
    pos_fr = s_fr.shift(1)
    ret_btc = btc.pct_change(fill_method=None)
    p5_raw = pos_fr * ret_btc - COST * (pos_fr - pos_fr.shift(1)).abs()
    P5 = p5_raw.dropna()

    SERIES = {"P1_M7_mom14_h5_HL": P1, "P2_M8_upfrac20_h5_HL": P2,
              "P3_mom14_h5_BN50": P3, "P4_REF_mom7_BN50": P4,
              "P5_franchise_BTC_SMA200": P5}
    for k, v in SERIES.items():
        print(f"  {k:26s} n={len(v):5d}  {v.index[0].date()} -> {v.index[-1].date()}  "
              f"uncond Sharpe {sharpe(v):+.3f}  ann {ann(v):+.2%}")

    # ---- SANITY ANCHORS (declared; re-execution of published numbers, not looks)
    a1, a2 = sharpe(P1), sharpe(P2)
    ok1, ok2 = abs(a1 - 1.205) <= 0.02, abs(a2 - 1.519) <= 0.02
    print(f"\n  ANCHOR P1 vs hl-xsmom L2_mom14_h5+ sh_full +1.205 : {a1:+.3f} "
          f"-> {'OK' if ok1 else 'MISMATCH'}")
    print(f"  ANCHOR P2 vs hl-universe G3_upfrac20 h5+ full +1.519: {a2:+.3f} "
          f"-> {'OK' if ok2 else 'MISMATCH'}")
    if not (ok1 and ok2):
        print("\n!! BLOCKED-RECONSTRUCTION (PREREG §5.1): anchors failed. "
              "Nothing below may be interpreted.")
        return

    # declared diagnostic: corr(M7, M8) — debt registered in FORWARD-MONITORS.md M8
    both = pd.concat({"m7": P1, "m8": P2}, axis=1).dropna()
    print(f"  DIAG corr(M7,M8) daily net pnl, common n={len(both)}: "
          f"{both['m7'].corr(both['m8']):+.3f}")

    # ---------------- STEP 3: the two states (PREREG §5.2)
    print("\n--- STEP 3: states")
    ratio = (close_bn["ETHUSDT"] / close_bn["BTCUSDT"])
    sma100 = ratio.rolling(100, min_periods=100).mean()
    st1 = pd.Series(pd.NA, index=ratio.index, dtype="object")
    st1[(ratio > sma100)] = "alt-on"
    st1[(ratio <= sma100)] = "alt-off"           # ties -> alt-off (PREREG §5.2)
    print(f"  ST1 ETHBTC vs SMA100: defined {st1.dropna().index[0].date()} -> "
          f"{st1.dropna().index[-1].date()}, n={st1.notna().sum()}, "
          f"alt-on share {float((st1 == 'alt-on').sum()) / max(st1.notna().sum(), 1):.3f}")

    r20 = close_bn.pct_change(20, fill_method=None)
    btc20 = r20["BTCUSDT"]
    pool = base_bn.member.copy()
    pool["BTCUSDT"] = False                      # a coin cannot beat itself
    pool = pool & r20.notna()
    beats = (r20.gt(btc20, axis=0) & pool).sum(axis=1)
    npool = pool.sum(axis=1)
    breadth = (beats / npool).where(npool >= 20)
    st2 = pd.Series(pd.NA, index=breadth.index, dtype="object")
    st2[breadth > 0.5] = "alts-leading"
    st2[breadth <= 0.5] = "btc-leading"          # exactly 0.5 -> btc-leading
    print(f"  ST2 alt-breadth      : defined {st2.dropna().index[0].date()} -> "
          f"{st2.dropna().index[-1].date()}, n={st2.notna().sum()}, "
          f"alts-leading share {float((st2 == 'alts-leading').sum()) / max(st2.notna().sum(), 1):.3f}"
          f"; pool/day median {float(npool[npool > 0].median()):.0f}")
    STATES = {"ST1_ethbtc_trend": st1, "ST2_alt_breadth": st2}

    rows = []

    # ---------------- STEP 4: ECHO TEST — REPORTED FIRST (PREREG §6)
    print("\n" + "=" * 78)
    print("=== [1] ECHO TEST FIRST (PREREG §6): agreement(state, franchise long/flat) ===")
    print("=" * 78)
    agree = {}
    for sname, s in STATES.items():
        sa = apply_state(s, pos_fr.index)
        for wname, lo in (("FULL", None), ("HL", HL_START)):
            df = pd.concat({"st": sa, "pos": pos_fr}, axis=1).dropna()
            if lo:
                df = df.loc[lo:]
            a = float((((df["st"] == ALT_SIDE[sname]) & (df["pos"] == 1))
                       | ((df["st"] == BTC_SIDE[sname]) & (df["pos"] == 0))).mean())
            agree[(sname, wname)] = a
            print(f"  agreement({sname:18s}, franchise) [{wname:4s} n={len(df):4d}] = {a:.3f}"
                  f"   -> {'ECHO (>0.7)' if a > GATE_AGREE else 'not an echo (<=0.7)'}")
            rows.append(dict(row_type="AGREEMENT", series="P5_franchise_BTC_SMA200",
                             state=sname, side=wname, n_days=len(df),
                             sharpe=round(a, 3), verdict=(
                                 "ECHO" if a > GATE_AGREE else "NOT-ECHO")))

    print("\n  redundancy detail (frac of days franchise is LONG, by state side):")
    print(f"  {'state':20s} {'side':14s} {'n':>6s} {'frac-long':>10s} {'episodes>=30d':>14s}")
    for sname, s in STATES.items():
        sa = apply_state(s, pos_fr.index)
        df = pd.concat({"st": sa, "pos": pos_fr}, axis=1).dropna()
        for side in (ALT_SIDE[sname], BTC_SIDE[sname]):
            m = df["st"] == side
            epi, nsh = episodes(df["pos"], df["st"], side)
            print(f"  {sname:20s} {side:14s} {int(m.sum()):6d} "
                  f"{df.loc[m, 'pos'].mean():10.3f} {len(epi):14d}")

    sa1, sa2 = apply_state(st1, close_bn.index), apply_state(st2, close_bn.index)
    dd = pd.concat({"a": sa1, "b": sa2}, axis=1).dropna()
    ss = float((((dd["a"] == "alt-on") & (dd["b"] == "alts-leading"))
                | ((dd["a"] == "alt-off") & (dd["b"] == "btc-leading"))).mean())
    print(f"\n  DIAG state-vs-state agreement(ST1, ST2) [n={len(dd)}] = {ss:.3f}")

    hb = al.halving_band(close_bn.index)
    print("  DIAG halving-band composition of each state side (share of that side's days):")
    for sname, s in STATES.items():
        sa = apply_state(s, close_bn.index)
        d = pd.concat({"st": sa, "hb": hb}, axis=1).dropna()
        for side in (ALT_SIDE[sname], BTC_SIDE[sname]):
            comp = d.loc[d["st"] == side, "hb"].value_counts(normalize=True)
            print(f"    {sname:20s} {side:14s} " +
                  "  ".join(f"{k}:{v:.2f}" for k, v in comp.sort_index().items()))

    # ---------------- STEP 5: the 20 conditional looks (PREREG §7)
    print("\n" + "=" * 78)
    print("=== [2] THE 20 CONDITIONAL LOOKS (5 series x 2 states x 2 sides) ===")
    print("=" * 78)
    print(f"  {'series':26s} {'state':18s} {'side':14s} {'n':>5s} {'Sharpe':>8s} "
          f"{'ann':>8s} {'ep>=30':>7s} {'ep<30':>6s}  episode Sharpes")
    summary = []
    for pname, pnl in SERIES.items():
        for sname, s in STATES.items():
            sa = apply_state(s, pnl.index)
            cells = {}
            for side in (ALT_SIDE[sname], BTC_SIDE[sname]):
                c = cell(pnl, sa, side)
                cells[side] = c
                flag = " INSUFFICIENT-N" if (c["n_days"] < MIN_CELL_DAYS
                                             or not np.isfinite(c["sharpe"])) else ""
                print(f"  {pname:26s} {sname:18s} {side:14s} {c['n_days']:5d} "
                      f"{c['sharpe']:+8.3f} {c['ann']:+8.2%} {c['n_epi30']:7d} "
                      f"{c['n_epi_short']:6d}  {c['epi']}{flag}")
                rows.append(dict(row_type="CELL", series=pname, state=sname, side=side,
                                 n_days=c["n_days"], sharpe=round(c["sharpe"], 3),
                                 ann=round(c["ann"], 4), n_epi30=c["n_epi30"],
                                 n_epi_short=c["n_epi_short"],
                                 epi_sharpes=";".join(str(x) for x in c["epi"]),
                                 verdict="INSUFFICIENT-N" if flag else ""))
            ca, cb = cells[ALT_SIDE[sname]], cells[BTC_SIDE[sname]]
            D = ca["sharpe"] - cb["sharpe"]
            fav = ALT_SIDE[sname] if ca["sharpe"] >= cb["sharpe"] else BTC_SIDE[sname]
            cf = cells[fav]
            cons = (float(np.mean([np.sign(x) == np.sign(cf["sharpe"]) for x in cf["epi"]]))
                    if cf["n_epi30"] > 0 else float("nan"))
            summary.append(dict(series=pname, state=sname, D=D, fav=fav,
                                fav_sharpe=cf["sharpe"], n_epi30=cf["n_epi30"],
                                n_epi_short=cf["n_epi_short"], cons=cons,
                                epi=cf["epi"],
                                insuff=(ca["n_days"] < MIN_CELL_DAYS
                                        or cb["n_days"] < MIN_CELL_DAYS)))

    # ---------------- STEP 6: episode consistency + LENS-NOTE gate (PREREG §7.3)
    print("\n" + "=" * 78)
    print("=== [3] EPISODE CONSISTENCY + [4] LENS-NOTE GATE ===")
    print("=" * 78)
    print(f"  {'series':26s} {'state':18s} {'D':>7s} {'favourable':14s} {'Sh':>7s} "
          f"{'ep>=30':>7s} {'cons':>5s} {'agree':>6s}  verdict")
    for r in summary:
        win = "HL" if r["series"].endswith("_HL") else "FULL"
        a = agree[(r["state"], win)]
        L1 = abs(r["D"]) >= GATE_D
        L2 = (r["n_epi30"] >= 2) and (r["cons"] == 1.0)
        L3 = a <= GATE_AGREE
        eligible = r["series"].startswith(("P1_", "P2_"))
        if r["insuff"]:
            v = "INSUFFICIENT-N"
        elif not L1:
            v = "NULL"
        elif not L3:
            v = "ECHO"
        elif not L2:
            v = "INSUFFICIENT-EPISODES"
        else:
            v = "LENS-NOTE" if eligible else "(control: no note possible)"
        if eligible is False and v == "LENS-NOTE":
            v = "(control)"
        cons_txt = ("%.2f" % r["cons"]) if r["cons"] == r["cons"] else "na"
        gates = ("[L1 %s | L2 %s | L3 %s]"
                 % ("P" if L1 else "F", "P" if L2 else "F", "P" if L3 else "F"))
        print(f"  {r['series']:26s} {r['state']:18s} {r['D']:+7.3f} {r['fav']:14s} "
              f"{r['fav_sharpe']:+7.3f} {r['n_epi30']:7d} {cons_txt:>5s} "
              f"{a:6.3f}  {v}   {gates}")
        rows.append(dict(row_type="SUMMARY", series=r["series"], state=r["state"],
                         side=r["fav"], n_days=np.nan, sharpe=round(r["fav_sharpe"], 3),
                         D=round(r["D"], 3), n_epi30=r["n_epi30"],
                         n_epi_short=r["n_epi_short"],
                         consistency=(round(r["cons"], 3) if r["cons"] == r["cons"] else np.nan),
                         agreement=round(a, 3),
                         L1=int(L1), L2=int(L2), L3=int(L3),
                         epi_sharpes=";".join(str(x) for x in r["epi"]), verdict=v))

    notes = [r for r in rows if r.get("verdict") == "LENS-NOTE"]
    print(f"\n==> LENS-NOTES attaching to M7/M8: {len(notes)}"
          + ("" if notes else "  (none — no monitor text is proposed)"))
    for n in notes:
        print(f"    {n['series']} x {n['state']}: favourable {n['side']} "
              f"Sh {n['sharpe']:+.2f}, D {n['D']:+.2f}, agree {n['agreement']:.3f}")

    # halving-band split of the episodes, only for cells that reached the gate
    for n in notes:
        pnl = SERIES[n["series"]]
        sa = apply_state(STATES[n["state"]], pnl.index)
        d = pd.concat({"st": sa, "hb": al.halving_band(pnl.index)}, axis=1).dropna()
        comp = d.loc[d["st"] == n["side"], "hb"].value_counts(normalize=True)
        print(f"    halving-band of {n['series']}/{n['side']} days: " +
              "  ".join(f"{k}:{v:.2f}" for k, v in comp.sort_index().items()))

    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(HERE, "results.csv"), index=False)
    print("\nDONE -> results.csv")


if __name__ == "__main__":
    main()
