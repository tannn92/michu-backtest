"""POST-TEST diagnostics (DOWNGRADE-ONLY) for wyckoff-vn-panel-2026-09.

Run AFTER the single TEST run of harness.py (out_run.txt). Nothing here can raise the
verdict; every check exists to find a reason the PARKED result is weaker than it looks.
Same protocol the parent VN campaign used (`vn-graveyard-transfer-2026-09/g2_extra.py`).

  PYTHONPATH=. .venv/bin/python research/wyckoff-vn-panel-2026-09/g2_extra.py <scratch>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as H  # noqa: E402

OUT = Path(__file__).resolve().parent


def money_null(trades, frames_np, cost):
    """Same drift-matched null as PREREG §7 but scored in MONEY (frac) units."""
    cb, cs = cost
    rng = np.random.default_rng(H.SEED)
    used, mat = [], []
    for t in trades:
        O, C, n = frames_np[t["sym"]]
        D, e = t["dur"], t["entry_idx"]
        lo, hi = max(H.WARMUP, e - H.NULL_WINDOW), min(n - 1 - D, e + H.NULL_WINDOW)
        if hi < lo or (hi - lo + 1) < H.NULL_MIN_CAND:
            continue
        pick = rng.integers(lo, hi + 1, H.NULL_DRAWS)
        Ep, Xp = O[pick], C[pick + D]
        mat.append((Xp / Ep) * (1 - cs) - (1 + cb))
        used.append(t)
    M = np.vstack(mat)
    act = float(np.mean([t["frac_net"] for t in used]))
    book = M.mean(axis=0)
    k = min(H.STRIP_TOP, M.shape[0] - 1)
    a = np.array([t["frac_net"] for t in used])
    act_s = float(np.sort(a)[:-k].mean())
    bs = np.sort(M, axis=0)[:-k, :].mean(axis=0)
    return dict(n=len(used), actual_bps=1e4 * act, null_bps=1e4 * float(book.mean()),
                p=float((book >= act).mean()),
                actual_strip_bps=1e4 * act_s, null_strip_bps=1e4 * float(bs.mean()),
                p_strip=float((bs >= act_s).mean()))


def main() -> None:
    scratch = sys.argv[1]
    print("=" * 104)
    print("POST-TEST DIAGNOSTICS (DOWNGRADE-ONLY) — wyckoff-vn-panel-2026-09")
    print("The TEST run already returned PARKED. Nothing below can raise that.")
    print("=" * 104)

    frames, vnindex, panel = H.build_frames(scratch)
    syms = sorted(frames)
    pre, frames_np, lows, closes = {}, {}, {}, {}
    for i, s in enumerate(syms):
        f = frames[s]
        di, F, plans = H.precompute(f["d"])
        frames_np[s] = (F["O"], F["C"], F["n"])
        lows[s], closes[s] = F["L"], F["C"]
        pre[s] = (pd.DataFrame({"sma200": di["sma200"].to_numpy(),
                                "liq30": di["liq30"].to_numpy()}, index=di.index),
                  {k: F[k] for k in ("n", "O", "H", "L", "C")}, plans, f["lu"], f["ld"],
                  f["exch"])
        if (i + 1) % 400 == 0:
            print(f"    [precompute] {i+1}/{len(syms)}", flush=True)

    def walk(**kw):
        tr = []
        for s in syms:
            di, F, plans, lu, ld, ex = pre[s]
            for x in H.vn_walk(s, di, F, plans, lu, ld, **kw):
                x["cohort"] = ("HSX" if ex == "HSX" else
                               "DELISTED" if ex == "DELISTED" else "HNX+UPCOM")
                tr.append(x)
        return [t for t in tr if t["fam"] in ("S1_spring", "S2_sos") and t["dir"] == 1]

    prim = H.costed(walk(settle=True, limits=True, longs_only=False, delay=0), H.COST_PRIMARY)
    dec = H.sel(prim, cell="B", fam="S2_sos", guard=1e9)
    cellA = H.sel(prim, cell="A", fam="S2_sos", guard=1e9)
    print(f"\n[rebuild check] decisive n={len(dec)} (out_run.txt: 177), cell A n={len(cellA)} (2172)")

    # ---------- G2X-1 MONEY metric ----------
    print("\n" + "-" * 104)
    print("G2X-1 — THE SAME BOOK IN MONEY UNITS (the inherited metric is R units)")
    print("-" * 104)
    fn = np.array([t["frac_net"] for t in dec])
    fg = np.array([t["frac_gross"] for t in dec])
    rn = np.array([t["R_net"] for t in dec])
    print(f"  n={len(fn)}  mean net {1e4*fn.mean():+.1f} bps/trade  median {1e4*np.median(fn):+.1f} bps"
          f"  mean gross {1e4*fg.mean():+.1f} bps  (VN round trip = 40 bps)")
    print(f"  t(frac_net) = {fn.mean()/(fn.std(ddof=1)/np.sqrt(len(fn))):+.3f}   "
          f"t(R_net) = {rn.mean()/(rn.std(ddof=1)/np.sqrt(len(rn))):+.3f}")
    _dts = pd.to_datetime([t["entry_date"] for t in dec])
    _yrs = (_dts.max() - _dts.min()).days / 365.25
    _eq = float(np.prod(1 + np.array([t["frac_net"] for t in
                                      sorted(dec, key=lambda z: z["entry_date"])]))) - 1
    print(f"  sum frac_net = {fn.sum():+.4f} over {_yrs:.1f} years and "
          f"{len({t['sym'] for t in dec})} names; largest single trade = {fn.max():+.4f} = "
          f"{fn.max()/fn.sum():.2f}x the total")
    print(f"  full-notional COMPOUNDED equity in entry order = {_eq:+.4f} "
          f"({(1+_eq)**(1/_yrs)-1:+.2%}/yr)   [VNINDEX same window ~ +11.09%/yr]")
    for k in (1, 3, 5, 10):
        keep = np.sort(fn)[:-k]
        kr = np.sort(rn)[:-k]
        print(f"  drop top-{k:<2d}: money {1e4*keep.mean():+8.1f} bps/trade   R {kr.mean():+.3f}")
    mn = money_null(dec, frames_np, H.COST_PRIMARY)
    print(f"  MONEY drift-null: actual {mn['actual_bps']:+.1f} bps vs null {mn['null_bps']:+.1f} bps, "
          f"p={mn['p']:.3f} | crash-strip actual {mn['actual_strip_bps']:+.1f} vs null "
          f"{mn['null_strip_bps']:+.1f}, p={mn['p_strip']:.3f}")

    # ---------- G2X-2 the settlement-lock effect + deferred-fill BRACKET ----------
    print("\n" + "-" * 104)
    print("G2X-2 — WHERE THE R-EXPECTANCY COMES FROM: the T+2/T+3 lock, and its fill BRACKET")
    print("-" * 104)
    df = pd.DataFrame(dec)
    g = df.groupby("reason").agg(n=("R_net", "size"), expR=("R_net", "mean"),
                                 bps=("frac_net", lambda x: 1e4 * x.mean())).round(3)
    print(g.to_string())
    dly = df["reason"].str.endswith("-DELAYED")
    print(f"\n  deferred exits (could not sell when the rule fired): {int(dly.sum())}/{len(df)} "
          f"= {dly.mean():.0%} of the decisive cell; median holding = {int(df['dur'].median())} sessions")
    # bracket: modelled fill O[j'] vs the session LOW (worst) and the session CLOSE
    for lab, arr in (("LOW  (worst-case)", lows), ("CLOSE(alt)", closes)):
        r2, f2 = [], []
        cb, cs = H.COST_PRIMARY
        for t in dec:
            X = t["exit_px"]
            if t["reason"].endswith("-DELAYED"):
                X = float(arr[t["sym"]][t["exit_idx"]])
            E, R = t["entry_px"], t["R"]
            f2.append((X / E) * (1 - cs) - (1 + cb))
            r2.append(((X - E) - (cb * E + cs * X)) / R)
        r2, f2 = np.array(r2), np.array(f2)
        print(f"  deferred fill at {lab:18s}: expR {r2.mean():+.3f}  money {1e4*f2.mean():+8.1f} bps"
              f"  PF_R {H._pf(r2):.2f}")
    print(f"  deferred fill at OPEN (the MODELLED rule): expR {rn.mean():+.3f}  "
          f"money {1e4*fn.mean():+8.1f} bps  PF_R {H._pf(rn):.2f}")

    # ---------- G2X-3 the same cell WITHOUT the VN lock ----------
    print("\n" + "-" * 104)
    print("G2X-3 — THE SAME CELL WITH CRYPTO EXECUTION (no settlement lock, no limit blocks)")
    print("-" * 104)
    cry = H.costed(walk(settle=False, limits=False, longs_only=False, delay=0), H.COST_PRIMARY)
    dcry = H.sel(cry, cell="B", fam="S2_sos", guard=1e9)
    m = H.metrics(dcry)
    print(f"  n={m['n']} expR_net={m['expR_net']:+.3f} PF_net={m['pf_net']:.2f} "
          f"money={1e4*np.mean([t['frac_net'] for t in dcry]):+.1f} bps")
    nb = H.null_books(dcry, frames_np, H.COST_PRIMARY)
    H.show_null("crypto-exec cell B", nb)
    mnc = money_null(dcry, frames_np, H.COST_PRIMARY)
    print(f"  MONEY null: actual {mnc['actual_bps']:+.1f} bps vs null {mnc['null_bps']:+.1f} bps, p={mnc['p']:.3f}")

    # ---------- G2X-4 the crypto structural claim: does flat > long reproduce? ----------
    print("\n" + "-" * 104)
    print("G2X-4 — DOES THE CRYPTO 'S2 ONLY PAYS IN THE EMPTY SEAT' STRUCTURE REPRODUCE?")
    print("-" * 104)
    for lab, tt in (("cell B (flat)", dec), ("cell A (overlay long)", cellA)):
        m = H.metrics(tt)
        f = np.array([t["frac_net"] for t in tt])
        print(f"  {lab:22s} n={m['n']:5d} expR_net={m['expR_net']:+.3f} PF_g={m['pf_gross']:.2f} "
              f"money={1e4*f.mean():+7.1f} bps  t(money)={f.mean()/(f.std(ddof=1)/np.sqrt(len(f))):+.2f}")
    print("  crypto reference (wyckoff-cohorts §2): cell A expR_net was <= 0 in ALL of C0/C1/C2")
    print("                                        (-0.024 / -0.312 / -0.156); cell B was the payer.")

    # ---------- G2X-5 liquidity ladder in USD terms ----------
    print("\n" + "-" * 104)
    print("G2X-5 — LIQUIDITY LADDER (the inherited crypto guard was US$1M/day ~ 26 ty VND)")
    print("-" * 104)
    for guard, tag, usd in ((0.0, "no guard", "-"), (1e9, "1 ty", "~$38k"),
                            (5e9, "5 ty", "~$190k"), (20e9, "20 ty", "~$760k")):
        sub = H.sel(prim, cell="B", fam="S2_sos", guard=guard)
        m = H.metrics(sub)
        f = np.array([t["frac_net"] for t in sub])
        print(f"  guard {tag:9s} ({usd:>6s}) n={m['n']:4d} expR_net={m['expR_net']:+.3f} "
              f"PF_g={m['pf_gross']:.2f} money={1e4*f.mean():+8.1f} bps")

    # ---------- G2X-6 stop vs the exchange band ----------
    print("\n" + "-" * 104)
    print("G2X-6 — IS THE INHERITED STOP EVEN COMPATIBLE WITH THE VN PRICE BAND?")
    print("-" * 104)
    rp = 100 * df["R"] / df["entry_px"]
    print(f"  R = |entry-stop| as % of entry price: median {rp.median():.2f}% "
          f"(p10 {rp.quantile(.1):.2f}% · p90 {rp.quantile(.9):.2f}%)")
    print(f"  share of trades whose whole stop distance is INSIDE one daily band "
          f"(HSX 7% / HNX 10% / UPCOM 15%): {(rp < 7).mean():.0%} inside 7%")
    print(f"  stop-outs = {(df['reason'].str.startswith('SL')).mean():.0%} of the cell; "
          f"median holding {int(df['dur'].median())} sessions vs settlement lock 2-3 sessions")


if __name__ == "__main__":
    main()
