"""HL franchise extension — cross-sectional SMA200 long/flat study (see PREREG.md).

Rebuilds full-history close/volume panels from the listing-drift kline cache, funding
from the carry campaign's bf panel, and runs the pre-registered grid. Outputs → out/.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
KL = HERE.parent / "listing-drift" / "scratch" / "klines_1d"
SP = Path("<tmp>"
          "9a150e0d-312d-4b95-8147-c9e0aa329386/scratchpad")
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)

COST = 6.5e-4
BAND = 0.20
TRAIN = ("2021-01-01", "2023-12-31")
TEST = ("2024-01-01", "2026-08-25")
END = "2026-08-25"          # drop the possibly-partial final bar


def build_panels() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Full-history close + quote-volume panels from the kline cache."""
    closes, vols = {}, {}
    for f in sorted(KL.glob("*.json")):
        sym = f.stem
        k = json.loads(f.read_text())
        if not k:
            continue
        idx = pd.to_datetime([r[0] for r in k], unit="ms")
        closes[sym] = pd.Series([float(r[4]) for r in k], index=idx)
        vols[sym] = pd.Series([float(r[6]) for r in k], index=idx)
    bc = pd.DataFrame(closes).sort_index().loc[:END]
    bv = pd.DataFrame(vols).sort_index().loc[:END]
    return bc, bv


def hl_basemap() -> set[str]:
    """Binance base symbols that map to a live (non-delisted) HL perp today."""
    meta = json.loads((SP / "hlmeta.json").read_text())
    if isinstance(meta, list):  # metaAndAssetCtxs response: [meta, assetCtxs]
        meta = next(m for m in meta if isinstance(m, dict) and "universe" in m)
    live = {u["name"] for u in meta["universe"] if not u.get("isDelisted")}
    # k-prefix family + renames (Binance base -> HL name)
    special = {"1000PEPE": "kPEPE", "1000BONK": "kBONK", "1000SHIB": "kSHIB",
               "1000FLOKI": "kFLOKI", "1000LUNC": "kLUNC", "1000000MOG": None,
               "NEIRO": "kNEIRO", "RNDR": "RENDER", "1000SATS": None,
               "1000RATS": None, "1000XEC": None, "1000000BOB": None,
               "1000CAT": None, "1000CHEEMS": None, "1000WHY": None,
               "1000BTTC": None, "1000000AIDOGE": None, "1MBABYDOGE": None}
    bases = set()
    for b in list(live):
        bases.add(b)
    mapped = set()
    # return the set of BINANCE bases considered HL-listable
    def check(base: str) -> bool:
        if base in special:
            t = special[base]
            return t is not None and t in live
        return base in live
    return live, special, check


def run_book(pos_target: pd.DataFrame, ret: pd.DataFrame,
             fund: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Daily loop with the 20% rebalance band. Returns (net_pnl, cost, funding_pnl)."""
    dates = pos_target.index
    cols = pos_target.columns
    tgt = pos_target.values
    r = ret.reindex(dates)[cols].values
    fd = fund.reindex(dates)[cols].fillna(0.0).values
    n = len(dates)
    held = np.zeros(len(cols))
    pnl = np.zeros(n)
    costs = np.zeros(n)
    fpnl = np.zeros(n)
    for t in range(n):
        tg = tgt[t].copy()
        tg[np.isnan(tg)] = 0.0
        # band: trade when target==0 (flatten) or |diff| > 20% of target
        diff = tg - held
        trade_mask = (tg == 0) & (held != 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            relative = np.abs(diff) > BAND * np.abs(tg)
        trade_mask |= (tg != 0) & relative
        traded = np.abs(diff[trade_mask]).sum()
        held = np.where(trade_mask, tg, held)
        # force-flat on missing return (delist/gap): close at prior value, no pnl
        dead = np.isnan(r[t]) & (held != 0)
        if dead.any():
            traded += np.abs(held[dead]).sum()
            held[dead] = 0.0
        day_ret = np.where(np.isnan(r[t]), 0.0, r[t])
        c = traded * COST
        f = float((held * fd[t]).sum())
        pnl[t] = float((held * day_ret).sum()) - c - f
        costs[t] = c
        fpnl[t] = f
    return (pd.Series(pnl, index=dates), pd.Series(costs, index=dates),
            pd.Series(fpnl, index=dates))


def metrics(pnl: pd.Series, sl: slice, costs=None, fund=None) -> dict:
    p = pnl.loc[sl]
    if not len(p):
        return {}
    eq = (1 + p).cumprod()
    yrs = len(p) / 365.0
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    dd = float((eq / eq.cummax() - 1).min())
    sd = p.std()
    wk = (1 + p).resample("W").prod() - 1
    out = {"ann_ret": float(cagr), "sharpe": float(p.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0,
           "maxdd": dd, "mar": float(cagr / abs(dd)) if dd else np.nan,
           "worst_wk": float(wk.min())}
    if fund is not None:
        out["funding_drag_ann"] = float(fund.loc[sl].sum() / yrs)
    if costs is not None:
        out["cost_ann"] = float(costs.loc[sl].sum() / yrs)
    return out


def main() -> None:
    bc, bv = build_panels()
    bf = pd.read_parquet(SP / "bf.parquet").loc[:END]
    bf.columns = [c.lstrip("*") for c in bf.columns]
    bf = bf.reindex(columns=bc.columns)

    ret = bc.pct_change(fill_method=None)
    sma = bc.rolling(200, min_periods=200).mean()
    sig = (bc > sma).astype(float).where(sma.notna() & bc.notna(), 0.0)
    adv = bv.rolling(30, min_periods=10).mean()
    vol30 = ret.rolling(30, min_periods=20).std()
    obs = bc.notna().cumsum()          # age in observed bars

    live, special, is_hl = hl_basemap()
    base_of = {s: s[:-4] for s in bc.columns}  # strip USDT
    hl_ok = {s for s in bc.columns if is_hl(base_of[s])}
    unmapped = sorted({base_of[s] for s in bc.columns} - {base_of[s] for s in hl_ok}
                      - set(k for k in special))[:0]
    print(f"panel {bc.shape}; HL-listable {len(hl_ok)}/{len(bc.columns)}")
    fund_cov = bf.loc["2021":].notna() & sig.loc["2021":].astype(bool)
    print("funding coverage on held-eligible days:",
          round(float(bf.loc['2021':].notna().values.sum() / max(bc.loc['2021':].notna().values.sum(),1)), 3))

    dates = bc.loc["2021-01-01":END].index
    mondays = [d for d in dates if d.weekday() == 0]

    def build_targets(N: int, iv: bool, hl_filter: bool, min_age: int = 200,
                      exclude: set[str] = frozenset()) -> pd.DataFrame:
        w = pd.DataFrame(0.0, index=dates, columns=bc.columns)
        cur = None
        rebal = set(mondays)
        for d in dates:
            if cur is None or d in rebal:
                el = bc.columns[(sma.loc[:d].iloc[-1].notna())
                                & bc.loc[:d].iloc[-1].notna()
                                & adv.loc[:d].iloc[-1].notna()
                                & (obs.loc[:d].iloc[-1] >= min_age)]
                el = [s for s in el if s not in exclude]
                if hl_filter:
                    el = [s for s in el if s in hl_ok]
                top = adv.loc[:d].iloc[-1][el].nlargest(N).index
                if iv:
                    v = vol30.loc[:d].iloc[-1][top]
                    inv = (1 / v).replace([np.inf, -np.inf], np.nan).fillna(0)
                    cur = (inv / inv.sum()) if inv.sum() > 0 else None
                else:
                    cur = pd.Series(1 / len(top), index=top) if len(top) else None
            if cur is not None:
                w.loc[d, cur.index] = cur.values
        # position for day t = weights_t x sig_{t-1}
        return (w * sig.shift(1).reindex(dates).fillna(0.0))

    def single(symbols: dict[str, float]) -> pd.DataFrame:
        w = pd.DataFrame(0.0, index=dates, columns=bc.columns)
        for s, wt in symbols.items():
            w[s] = wt
        return w * sig.shift(1).reindex(dates).fillna(0.0)

    tr = slice(*TRAIN)
    te = slice(*TEST)
    rows = []

    def record(name: str, tgt: pd.DataFrame):
        pnl, c, f = run_book(tgt, ret, bf)
        gross = float(tgt.loc[slice(*TEST)].sum(axis=1).mean())
        to = float(np.abs(tgt.diff().fillna(0)).sum(axis=1).loc[slice(*TEST)].sum()
                   / (len(tgt.loc[slice(*TEST)]) / 365))
        for label, sl in (("TRAIN", tr), ("TEST", te)):
            m = metrics(pnl, sl, c, f)
            rows.append({"cell": name, "period": label, **m,
                         "gross_te": gross, "turnover_te": to})
        yearly = (1 + pnl).resample("YE").prod() - 1
        rows.append({"cell": name, "period": "BY-YEAR",
                     **{str(k.year): round(float(v), 4) for k, v in yearly.items()}})
        return pnl

    # benchmarks
    record("bench:ETH-only", single({"ETHUSDT": 1.0}))
    record("bench:BTC+ETH", single({"BTCUSDT": 0.5, "ETHUSDT": 0.5}))
    record("bench:majors5", single({s: 0.2 for s in
                                    ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]}))
    bh = pd.DataFrame(0.0, index=dates, columns=bc.columns); bh["BTCUSDT"] = 1.0
    pnl_bh, cb, fb = run_book(bh, ret, bf)
    for label, sl in (("TRAIN", tr), ("TEST", te)):
        rows.append({"cell": "bench:BTC-hold", "period": label, **metrics(pnl_bh, sl, cb, fb)})

    # grid
    for N in (10, 20, 30):
        for iv in (False, True):
            for hlf in (True, False):
                name = f"N{N}-{'IV' if iv else 'EW'}-HL{'on' if hlf else 'off'}"
                record(name, build_targets(N, iv, hlf))
    # robustness + LOO on primary
    record("primary-age365", build_targets(20, True, True, min_age=365))
    record("primary-altsonly", build_targets(20, True, True,
                                             exclude={"BTCUSDT", "ETHUSDT", "SOLUSDT"}))

    df = pd.DataFrame(rows)
    df.to_csv(OUT / "results.csv", index=False)
    show = df[df.period.isin(["TRAIN", "TEST"])]
    cols = ["cell", "period", "ann_ret", "sharpe", "maxdd", "mar", "worst_wk",
            "funding_drag_ann", "cost_ann", "gross_te", "turnover_te"]
    with pd.option_context("display.width", 200):
        print(show[cols].round(3).to_string(index=False))
    print("\nBY-YEAR rows written to results.csv")


if __name__ == "__main__":
    sys.exit(main())
