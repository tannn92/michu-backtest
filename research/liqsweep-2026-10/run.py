"""Quét thanh khoản → đảo chiều. Chạy đúng theo PREREG.md (sha trong PREREG.sha256)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
R = HERE.parent
D9 = R / "prism-2026-09" / "scratch"
D1H = R / "prism-1h-2026-10" / "scratch"
MAJORS = {"BTC", "ETH", "SOL", "XRP"}
FEE = 10e-4
START = pd.Timestamp("2020-01-01")
FRAMES = {
    "F-D": dict(tf="1d", root=D9, end="2026-08-31", N=20, H=(1, 3, 7), Hs=3),
    "F-4": dict(tf="4h", root=D9, end="2026-08-31", N=30, H=(6, 18, 42), Hs=18),
    "F-H": dict(tf="1h", root=D1H, end="2026-10-17", N=48, H=(4, 24, 72), Hs=24),
}
K_NULL = 50
B = 2000


def universe(fr: dict) -> list[str]:
    if fr["root"] == D9:
        return [s for s, _ in json.load(open(D9 / "universe.json"))]
    return sorted(p.name.split("_")[0] for p in (D1H / "klines").glob("*_1h.parquet"))


def load(sym: str, fr: dict) -> pd.DataFrame | None:
    p = fr["root"] / "klines" / f"{sym}_{fr['tf']}.parquet"
    if not p.exists():
        return None
    d = pd.read_parquet(p)
    d.index = pd.to_datetime(d.ts, unit="ms")
    d = d[(d.index >= START) & (d.index <= pd.Timestamp(fr["end"]) + pd.Timedelta(days=1))]
    f = fr["root"] / "funding" / f"{sym}.parquet"
    fc = np.zeros(len(d))
    if f.exists():
        fu = pd.read_parquet(f)
        fu.index = pd.to_datetime(fu.ts, unit="ms")
        s = fu.rate.groupby(fu.index.floor("h")).sum()
        # funding cộng dồn tới mỗi bar close
        bar_close = d.index + (d.index[1] - d.index[0])
        cum = s.cumsum()
        fc = np.nan_to_num(cum.reindex(cum.index.union(bar_close)).ffill().reindex(bar_close).values)
    d = d.assign(fcum=fc)
    return d


def events(d: pd.DataFrame, N: int, side: int, kind: str) -> np.ndarray:
    lo, hi, c, v = d.low.values, d.high.values, d.close.values, d.volume.values
    L = pd.Series(lo).rolling(N).min().shift(1).values
    U = pd.Series(hi).rolling(N).max().shift(1).values
    med = pd.Series(v).rolling(20).median().shift(1).values
    spike = v >= 1.5 * med
    if side == 1:
        pierce, reclaim = lo < L, c > L
    else:
        pierce, reclaim = hi > U, c < U
    m = {"sweep": pierce & reclaim & spike,
         "break": pierce & ~reclaim & spike,
         "novol": pierce & reclaim & ~spike}[kind]
    return np.flatnonzero(np.nan_to_num(m, nan=0).astype(bool))


def dedupe(idx: np.ndarray, gap: int) -> np.ndarray:
    out, last = [], -10**9
    for i in idx:
        if i - last >= gap:
            out.append(i)
            last = i
    return np.array(out, dtype=int)


def net(d: pd.DataFrame, i: np.ndarray, H: int, side: int) -> np.ndarray:
    c, f = np.log(d.close.values), d.fcum.values
    return side * (c[i + H] - c[i]) - FEE - side * (f[i + H] - f[i])


def run_frame(name: str, fr: dict, N: int) -> pd.DataFrame:
    rows = []
    Hmax = max(fr["H"])
    for sym in universe(fr):
        d = load(sym, fr)
        if d is None or len(d) < 300:
            continue
        sma = d.close.rolling(200).mean().values
        above = d.close.values > sma
        yr = d.index.year.values
        ok = ~np.isnan(sma)
        ok[-Hmax - 1:] = False
        rng = np.random.default_rng(abs(hash((name, N, sym))) % 2**32)
        for side in (1, -1):
            for kind in ("sweep", "break", "novol"):
                ev = events(d, N, side, kind)
                ev = dedupe(ev[ok[ev]], fr["Hs"])
                for i in ev:
                    pool = np.flatnonzero(ok & (yr == yr[i]) & (above == above[i]))
                    nb = rng.choice(pool, size=min(K_NULL, len(pool)), replace=False)
                    r = {"frame": name, "N": N, "sym": sym, "side": side, "kind": kind,
                         "t": d.index[i], "year": yr[i]}
                    for H in fr["H"]:
                        r[f"r{H}"] = net(d, np.array([i]), H, side)[0]
                        r[f"n{H}"] = net(d, nb, H, side).mean()
                    rows.append(r)
    return pd.DataFrame(rows)


def cboot(df: pd.DataFrame, col: str, seed: int = 0) -> tuple[float, float]:
    g = df.groupby("sym")[col].agg(["sum", "count"])
    s, n = g["sum"].values, g["count"].values
    rng = np.random.default_rng(seed)
    k = rng.integers(0, len(s), size=(B, len(s)))
    m = s[k].sum(1) / n[k].sum(1)
    return float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def summarize(ev: pd.DataFrame, fr: dict) -> pd.DataFrame:
    out = []
    for (frame, N, side, kind), g in ev.groupby(["frame", "N", "side", "kind"]):
        for per, gp in (("FULL", g), ("TRAIN", g[g.year <= 2023]), ("TEST", g[g.year >= 2024])):
            for grp, gg in (("ALL", gp), ("MAJ", gp[gp.sym.isin(MAJORS)]), ("ALT", gp[~gp.sym.isin(MAJORS)])):
                if len(gg) == 0:
                    continue
                for H in FRAMES[frame]["H"]:
                    lift = gg[f"r{H}"] - gg[f"n{H}"]
                    tmp = gg.assign(lift=lift)
                    lo, hi = cboot(tmp, "lift") if gg.sym.nunique() > 1 else (np.nan, np.nan)
                    out.append(dict(frame=frame, N=N, side="LONG" if side == 1 else "SHORT", kind=kind,
                                    period=per, grp=grp, H=H, n=len(gg),
                                    net_bps=gg[f"r{H}"].mean() * 1e4, null_bps=gg[f"n{H}"].mean() * 1e4,
                                    lift_bps=lift.mean() * 1e4, lift_lo=lo * 1e4, lift_hi=hi * 1e4,
                                    hit=(gg[f"r{H}"] > 0).mean()))
    return pd.DataFrame(out)


def verdict(S: pd.DataFrame, frame: str, N: int) -> dict:
    Hs = FRAMES[frame]["Hs"]
    res = {}
    for side in ("LONG", "SHORT"):
        q = S[(S.frame == frame) & (S.N == N) & (S.side == side) & (S.kind == "sweep") & (S.H == Hs)]
        f = q[(q.period == "FULL") & (q.grp == "ALL")].iloc[0]
        t = q[(q.period == "TEST") & (q.grp == "ALL")].iloc[0]
        mj = q[(q.period == "FULL") & (q.grp == "MAJ")]
        al = q[(q.period == "FULL") & (q.grp == "ALT")].iloc[0]
        same = True
        if len(mj) and mj.iloc[0].n >= 20:
            same = np.sign(mj.iloc[0].lift_bps) == np.sign(al.lift_bps)
        if f.lift_lo > 0 and t.lift_bps > 0 and t.net_bps > 0 and same:
            v = "PASS"
        elif f.lift_lo <= 0 <= f.lift_hi or t.lift_bps <= 0:
            v = "KILL"
        else:
            v = "INCONCLUSIVE"
        res[side] = v
    return res


def main() -> None:
    (HERE / "scratch").mkdir(exist_ok=True)
    evs = []
    for name, fr in FRAMES.items():
        for N in ([fr["N"], 10, 50] if name == "F-D" else [fr["N"]]):
            e = run_frame(name, fr, N)
            print(name, N, len(e), flush=True)
            evs.append(e)
    ev = pd.concat(evs)
    ev.to_parquet(HERE / "scratch" / "events.parquet")
    S = summarize(ev, None)
    S.round(4).to_csv(HERE / "results.csv", index=False)
    V = {f"{name} N={fr['N']}": verdict(S, name, fr["N"]) for name, fr in FRAMES.items()}
    V.update({f"F-D N={n} (exploratory)": verdict(S, "F-D", n) for n in (10, 50)})
    json.dump(V, open(HERE / "verdict.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(V, indent=1, ensure_ascii=False))
    cols = ["frame", "N", "side", "kind", "period", "grp", "H", "n", "net_bps", "null_bps", "lift_bps", "lift_lo",
            "lift_hi", "hit"]
    for name, fr in FRAMES.items():
        q = S[(S.frame == name) & (S.N == fr["N"]) & (S.H == fr["Hs"]) & (S.grp == "ALL")]
        print(q[cols].round(1).to_string(index=False))


if __name__ == "__main__":
    main()
