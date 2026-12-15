"""banding-speed-2026-08 — implements PREREG.txt EXACTLY (frozen 2026-08-30T15:18Z).

METHODOLOGY campaign. Question: the lab controls trading speed with hold=N, which
cuts turnover AND freezes the signal. A no-trade band cuts turnover while the
signal is recomputed daily. Which mechanism sits higher on the turnover<->netSharpe
frontier for the lab's live-candidate books?

Books (PREREG §3):  K1 = M7 mom14 HL top-30 funding-aware
                    K2 = M8 upfrac20 HL top-30 funding-aware
                    K3 = mom14 Binance top-50 (alpha_lib canonical, no funding)
Arms  (PREREG §5):  (a) hold {1,5,10} median-offset  (b) rank-buffer B {5,10,15}pp
                    (c) weight-band theta {25%,50%}
Verdict rule frozen in PREREG §7. No config here can become a candidate (§0).

Run ONCE: PYTHONPATH=. .venv/bin/python research/banding-speed-2026-08/banding.py
"""
from __future__ import annotations

import glob
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
HL_PANEL = "research/hl-native-panel-2026-08/scratch/hl_klines_1d"
HL_FUND = "data_store/funding/hyperliquid"
COST = 6.5e-4

# PREREG §4 — frozen periods
PERIODS_HL = {"FULL": ("2023-05-01", "2099-01-01"),
              "HALF-1": ("2023-05-01", "2024-12-31"),
              "HALF-2": ("2025-01-01", "2099-01-01")}
PERIODS_BN = {"FULL": ("2021-01-01", "2099-01-01"),
              "HALF-1": ("2021-01-01", "2023-12-31"),
              "HALF-2": ("2024-01-01", "2099-01-01")}

# PREREG §5 — the CLOSED grid (order is the reporting order)
GRID = [("a01", "HOLD", 1), ("a05", "HOLD", 5), ("a10", "HOLD", 10),
        ("b05", "BUFFER", 0.05), ("b10", "BUFFER", 0.10), ("b15", "BUFFER", 0.15),
        ("c25", "WBAND", 0.25), ("c50", "WBAND", 0.50)]

COLUMNS = ["row_type", "book", "config", "arm", "param", "period", "net_sharpe",
           "gross_sharpe", "ann", "dd", "turn_yr", "avg_hold_days",
           "turn_hold_days", "gross_real", "d_net", "d_gross", "relief",
           "turn_ratio", "dominates", "n_days", "note"]


# ------------------------------------------------------------------ data
def load_hl_panel() -> dict[str, pd.DataFrame]:
    """Loader per hl-xsmom/harness.py load_hl_panel (identical to hl-universe-factors
    for the close/qvol fields both books use)."""
    fields = {f: {} for f in ("close", "qvol")}
    col = {"close": 4, "qvol": 6}
    for p in sorted(glob.glob(os.path.join(HL_PANEL, "*.json"))):
        coin = os.path.basename(p)[:-5]
        rows = json.load(open(p))
        if len(rows) < 60:
            continue
        a = np.array(rows, dtype=float)
        idx = pd.to_datetime(a[:, 0], unit="ms")
        for f, c in col.items():
            fields[f][coin] = pd.Series(a[:, c], index=idx)
    return {f: pd.DataFrame(s).sort_index().asfreq("D") for f, s in fields.items()}


def load_hl_funding_daily(cols) -> pd.DataFrame:
    """Daily HL funding = SUM of the day's hourly rates. Positive = longs pay."""
    sums = {}
    for c in cols:
        parts = sorted(glob.glob(os.path.join(HL_FUND, c, "*.parquet")))
        if not parts:
            continue
        df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
        df = df.drop_duplicates("ts").sort_values("ts")
        s = pd.Series(df["rate"].to_numpy(float),
                      index=pd.to_datetime(df["ts"], unit="ms"))
        sums[c] = s.groupby(s.index.floor("D")).sum()
    return pd.DataFrame(sums)


def pit_member(panel: dict[str, pd.DataFrame], top_n: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """PIT universe, identical in hl-xsmom/build_base and alpha_lib.build_base."""
    close, qvol = panel["close"], panel["qvol"]
    ret = close.pct_change(fill_method=None)
    adv = qvol.rolling(30, min_periods=30).mean().shift(1)
    hist_ok = ret.notna().rolling(60).sum() >= 60
    rank = adv.where(hist_ok).rank(axis=1, ascending=False)
    member = (rank <= top_n) & ret.notna()
    return ret, member


def per_coin(df: pd.DataFrame, fn) -> pd.DataFrame:
    """Verbatim hl-universe-factors/harness.py: compact each column (dropna) BEFORE
    the rolling window, then reindex to the calendar."""
    out = {}
    for c in df.columns:
        s = df[c].dropna()
        if len(s) == 0:
            continue
        out[c] = fn(s)
    return pd.DataFrame(out).reindex(df.index)


# ------------------------------------------------------------------ arms
def tercile_weights(alpha: pd.DataFrame, member: pd.DataFrame):
    """a01 target weights + the pct-rank matrix the buffer arm needs.

    Long rk>=2/3, short rk<=1/3, EW inside a leg, leg gross +-0.5 -> total 1.0.
    """
    a = alpha.where(member)
    rk = a.rank(axis=1, pct=True)
    long_m = rk >= 2 / 3
    short_m = (rk <= 1 / 3) & a.notna()
    nl = long_m.sum(axis=1).replace(0, np.nan)
    ns = short_m.sum(axis=1).replace(0, np.nan)
    w = (long_m.astype(float).div(nl, axis=0) * 0.5
         - short_m.astype(float).div(ns, axis=0) * 0.5).fillna(0.0)
    return w, rk, a.notna() & member


def w_hold(w1: pd.DataFrame, hold: int, offset: int = 0) -> pd.DataFrame:
    """alpha_lib.ls_returns hold semantics: refresh on (t-offset)%hold==0, ffill."""
    if hold <= 1:
        return w1
    keep = pd.Series((np.arange(len(w1)) - offset) % hold == 0, index=w1.index)
    return w1.where(keep, np.nan).ffill().fillna(0.0)


def w_buffer(rk: pd.DataFrame, valid: pd.DataFrame, B: float):
    """Rank-buffer: enter at the tercile edge, exit only B past it (PREREG §5b)."""
    assert B < 1 / 6, "bands would overlap"
    R, V = rk.to_numpy(), valid.to_numpy()
    T, N = R.shape
    W = np.zeros((T, N))
    lp = np.zeros(N, dtype=bool)
    sp = np.zeros(N, dtype=bool)
    forced = 0.0                       # diagnostic (iii): turnover from forced exits
    prev_w = np.zeros(N)
    for t in range(T):
        r, v = R[t], V[t]
        ok = v & ~np.isnan(r)
        L = ok & ((r >= 2 / 3) | (lp & (r >= 2 / 3 - B)))
        S = ok & ((r <= 1 / 3) | (sp & (r <= 1 / 3 + B)))
        if (L & S).any():
            raise AssertionError("long/short overlap in buffer arm")
        nl, ns = int(L.sum()), int(S.sum())
        w = np.zeros(N)
        if nl:
            w[L] = 0.5 / nl
        if ns:
            w[S] = -0.5 / ns
        forced += float(np.abs(prev_w[(prev_w != 0) & ~ok]).sum())
        W[t] = w
        lp, sp, prev_w = L, S, w
    return pd.DataFrame(W, index=rk.index, columns=rk.columns), forced


def w_wband(w1: pd.DataFrame, valid: pd.DataFrame, theta: float):
    """Weight-band: trade name i only if |w_target - w_held| > theta * W_full."""
    WT, V = w1.to_numpy(), valid.to_numpy()
    T, N = WT.shape
    W = np.zeros((T, N))
    held = np.zeros(N)
    forced = 0.0
    for t in range(T):
        tgt = WT[t]
        nz = int(np.count_nonzero(tgt))
        if nz > 0:
            wfull = float(np.abs(tgt).sum()) / nz
            trade = np.abs(tgt - held) > theta * wfull
            held = np.where(trade, tgt, held)
        bad = (held != 0) & ~V[t]
        forced += float(np.abs(held[bad]).sum())
        held = np.where(V[t], held, 0.0)
        W[t] = held
    return pd.DataFrame(W, index=w1.index, columns=w1.columns), forced


# ------------------------------------------------------------------ evaluation
def book_series(w: pd.DataFrame, ret: pd.DataFrame, fund: pd.DataFrame | None,
                cost: float = COST):
    """Realised series for one weight path: net, gross(cost=0), turnover, exposure."""
    pos = w.shift(1).fillna(0.0)
    r = ret.reindex(columns=w.columns)
    price = (pos * r).sum(axis=1)
    if fund is not None:
        f = fund.reindex(index=pos.index, columns=pos.columns).fillna(0.0)
        fu = -(pos * f).sum(axis=1)
    else:
        fu = pd.Series(0.0, index=pos.index)
    to = (pos - pos.shift(1).fillna(0.0)).abs().sum(axis=1)
    gross = price + fu
    return dict(net=gross - to * cost, gross=gross, turn=to,
                exposure=pos.abs().sum(axis=1), pos=pos)


def avg_hold_days(pos: pd.DataFrame) -> float:
    """Mean length of maximal constant-non-zero-sign runs (PREREG §6)."""
    S = np.sign(pos.to_numpy())
    T, N = S.shape
    if T == 0:
        return np.nan
    out = []
    for j in range(N):
        s = S[:, j]
        if not s.any():
            continue
        chg = np.flatnonzero(np.diff(s) != 0) + 1
        st = np.concatenate(([0], chg))
        en = np.concatenate((chg, [T]))
        m = s[st] != 0
        out.append((en - st)[m])
    if not out:
        return np.nan
    L = np.concatenate(out)
    return float(L.mean()) if len(L) else np.nan


def sharpe(p: pd.Series) -> float:
    q = p.dropna()
    return float(q.mean() / q.std() * np.sqrt(365)) if len(q) > 50 and q.std() > 0 else np.nan


def metrics(ser: dict, lo: str, hi: str) -> dict:
    net = ser["net"].loc[lo:hi]
    gro = ser["gross"].loc[lo:hi]
    to = ser["turn"].loc[lo:hi]
    ex = ser["exposure"].loc[lo:hi]
    pos = ser["pos"].loc[lo:hi]
    n = net.dropna()
    eq = (1 + n).cumprod()
    thd = (2 * ex.mean() / to.mean()) if to.mean() > 0 else np.nan
    return dict(net_sharpe=sharpe(net), gross_sharpe=sharpe(gro),
                ann=float(eq.iloc[-1] ** (365 / len(n)) - 1) if len(n) > 50 else np.nan,
                dd=float((eq / eq.cummax() - 1).min()) if len(n) > 50 else np.nan,
                turn_yr=float(to.mean() * 365), avg_hold_days=avg_hold_days(pos),
                turn_hold_days=thd, gross_real=float(ex.mean()), n_days=int(len(n)))


def med(vals):
    v = [x for x in vals if x == x]
    return float(np.median(v)) if v else np.nan


# ------------------------------------------------------------------ diagnostics
def turnover_decomposition(w1: pd.DataFrame, lo: str, hi: str) -> dict:
    """DIAG (i): split a01 turnover into ENTRY/EXIT vs RESIZE (pnl-free property).

    Bounds what arm (c) could EVER cut: theta<1 can only block RESIZE trades.
    """
    W = w1.loc[lo:hi].to_numpy()
    prev = np.vstack([np.zeros((1, W.shape[1])), W[:-1]])
    dw = np.abs(W - prev)
    both_nz = (W != 0) & (prev != 0)
    same_sign = both_nz & (np.sign(W) == np.sign(prev))
    resize = float(dw[same_sign].sum())
    total = float(dw.sum())
    return dict(total=total, resize=resize, entry_exit=total - resize,
                resize_share=resize / total if total > 0 else np.nan)


# ------------------------------------------------------------------ per-book run
def run_book(book: str, alpha: pd.DataFrame, ret: pd.DataFrame,
             member: pd.DataFrame, fund: pd.DataFrame | None,
             periods: dict) -> tuple[list[dict], dict]:
    w1, rk, valid = tercile_weights(alpha, member)
    rows, forced_by_cfg, turn_tot = [], {}, {}
    # per_cfg_metrics[cfg][period] = list of per-offset metric dicts
    per_cfg_metrics: dict[str, dict[str, list]] = {}

    for cfg, arm, prm in GRID:
        if arm == "HOLD":
            hold = int(prm)
            gen = ((w_hold(w1, hold, off), None) for off in range(max(hold, 1)))
            n_paths = max(hold, 1)
        elif arm == "BUFFER":
            gen = iter([w_buffer(rk, valid, float(prm))])
            n_paths = 1
        else:
            gen = iter([w_wband(w1, valid, float(prm))])
            n_paths = 1
        per_cfg_metrics[cfg] = {p: [] for p in periods}
        for w, f in gen:                      # one path at a time (memory)
            s = book_series(w, ret, fund)
            if f is not None:
                forced_by_cfg[cfg] = f
                turn_tot[cfg] = float(s["turn"].sum())
            for pname, (lo, hi) in periods.items():
                per_cfg_metrics[cfg][pname].append(metrics(s, lo, hi))
            del s, w
        print(f"  [{book}] {cfg} ({arm} {prm}) — {n_paths} path(s) evaluated",
              flush=True)

    for pname in periods:
        per_cfg = {}
        for cfg, arm, prm in GRID:
            ms = per_cfg_metrics[cfg][pname]
            agg = {k: med([m[k] for m in ms]) for k in ms[0] if k != "n_days"}
            agg["n_days"] = ms[0]["n_days"]
            agg["offsets"] = [round(m["net_sharpe"], 3) for m in ms] if len(ms) > 1 else None
            per_cfg[cfg] = agg
        base = per_cfg["a01"]
        for cfg, arm, prm in GRID:
            m = per_cfg[cfg]
            note = ""
            if m["offsets"]:
                note = (f"offset net-Sharpe {m['offsets']} -> median; "
                        f"range [{min(m['offsets']):+.2f},{max(m['offsets']):+.2f}]")
            rows.append(dict(
                row_type="LOOK", book=book, config=cfg, arm=arm, param=prm,
                period=pname,
                net_sharpe=round(m["net_sharpe"], 3),
                gross_sharpe=round(m["gross_sharpe"], 3),
                ann=round(m["ann"], 4), dd=round(m["dd"], 4),
                turn_yr=round(m["turn_yr"], 1),
                avg_hold_days=round(m["avg_hold_days"], 2),
                turn_hold_days=round(m["turn_hold_days"], 2),
                gross_real=round(m["gross_real"], 4),
                d_net=round(m["net_sharpe"] - base["net_sharpe"], 3),
                d_gross=round(m["gross_sharpe"] - base["gross_sharpe"], 3),
                relief=round((m["net_sharpe"] - base["net_sharpe"])
                             - (m["gross_sharpe"] - base["gross_sharpe"]), 3),
                turn_ratio=round(m["turn_yr"] / base["turn_yr"], 3)
                if base["turn_yr"] > 0 else np.nan,
                dominates="", n_days=m["n_days"], note=note))
    return rows, dict(w1=w1, forced=forced_by_cfg, turn_tot=turn_tot)


def apply_verdict_rule(df: pd.DataFrame) -> pd.DataFrame:
    """PREREG §7, mechanical."""
    holds = {"a01", "a05", "a10"}
    out = []
    for (book, period), g in df[df.row_type == "LOOK"].groupby(["book", "period"],
                                                               sort=False):
        h = g[g.config.isin(holds)]
        ref = float(g.loc[g.config == "a01", "turn_yr"].iloc[0])
        cheapest = float(h.loc[h.turn_yr.idxmin(), "net_sharpe"])
        for i, r in g.iterrows():
            if r.config in holds:
                df.at[i, "dominates"] = "-"
                continue
            elig = h[h.turn_yr <= r.turn_yr]
            H = float(elig.net_sharpe.max()) if len(elig) else cheapest
            ok = (r.net_sharpe >= H - 1e-9) and (r.turn_yr <= 0.60 * ref)
            df.at[i, "dominates"] = ("YES" if ok else
                                     f"no(H={H:+.2f},tr={r.turn_yr/ref:.2f})")
        out.append((book, period))
    return df


# ------------------------------------------------------------------ main
def main():
    print("=" * 88)
    print("BANDING-SPEED 2026-08 — PREREG frozen 2026-08-30T15:18Z, run ONCE")
    print("METHODOLOGY campaign: NO config here can become a candidate (PREREG §0)")
    print("=" * 88, flush=True)

    # ---------------- STEP 1: data (before any alpha)
    hl = load_hl_panel()
    hl_close = hl["close"]
    hl_ret, hl_member = pit_member(hl, 30)
    hl_fund = load_hl_funding_daily(list(hl_close.columns)).reindex(
        index=hl_ret.index, columns=hl_close.columns)
    print(f"\nSTEP 1 — HL panel {hl_close.shape[1]} coins x {hl_close.shape[0]} d "
          f"({hl_close.index[0].date()} -> {hl_close.index[-1].date()}); "
          f"members/day 2025+ ~{hl_member.loc['2025':].sum(axis=1).mean():.1f}")
    held = hl_member & hl_fund.notna()
    print(f"           HL funding coverage on member-days: "
          f"{held.sum().sum()/max(hl_member.sum().sum(),1):.1%}")

    bn = al.load_panel()
    bn_close = bn["close"]
    bn_ret, bn_member = pit_member(bn, 50)
    print(f"           Binance panel {bn_close.shape[1]} syms x {bn_close.shape[0]} d "
          f"({bn_close.index[0].date()} -> {bn_close.index[-1].date()}); "
          f"members/day 2024+ ~{bn_member.loc['2024':].sum(axis=1).mean():.1f}",
          flush=True)

    # ---------------- signals (FROZEN, PREREG §3)
    k1_alpha = hl_close.pct_change(14, fill_method=None)
    k2_alpha = per_coin(hl_ret, lambda s: (s > 0).astype(float)
                        .rolling(20, min_periods=20).mean())
    k3_alpha = bn_close.pct_change(14, fill_method=None)

    books = [
        ("K1_mom14_HL", k1_alpha, hl_ret, hl_member, hl_fund, PERIODS_HL),
        ("K2_upfrac20_HL", k2_alpha, hl_ret, hl_member, hl_fund, PERIODS_HL),
        ("K3_mom14_BN", k3_alpha, bn_ret, bn_member, None, PERIODS_BN),
    ]

    all_rows, aux = [], {}
    for name, a, r, mem, fnd, per in books:
        print(f"\n--- building {name} ---", flush=True)
        rows, ax = run_book(name, a, r, mem, fnd, per)
        all_rows += rows
        aux[name] = ax

    df = pd.DataFrame(all_rows, columns=COLUMNS)
    df = apply_verdict_rule(df)

    # ---------------- replication check vs PUBLISHED M7/M8 numbers (not a look)
    print("\n" + "=" * 88)
    print("REPLICATION CHECK — reconstruction fidelity vs published M7/M8 FINDINGS")
    print("=" * 88)
    for book, cfg, per, published in [
            ("K1_mom14_HL", "a05", "FULL", "M7 L2_mom14_h5+ FULL +1.21 (offset-0), turn 58"),
            ("K1_mom14_HL", "a05", "HALF-1", "M7 A (2023-05..2024-12) +0.61"),
            ("K1_mom14_HL", "a05", "HALF-2", "M7 B (2025+) +1.84"),
            ("K2_upfrac20_HL", "a05", "FULL", "M8 FULL +1.519 (offset-0), median +1.332, turn 59.6"),
            ("K2_upfrac20_HL", "a05", "HALF-1", "M8 TRAIN +0.876"),
            ("K2_upfrac20_HL", "a05", "HALF-2", "M8 TEST +2.137 (offset-0), median +1.279")]:
        row = df[(df.book == book) & (df.config == cfg) & (df.period == per)].iloc[0]
        print(f"  {book:16s} {cfg} {per:7s} median-offset net {row.net_sharpe:+.3f} "
              f"turn {row.turn_yr:6.1f} | {row.note}")
        print(f"      published: {published}")

    # ---------------- DIAG (i): turnover decomposition of a01
    print("\n" + "=" * 88)
    print("DIAG (i) — a01 turnover decomposition (pnl-free). theta<1 can only block")
    print("           the RESIZE part; ENTRY/EXIT trades are always |dw| = W_full.")
    print("=" * 88)
    diag_rows = []
    for name, a, r, mem, fnd, per in books:
        for pname, (lo, hi) in per.items():
            d = turnover_decomposition(aux[name]["w1"], lo, hi)
            print(f"  {name:16s} {pname:7s} total {d['total']:9.1f} | "
                  f"entry/exit {d['entry_exit']:9.1f} ({1-d['resize_share']:5.1%}) | "
                  f"resize {d['resize']:8.1f} ({d['resize_share']:5.1%})")
            diag_rows.append(dict(row_type="DIAG", book=name, config="a01",
                                  arm="TURN-DECOMP", param="", period=pname,
                                  turn_ratio=round(d["resize_share"], 4),
                                  note=f"resize_share = ceiling on what theta<1 "
                                       f"can cut; entry_exit {d['entry_exit']:.1f} "
                                       f"resize {d['resize']:.1f}"))

    # ---------------- DIAG (iii): forced-exit share of banding turnover
    print("\nDIAG (iii) — share of banding-arm turnover caused by forced universe exits")
    for name, *_ in books:
        for cfg, f in aux[name]["forced"].items():
            tot = aux[name]["turn_tot"][cfg]
            share = f"{f/tot:5.1%}" if tot > 0 else "n/a"
            print(f"  {name:16s} {cfg}: forced {f:8.2f} / total turnover "
                  f"{tot:9.2f} = {share}")
            diag_rows.append(dict(row_type="DIAG", book=name, config=cfg,
                                  arm="FORCED-EXIT", param="", period="FULL-PATH",
                                  turn_ratio=round(f / tot, 4) if tot > 0 else np.nan,
                                  note="fraction of this arm's turnover from "
                                       "universe-departure force-exits (PREREG §9 B2)"))

    # ---------------- frontier tables
    print("\n" + "=" * 88)
    print("FRONTIER TABLES — turnover vs net Sharpe (PREREG §6 metrics)")
    print("=" * 88)
    for name, *_ in books:
        for pname in ("FULL", "HALF-1", "HALF-2"):
            g = df[(df.book == name) & (df.period == pname) & (df.row_type == "LOOK")]
            print(f"\n### {name} — {pname} (n={int(g.n_days.iloc[0])} d, "
                  f"a01 turnover {float(g[g.config=='a01'].turn_yr.iloc[0]):.1f}/yr)")
            print(f"{'cfg':5s} {'arm':7s} {'prm':>5s} {'net':>7s} {'gross':>7s} "
                  f"{'turn/yr':>8s} {'t/t01':>6s} {'hold_d':>7s} {'imp_d':>6s} "
                  f"{'dd':>7s} {'ann':>8s} {'dnet':>6s} {'dgross':>7s} {'relief':>7s} "
                  f"{'dominates':>18s}")
            for _, r in g.iterrows():
                print(f"{r.config:5s} {r.arm:7s} {str(r.param):>5s} "
                      f"{r.net_sharpe:+7.3f} {r.gross_sharpe:+7.3f} {r.turn_yr:8.1f} "
                      f"{r.turn_ratio:6.2f} {r.avg_hold_days:7.2f} "
                      f"{r.turn_hold_days:6.2f} {r.dd:+7.3f} {r.ann:+8.2%} "
                      f"{r.d_net:+6.2f} {r.d_gross:+7.2f} {r.relief:+7.2f} "
                      f"{str(r.dominates):>18s}")

    # ---------------- offset diagnostics
    print("\n" + "=" * 88)
    print("DIAG (ii) — hold-arm offset dispersion (net Sharpe by offset)")
    print("=" * 88)
    off_rows = df[(df.row_type == "LOOK")
                  & df.note.fillna("").str.startswith("offset")]
    for _, r in off_rows.iterrows():
        print(f"  {r.book:16s} {r.config} {r.period:7s} median {r.net_sharpe:+.3f} | {r.note}")

    # ---------------- verdict
    print("\n" + "=" * 88)
    print("VERDICT (PREREG §7, mechanical)")
    print("=" * 88)
    band_cfgs = ["b05", "b10", "b15", "c25", "c50"]
    book_pass = {}
    for name, *_ in books:
        winners = []
        for c in band_cfgs:
            h1 = df[(df.book == name) & (df.period == "HALF-1") & (df.config == c)]
            h2 = df[(df.book == name) & (df.period == "HALF-2") & (df.config == c)]
            if len(h1) and len(h2) and h1.dominates.iloc[0] == "YES" \
                    and h2.dominates.iloc[0] == "YES":
                winners.append(c)
        book_pass[name] = winners
        print(f"  {name:16s} BOOK-PASS = {bool(winners)}   "
              f"configs dominating in BOTH halves: {winners or 'none'}")
    n_pass = sum(1 for v in book_pass.values() if v)
    verdict = "BANDING-ADOPTED" if n_pass >= 2 else "NOT-ADOPTED"
    print(f"\n  books passing: {n_pass}/3  ==>  VERDICT = {verdict}")

    pd.concat([df, pd.DataFrame(diag_rows)], ignore_index=True).to_csv(
        os.path.join(HERE, "results.csv"), index=False)
    print("\nDONE -> results.csv", flush=True)


if __name__ == "__main__":
    main()
