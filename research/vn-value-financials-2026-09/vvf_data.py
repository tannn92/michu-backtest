"""Data layer for `vn-value-financials-2026-09`: the PIT financial-sector pool.

Nothing here computes a signal->return number. Everything price-side is imported from
`vn-graveyard-transfer-2026-09/vn_store.py` and everything fundamental-side from
`vn-flow-fundamental-2026-09/vnff_data.py` (PIT rules, TTM convention, share count from
paid-in capital / par 10,000) so this campaign's frictions and its PIT clock are
bit-identical to the two campaigns whose verdicts it sits next to.

Three declared differences vs the parents (PREREG §3):

 1. **The calendar is clipped at 2026-08-28.** The price store was refreshed on 2026-09-05
    and now carries VNINDEX to 2026-09-04 while every equity still ends 2026-08-28 (the
    `hlbot.vn` signal tool refreshes the index alone). Because `vn_store.build_panel` takes
    the session calendar FROM VNINDEX, leaving it alone would append four index-only
    sessions on which no stock has a print. The panel is therefore truncated to
    `CAL_END = 2026-08-28`, the last bar every previous VN campaign used.

 2. **`is_fin` is an explicit PIT frame, not `~is_nonfin`.** `vnff_data.load_fundamentals`
    exposes `is_nonfin` = model_type in {1,2,3}; its complement also contains every symbol
    whose model_type is missing. Here the sector is read positively from the PIT
    model_type: BANK {101,102,103}, BROKER {89,90,91}, INSURER {411,412,413}.

 3. **Bank-form items.** Banks have no `net_sales`/`gross_profit`; the quality controls
    need `total_operating_income` (421701), `interest_income` (421900) and
    `provision_for_credit_risk` (422900), which `vnff_data.BAL/INC_ITEMS` does not read.
    They are read here with the same `read_financials` machinery, TTM-summed, and joined
    on the same effective-date clock.

`model_type` differs BY STATEMENT for the same firm (a bank is 101 on the balance sheet,
102 on the income statement, 103 on the cash-flow); `read_financials` prefers income, then
balance, then cash-flow, so all three codes must be in the bucket - they are.
"""
from __future__ import annotations

import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
GY = os.path.abspath(os.path.join(HERE, "..", "vn-graveyard-transfer-2026-09"))
FF = os.path.abspath(os.path.join(HERE, "..", "vn-flow-fundamental-2026-09"))
for _p in (GY, FF):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import vn_store                                                       # noqa: E402
import vnff_data as vd                                                # noqa: E402

CAL_END = pd.Timestamp("2026-08-28")

BANK = {101, 102, 103}
BROKER = {89, 90, 91}
INSURER = {411, 412, 413}
FIN_MODELS = BANK | BROKER | INSURER
SECTOR_OF = {}
for _c in BANK:
    SECTOR_OF[_c] = "BANK"
for _c in BROKER:
    SECTOR_OF[_c] = "BROKER"
for _c in INSURER:
    SECTOR_OF[_c] = "INSURER"

# State / state-parent financials. FROZEN in PREREG §11 ("a LIST, not a live cap table,
# coarse and disclosed"): SBV-majority banks, state-linked banks, and insurers/brokers whose
# controlling shareholder is a state group.
SOE_FIN = {"VCB", "CTG", "BID", "AGR", "MBB", "LPB", "SGB",
           "BVH", "BIC", "BMI", "VNR", "MIG", "PGI"}

# --- bank-form income items (DATA.md §2c) ----------------------------------
BANK_INC_ITEMS = ["total_operating_income", "interest_income",
                  "provision_for_credit_risk",
                  "net_profit_from_operating_activities_before_provision_for_credit_risk"]


# ===========================================================================
def build_panel(scratch: str, rebuild: bool = False) -> dict:
    """`vn_store` panel with the calendar clipped at CAL_END, cached as panel.pkl."""
    os.makedirs(scratch, exist_ok=True)
    cache = os.path.join(scratch, "panel.pkl")
    if os.path.exists(cache) and not rebuild:
        with open(cache, "rb") as fh:
            return pickle.load(fh)
    p = vn_store.build_panel(vn_store.STORE)
    cal = p["calendar"]
    keep = cal[cal <= CAL_END]
    n_drop = len(cal) - len(keep)
    for k, v in list(p.items()):
        if isinstance(v, pd.DataFrame):
            p[k] = v.loc[keep]
        elif isinstance(v, pd.Series):
            p[k] = v[v.index <= CAL_END]
    p["calendar"] = keep
    p["n_sessions_dropped_after_cal_end"] = n_drop
    print(f"[vvf_data] calendar clipped at {CAL_END.date()}: dropped {n_drop} "
          f"index-only sessions; panel {p['close'].shape}")
    with open(cache, "wb") as fh:
        pickle.dump(p, fh, protocol=4)
    return p


# ===========================================================================
def _read_extra(sym: str) -> pd.DataFrame | None:
    """Bank-form income items on the same period index + effective dates."""
    d = os.path.join(vd.FIN_ROOT, sym)
    p = os.path.join(d, "income.parquet")
    if not os.path.exists(p):
        return None
    try:
        df = pd.read_parquet(p)
    except Exception:
        return None
    if df.empty or "period" not in df.columns:
        return None
    cols = [c for c in BANK_INC_ITEMS if c in df.columns]
    if not cols:
        return None
    sub = df[["period"] + cols].drop_duplicates("period", keep="last").set_index("period")
    return sub.sort_index()


def load_sector_and_bankitems(calendar: pd.DatetimeIndex, symbols,
                              statutory_only: bool = False,
                              verbose: bool = True) -> dict:
    """-> PIT frames: sector code, is_fin/is_bank/is_broker/is_insurer, bank TTM items.

    Same "usable at t" rule as `vnff_data.load_fundamentals`: the period's effective date
    must be STRICTLY BEFORE session t.
    """
    key = "eff_date_stat" if statutory_only else "eff_date"
    mt_f, toi, ii, prov, roe = {}, {}, {}, {}, {}
    n_ok = 0
    for s in symbols:
        fin = vd.read_financials(s)
        if fin is None or fin.empty or "model_type" not in fin.columns:
            continue
        eff = pd.to_datetime(fin[key])
        order = np.argsort(eff.to_numpy())
        eff_s = eff.to_numpy()[order]
        pos = np.searchsorted(eff_s, calendar.to_numpy(), side="left") - 1
        valid = pos >= 0
        if not valid.any():
            continue
        take = np.where(valid, pos, 0)
        mt = pd.to_numeric(fin["model_type"], errors="coerce").to_numpy()[order]
        mt_f[s] = pd.Series(np.where(valid, mt[take], np.nan), index=calendar)
        n_ok += 1

        # PREREG §5-V2: roe_ttm = npat_parent_TTM / avg(owners_equity_t, owners_equity_{t-4q})
        g = vd.derive_fundamentals(fin)
        oe = fin.get("owners_equity")
        if oe is not None:
            avg_oe = (oe + oe.shift(4)) / 2.0
            with np.errstate(divide="ignore", invalid="ignore"):
                r = g["npat_ttm"] / avg_oe.where(avg_oe > 0)
            rv = r.to_numpy(dtype=float)[order]
            roe[s] = pd.Series(np.where(valid, rv[take], np.nan), index=calendar)
        ex = _read_extra(s)
        if ex is None:
            continue
        ex = ex.reindex(fin.index)
        for name, store in (("total_operating_income", toi),
                            ("interest_income", ii),
                            ("provision_for_credit_risk", prov)):
            if name not in ex.columns:
                continue
            v = pd.to_numeric(ex[name], errors="coerce")
            v = v.rolling(4, min_periods=4).sum().to_numpy(dtype=float)[order]  # TTM
            store[s] = pd.Series(np.where(valid, v[take], np.nan), index=calendar)

    cols = sorted(mt_f)
    mtF = pd.DataFrame(mt_f).reindex(columns=cols, index=calendar)
    out = dict(model_type=mtF)
    out["is_fin"] = mtF.isin(list(FIN_MODELS))
    out["is_bank"] = mtF.isin(list(BANK))
    out["is_broker"] = mtF.isin(list(BROKER))
    out["is_insurer"] = mtF.isin(list(INSURER))
    for name, store in (("toi_ttm", toi), ("intinc_ttm", ii), ("prov_ttm", prov),
                        ("roe_ttm", roe)):
        out[name] = pd.DataFrame(store).reindex(columns=cols, index=calendar)
    if verbose:
        print(f"[vvf_data] sector frames: {n_ok} symbols with a PIT model_type; "
              f"bank-form items on {out['toi_ttm'].notna().any().sum()} symbols")
    return out


def sector_label(mt: float) -> str:
    if not np.isfinite(mt):
        return "NA"
    return SECTOR_OF.get(int(mt), "NONFIN" if int(mt) in (1, 2, 3) else "OTHER")


# ===========================================================================
if __name__ == "__main__":
    scratch = sys.argv[1]
    p = build_panel(scratch, rebuild=("--rebuild" in sys.argv))
    c = p["close"]
    print(f"panel symbols={c.shape[1]} sessions={c.shape[0]} "
          f"{c.index[0].date()}..{c.index[-1].date()}")
