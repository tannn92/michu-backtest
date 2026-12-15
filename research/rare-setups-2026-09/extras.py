"""G2 battery items that need per-trade data: crash-strip vs a crash-stripped null (rule 7g),
universe cut by liquidity (G2d), single-symbol concentration, and the S4 gate split.

Post-hoc diagnostics, declared as such. No setup, exit or bar is changed here.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))

import harness as H  # noqa: E402
import setups as S  # noqa: E402
from hlbot.strategies.volume_profile import volume_profile  # noqa: E402
from hlbot.strategies.wyckoff_gates import detect_spring_long  # noqa: E402

pd.set_option("display.width", 200, "display.max_columns", 40)
FEE = H.FEE_PRIMARY
CELLS = [(s, tf) for s, (_, tfs, _) in S.SETUP_SPEC.items() for tf in tfs]


def sec(t):
    print(f"\n{'='*100}\n{t}\n{'='*100}", flush=True)


def rs_of(t: pd.DataFrame) -> np.ndarray:
    return ((t.gross - 2 * FEE * 1e-4 - t.fund) / t.r_pct).to_numpy()


def null_expR(name, tf, counts, period="FULL", tag="extra") -> float:
    raws = [H.null_raw(name, s, tf, "E1", period, "N2", n, tag)
            for s, n in counts.items() if n > 0]
    sc = H.null_scores([r for r in raws if r is not None], FEE)
    return float(np.nanmean(sc["exps"])) if sc else float("nan")


def main() -> None:
    df = pd.read_csv(HERE / "results.csv")
    df["entry_variant"] = df["entry_variant"].fillna(H.ENTRY_PRIMARY)

    sec("§L  CRASH-STRIP read against a CRASH-STRIPPED null (rule 7g — never against zero)")
    d = df[(df.exit == "E1") & (df.pool == "ALL") & (df.fee_bps == FEE)
           & (df.entry_variant == H.ENTRY_PRIMARY) & (df.period == "FULL")]
    out = d[["setup", "tf", "n", "expR", "strip_expR", "N2_expR", "N2_strip_expR"]].copy()
    out["lift"] = (out.expR - out.N2_expR).round(3)
    out["lift_stripped"] = (out.strip_expR - out.N2_strip_expR).round(3)
    print(out.round(3).to_string(index=False))

    sec("§M  G2d UNIVERSE CUT — symbol terciles by median dollar volume (ADV), E1 FULL NET")
    rows = []
    for name, tf in CELLS:
        p = H.TRADEDIR / f"{name}_{tf}_E1.parquet"
        if not p.exists():
            continue
        t = pd.read_parquet(p)
        adv = {}
        for sym in t["sym"].unique():
            k = H.load(sym, "1d")
            adv[sym] = float((k["volume"] * k["close"]).median())
        t["adv"] = t["sym"].map(adv)
        qs = np.nanquantile(list(adv.values()), [1 / 3, 2 / 3])
        t["ter"] = np.where(t.adv <= qs[0], "T1_low", np.where(t.adv <= qs[1], "T2", "T3_high"))
        for ter, g in t.groupby("ter"):
            counts = g.groupby("sym").size().to_dict()
            rs = rs_of(g)
            mu = null_expR(name, tf, counts, tag=f"ter_{ter}")
            rows.append({"setup": name, "tf": tf, "tercile": ter, "n": len(g),
                         "expR": round(rs.mean(), 3), "N2_expR": round(mu, 3),
                         "lift": round(rs.mean() - mu, 3),
                         "payoff": round(H.payoff_of(rs), 2),
                         "median_ADV_$m": round(float(np.median(g.adv)) / 1e6, 1)})
    ter = pd.DataFrame(rows)
    print(ter.pivot_table(index=["setup", "tf"], columns="tercile",
                          values=["n", "lift", "median_ADV_$m"]).round(2).to_string())

    sec("§N  CONCENTRATION — leave-one-symbol-out range of the pooled expR (E1, FULL, NET)")
    rows = []
    for name, tf in CELLS:
        p = H.TRADEDIR / f"{name}_{tf}_E1.parquet"
        if not p.exists():
            continue
        t = pd.read_parquet(p)
        rs = rs_of(t)
        base = rs.mean()
        loo = {s: rs[(t["sym"] != s).to_numpy()].mean() for s in t["sym"].unique()}
        worst = min(loo, key=loo.get)
        best = max(loo, key=loo.get)
        top = t.assign(r=rs).groupby("sym")["r"].sum().sort_values()
        rows.append({"setup": name, "tf": tf, "n_sym": t["sym"].nunique(),
                     "expR": round(base, 3),
                     "LOO_min": round(loo[worst], 3), "drop_sym": worst,
                     "LOO_max": round(loo[best], 3), "helps_sym": best,
                     "top1_share_of_sumR": round(float(top.iloc[-1] / max(top.sum(), 1e-9)), 2)})
    print(pd.DataFrame(rows).to_string(index=False))

    sec("§O  S4 GATE SPLIT — Spring (poke-and-reclaim) vs SOS/LPS (volume-backed break)")
    t = pd.read_parquet(H.TRADEDIR / "S4_1d_E1.parquet")
    kinds = []
    for sym, g in t.groupby("sym"):
        f = H.feats(sym, "1d")
        for i in g.sig_i.to_numpy():
            w0 = int(i) - S.S4_STRUCT + 1
            vp = volume_profile(f.df.iloc[w0:int(i) + 1], S.S4_VP_WIN, S.S4_BINS)
            spring = vp.is_valid and detect_spring_long(
                f.lo[w0:int(i) + 1], f.c[w0:int(i) + 1], vp.val,
                struct_window=S.S4_STRUCT, probe=S.S4_PROBE) is not None
            kinds.append("spring" if spring else "sos_lps")
    t = t.sort_values(["sym"]).reset_index(drop=True)
    t["gate"] = kinds
    rs = rs_of(t)
    for g, m in t.groupby("gate").groups.items():
        x = rs[np.array(m)]
        counts = t.loc[m].groupby("sym").size().to_dict()
        mu = null_expR("S4", "1d", counts, tag=f"gate_{g}")
        print(f"{g:9s} n={len(x):5d} expR={x.mean():+.3f} null={mu:+.3f} "
              f"lift={x.mean()-mu:+.3f} hit={(x>0).mean():.3f} "
              f"payoff={H.payoff_of(x):.2f}")


if __name__ == "__main__":
    main()
