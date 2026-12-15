"""Alt-data layer for `vn-flow-fundamental-2026-09`: foreign flow + quarterly financials.

This is the ONLY new data-layer code in the campaign. Everything downstream (universe,
simulator, frictions, split, benchmarks, null) is imported unchanged from
`opus5-sweep-2026-08/vn-factors` + `vn-graveyard-transfer-2026-09`, so the frictions are
bit-identical to the two campaigns whose VN verdicts this one sits next to.

Two stores, two PIT rules (DATA.md §2c):

(A) `data_store/stock_vn_alt/foreign/<SYM>.parquet` — one row per SESSION THE SYMBOL
    TRADED, columns ts (ms, UTC-midnight), buy/sell/net vol+val (VND), `room` (shares
    still available to foreigners AFTER the session), `*_deal` (the negotiated/block
    slice, which is INCLUDED in the totals — measured: buy_vol_deal <= buy_vol on every
    row, 25-76% of buy_vol on days that have one).
    PIT: the number is stamped at the end of session t, i.e. it is known at the same
    instant as close_t. So a signal built from data through t is exactly as timely as one
    built from close_t, and the simulator's lag=1 fill (close of t+1) is clean. A
    `delay+1` cell in the battery re-runs everything one session later anyway.
    Reindexing rule: within [first_obs, last_obs] of a symbol's own foreign series, a
    session with no row means the symbol did not trade -> flow 0 (NOT ffill). Outside
    that range the value is NaN = "no data", never 0. `room` is a LEVEL -> ffill (limit
    10) inside the range.

(B) `data_store/stock_vn_alt/financials/<SYM>/{balance,income,cashflow,publish_dates}`
    — one row per fiscal quarter, values in VND, DISCRETE quarters (verified: VNM 2024
    net_sales 14.1+16.7+15.5+15.5 = 61.8k bn = the published FY24 revenue; CFO likewise),
    so TTM = rolling 4-quarter sum and no de-cumulation is needed.
    PIT: `publish_date` (VCI) is the real announcement date but exists only from 2018Q1.
    Before that the campaign uses the STATUTORY LAG: fiscal quarter end + 45 days for
    Q1/Q2/Q3 (30-day consolidated deadline + 15-day extension) and + 90 days for Q4
    (audited annual). `created_date` from VND is a bulk-load stamp and is NEVER used.
    A period becomes usable on the first session STRICTLY AFTER its effective date.
    Stored values are the latest restated version — a small, disclosed
    survivorship-of-restatement that no free VN source can remove.

`total_equity` (item 14400) is "TONG CONG NGUON VON" = total funding = total assets, NOT
book equity; `owners_equity` (14000) is book equity. Banks/brokers/insurers have no
`net_sales`/`gross_profit`, which is why every look that needs them declares a
non-financial universe (model_type 1/2/3).
"""
from __future__ import annotations

import glob
import os

import numpy as np
import pandas as pd

FOREIGN_ROOT = "data_store/stock_vn_alt/foreign"
FIN_ROOT = "data_store/stock_vn_alt/financials"

FFILL_LIMIT = 10                 # inherited from vn_store (room is a level)
PAR_VALUE_VND = 10_000.0         # VN statutory par -> shares = paid-in capital / par

# model_type buckets (DATA.md §2c). 1/2/3 = non-financial (TT202 forms),
# 89/90/91 = securities firms, 101/102/103 = banks, 411/412/413 = insurers.
NONFIN_MODELS = {1, 2, 3}
FIN_MODELS = {89, 90, 91, 101, 102, 103, 411, 412, 413}


# ===========================================================================
# (A) FOREIGN FLOW
# ===========================================================================
FOREIGN_FIELDS = ("net_val", "buy_val", "sell_val", "net_vol", "room",
                  "buy_val_deal", "sell_val_deal")


def load_foreign(calendar: pd.DatetimeIndex, symbols, root: str = FOREIGN_ROOT,
                 fields=FOREIGN_FIELDS, verbose: bool = True) -> dict:
    """-> {field: DataFrame[calendar x symbols]} + 'has_data' bool frame.

    `has_data[t, s]` is True on every session inside symbol s's own foreign-series range,
    which is what the universe screen uses. Flow fields are 0 inside the range on
    sessions with no row (the symbol did not trade -> no foreign trading happened) and
    NaN outside it.
    """
    flow = {f: {} for f in fields}
    has = {}
    n_missing = 0
    for s in symbols:
        p = os.path.join(root, f"{s}.parquet")
        if not os.path.exists(p):
            n_missing += 1
            continue
        try:
            d = pd.read_parquet(p)
        except Exception:
            n_missing += 1
            continue
        if d.empty or "ts" not in d.columns:
            n_missing += 1
            continue
        d = d.copy()
        d["dt"] = pd.to_datetime(d["ts"].astype("int64"), unit="ms")
        d = d.drop_duplicates("dt").sort_values("dt").set_index("dt")
        lo, hi = d.index[0], d.index[-1]
        win = calendar[(calendar >= lo) & (calendar <= hi)]
        if len(win) < 60:
            n_missing += 1
            continue
        inrange = pd.Series(True, index=win).reindex(calendar, fill_value=False)
        has[s] = inrange
        for f in fields:
            if f not in d.columns:
                continue
            v = pd.to_numeric(d[f], errors="coerce").reindex(win)
            if f == "room":                       # a LEVEL: carry it, do not zero it
                v = v.ffill(limit=FFILL_LIMIT)
            else:                                 # a FLOW: no row == no trading == 0
                v = v.fillna(0.0)
            flow[f][s] = v.reindex(calendar)

    cols = sorted(has)
    out = {f: pd.DataFrame(flow[f]).reindex(columns=cols, index=calendar) for f in fields}
    out["has_data"] = pd.DataFrame(has).reindex(columns=cols, index=calendar).fillna(False)
    if verbose:
        print(f"[vnff_data] foreign: {len(cols)} symbols loaded, {n_missing} without a "
              f"usable file (of {len(list(symbols))} asked)")
    return out


# ===========================================================================
# (B) QUARTERLY FINANCIALS
# ===========================================================================
def _period_end(period: str) -> pd.Timestamp:
    y, q = int(period[:4]), int(period[-1])
    return pd.Timestamp(year=y, month=3 * q, day=1) + pd.offsets.MonthEnd(0)


def effective_date(period: str, publish_date) -> pd.Timestamp:
    """When the market could first have acted on this period's numbers.

    `publish_date` (VCI, 2018Q1+) when present; otherwise the statutory lag
    (Q1/Q2/Q3 + 45d, Q4 + 90d) applied to the fiscal quarter end.
    """
    if publish_date is not None and pd.notna(publish_date):
        return pd.Timestamp(publish_date).normalize()
    q = int(period[-1])
    return _period_end(period) + pd.Timedelta(days=90 if q == 4 else 45)


def statutory_effective_date(period: str) -> pd.Timestamp:
    """The lag rule applied to EVERY period — the uniform-rule robustness variant."""
    q = int(period[-1])
    return _period_end(period) + pd.Timedelta(days=90 if q == 4 else 45)


BAL_ITEMS = ["total_assets", "owners_equity", "liabilities", "current_assets",
             "current_liabilities", "common_shares", "paid_in_capital", "inventories"]
INC_ITEMS = ["net_sales", "gross_profit", "net_profit_after_tax",
             "net_profit_after_tax_of_parent_company", "pretax_profit"]
CF_ITEMS = ["net_cashflow_from_operating_activities"]


def read_financials(sym: str, root: str = FIN_ROOT) -> pd.DataFrame | None:
    """One row per fiscal period with the items this campaign needs + effective dates."""
    d = os.path.join(root, sym)
    if not os.path.isdir(d):
        return None
    frames = {}
    for name, items in (("balance", BAL_ITEMS), ("income", INC_ITEMS),
                        ("cashflow", CF_ITEMS)):
        p = os.path.join(d, f"{name}.parquet")
        if not os.path.exists(p):
            continue
        try:
            df = pd.read_parquet(p)
        except Exception:
            continue
        if df.empty or "period" not in df.columns:
            continue
        keep = ["period", "model_type", "publish_date"]
        keep = [c for c in keep if c in df.columns]
        sub = df[keep + [c for c in items if c in df.columns]].copy()
        sub = sub.drop_duplicates("period", keep="last").set_index("period")
        frames[name] = sub
    if "balance" not in frames and "income" not in frames:
        return None

    idx = sorted(set().union(*[set(f.index) for f in frames.values()]))
    out = pd.DataFrame(index=pd.Index(idx, name="period"))
    for name, sub in frames.items():
        for c in sub.columns:
            if c in ("model_type", "publish_date"):
                col = f"{c}__{name}"
            else:
                col = c
            if col in out.columns:
                out[col] = out[col].fillna(sub[c].reindex(out.index))
            else:
                out[col] = sub[c].reindex(out.index)
    # model_type / publish_date: prefer income, then balance, then cashflow
    for base in ("model_type", "publish_date"):
        cands = [f"{base}__{n}" for n in ("income", "balance", "cashflow")
                 if f"{base}__{n}" in out.columns]
        if not cands:
            out[base] = np.nan
            continue
        s = out[cands[0]]
        for c in cands[1:]:
            s = s.where(s.notna(), out[c])
        out[base] = s
        out = out.drop(columns=[c for c in cands if c != base])
    out = out.sort_index()
    out["eff_date"] = [effective_date(p, out.loc[p, "publish_date"]) for p in out.index]
    out["eff_date_stat"] = [statutory_effective_date(p) for p in out.index]
    out["period_end"] = [_period_end(p) for p in out.index]
    return out


def _ttm(s: pd.Series, minp: int = 4) -> pd.Series:
    return s.rolling(4, min_periods=minp).sum()


def _avg2(s: pd.Series) -> pd.Series:
    """Average of the current and the year-ago balance (Piotroski/Novy-Marx denominator)."""
    return (s + s.shift(4)) / 2.0


def derive_fundamentals(fin: pd.DataFrame) -> pd.DataFrame:
    """Per-period fundamental quantities. Row p uses ONLY periods <= p.

    Everything flow-like is TTM (4 discrete quarters); everything stock-like is the
    period-end balance. `shares` comes from paid-in capital / par 10,000 VND.
    """
    f = fin
    g = pd.DataFrame(index=f.index)
    ta = f.get("total_assets")
    g["total_assets"] = ta
    g["owners_equity"] = f.get("owners_equity")
    g["liabilities"] = f.get("liabilities")
    g["current_assets"] = f.get("current_assets")
    g["current_liabilities"] = f.get("current_liabilities")
    shares_src = f.get("common_shares")
    pic = f.get("paid_in_capital")
    if shares_src is None:
        shares_src = pic
    elif pic is not None:
        shares_src = shares_src.where(shares_src.notna() & (shares_src > 0), pic)
    g["shares"] = (shares_src / PAR_VALUE_VND) if shares_src is not None else np.nan

    npat = f.get("net_profit_after_tax_of_parent_company")
    npat_all = f.get("net_profit_after_tax")
    if npat is None:
        npat = npat_all
    elif npat_all is not None:
        npat = npat.where(npat.notna(), npat_all)
    g["npat_ttm"] = _ttm(npat) if npat is not None else np.nan
    g["sales_ttm"] = _ttm(f["net_sales"]) if "net_sales" in f else np.nan
    g["gp_ttm"] = _ttm(f["gross_profit"]) if "gross_profit" in f else np.nan
    cfo = f.get("net_cashflow_from_operating_activities")
    g["cfo_ttm"] = _ttm(cfo) if cfo is not None else np.nan

    avg_ta = _avg2(ta) if ta is not None else None
    g["avg_ta"] = avg_ta
    with np.errstate(divide="ignore", invalid="ignore"):
        g["roa"] = g["npat_ttm"] / avg_ta if avg_ta is not None else np.nan
        g["gpoa"] = g["gp_ttm"] / ta if ta is not None else np.nan
        g["accrual"] = ((g["npat_ttm"] - g["cfo_ttm"]) / avg_ta) if avg_ta is not None else np.nan
        g["lever"] = g["liabilities"] / ta if ta is not None else np.nan
        g["curratio"] = g["current_assets"] / g["current_liabilities"]
        g["gmargin"] = g["gp_ttm"] / g["sales_ttm"]
        g["asset_turn"] = g["sales_ttm"] / avg_ta if avg_ta is not None else np.nan

    # --- Piotroski F-score, 9 binary signals, all YoY (4-quarter) comparisons ------
    prof = [(g["roa"] > 0), (g["cfo_ttm"] > 0), (g["roa"] > g["roa"].shift(4)),
            (g["cfo_ttm"] > g["npat_ttm"])]
    lev = [(g["lever"] < g["lever"].shift(4)),
           (g["curratio"] > g["curratio"].shift(4)),
           (g["shares"] <= g["shares"].shift(4) * 1.0001)]
    eff = [(g["gmargin"] > g["gmargin"].shift(4)),
           (g["asset_turn"] > g["asset_turn"].shift(4))]
    parts, ok = [], []
    for s in prof + lev + eff:
        parts.append(s.astype(float))
        ok.append(s.notna())
    # a signal whose inputs are NaN must not silently score 0 -> require >= 7 of 9
    comp = pd.concat(parts, axis=1)
    have = pd.concat([g["roa"].notna(), g["cfo_ttm"].notna(),
                      g["roa"].shift(4).notna(), g["npat_ttm"].notna(),
                      g["lever"].shift(4).notna(), g["curratio"].notna()
                      & g["curratio"].shift(4).notna(), g["shares"].shift(4).notna(),
                      g["gmargin"].notna() & g["gmargin"].shift(4).notna(),
                      g["asset_turn"].notna() & g["asset_turn"].shift(4).notna()],
                     axis=1)
    n_ok = have.sum(axis=1)
    raw = (comp.where(have.to_numpy())).sum(axis=1)
    # rescale a partially-computable score to the 0-9 scale, refuse below 7 inputs
    g["fscore_n"] = n_ok
    g["fscore"] = np.where(n_ok >= 7, raw * 9.0 / n_ok.replace(0, np.nan), np.nan)
    return g


FUND_COLS = ["total_assets", "owners_equity", "shares", "npat_ttm", "sales_ttm",
             "gp_ttm", "cfo_ttm", "roa", "gpoa", "accrual", "fscore", "fscore_n"]


def load_fundamentals(calendar: pd.DatetimeIndex, symbols, root: str = FIN_ROOT,
                      statutory_only: bool = False, verbose: bool = True) -> dict:
    """-> {col: DataFrame[calendar x symbols]} of the LATEST fundamental usable at t.

    "Usable at t" = the period's effective date is STRICTLY BEFORE session t, so the
    number was public before the session whose close the signal reads. Also returns
    `is_nonfin` (bool frame) and `age_days` (staleness of the number in use).
    """
    key = "eff_date_stat" if statutory_only else "eff_date"
    frames = {c: {} for c in FUND_COLS}
    nonfin, age = {}, {}
    n_missing = 0
    for s in symbols:
        fin = read_financials(s, root)
        if fin is None or fin.empty:
            n_missing += 1
            continue
        g = derive_fundamentals(fin)
        eff = pd.to_datetime(fin[key])
        order = np.argsort(eff.to_numpy())
        eff_s = eff.to_numpy()[order]
        # for each session, the index of the last period effective STRICTLY before it
        pos = np.searchsorted(eff_s, calendar.to_numpy(), side="left") - 1
        valid = pos >= 0
        if not valid.any():
            n_missing += 1
            continue
        mt = pd.to_numeric(fin["model_type"], errors="coerce").to_numpy()[order]
        take = np.where(valid, pos, 0)
        for c in FUND_COLS:
            v = g[c].to_numpy(dtype=float)[order]
            frames[c][s] = pd.Series(np.where(valid, v[take], np.nan), index=calendar)
        mtv = mt[take]
        nonfin[s] = pd.Series(np.where(valid, np.isin(mtv, list(NONFIN_MODELS)), False),
                              index=calendar)
        eff_used = eff_s[take]
        age[s] = pd.Series(np.where(valid,
                                    (calendar.to_numpy() - eff_used) / np.timedelta64(1, "D"),
                                    np.nan), index=calendar)

    cols = sorted(nonfin)
    out = {c: pd.DataFrame(frames[c]).reindex(columns=cols, index=calendar)
           for c in FUND_COLS}
    out["is_nonfin"] = pd.DataFrame(nonfin).reindex(columns=cols, index=calendar).fillna(False)
    out["age_days"] = pd.DataFrame(age).reindex(columns=cols, index=calendar)
    if verbose:
        print(f"[vnff_data] financials: {len(cols)} symbols loaded, {n_missing} without "
              f"usable statements (of {len(list(symbols))} asked); "
              f"PIT rule = {'STATUTORY LAG for every period' if statutory_only else 'publish_date (2018Q1+) else statutory lag'}")
    return out


# ===========================================================================
# CLI — data facts only (no signal, no return)
# ===========================================================================
if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.abspath("research/opus5-sweep-2026-08/vn-factors"))
    sys.path.insert(0, os.path.abspath("research/vn-graveyard-transfer-2026-09"))
    import vn_factors as vf                                          # noqa: E402
    from run_factors import Study                                    # noqa: E402

    scratch = sys.argv[1]
    st = Study(scratch)
    uni = st.universe("M", vf.HIST_MOM)
    names = sorted({s for v in uni.values() for s in v})
    fo = load_foreign(st.cal, names)
    fu = load_fundamentals(st.cal, names)
    print("foreign has_data share of monthly top-100, by year:")
    cov = pd.Series({d: np.mean([bool(fo["has_data"].loc[d, s])
                                 if s in fo["has_data"].columns else False for s in v])
                     for d, v in uni.items()})
    print("  " + " ".join(f"{y}:{v:.0%}" for y, v in cov.groupby(cov.index.year).mean().items()))
    for col in ("gpoa", "fscore", "accrual", "owners_equity", "shares"):
        c2 = pd.Series({d: np.mean([bool(np.isfinite(fu[col].loc[d, s]))
                                    if s in fu[col].columns else False for s in v])
                        for d, v in uni.items()})
        print(f"{col:14s} " + " ".join(f"{y}:{v:.0%}"
                                       for y, v in c2.groupby(c2.index.year).mean().items()))
