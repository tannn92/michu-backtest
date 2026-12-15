"""Event table + TIMELINESS features for `vn-earnings-timeliness-2026-09`.

The ONLY new data-layer code in this campaign. The event table itself, the PIT rule, the
sanity window, the surprise definitions and the session anchoring are IMPORTED from the
parent campaign (`vn-pead-2026-09/pead_data.py`); this module adds

  (1) the three frozen timeliness variants (PREREG §5) + the parent's S4 replication,
  (2) the firm's own habitual-earliness lag (the persistence probe, PREREG §11-P),
  (3) the profitability control (ROA, GP/A) the parent did not need.

PIT rules (inherited VERBATIM from `vnff_data.effective_date`, DATA.md §2c):
    a fiscal period becomes usable on the first session STRICTLY AFTER its effective date
    E = VCI `publish_date` (fiscal 2018Q1+). `created_date` is NEVER used. Every input to
    a timeliness value at event e is an announcement that happened at least ~1 year before
    e and whose own effective date is asserted to be STRICTLY EARLIER than e's.

Nothing here calls ``shift(-n)`` on a price. The only ``shift`` used on the EVENT table is
the parent's ``next_event_index`` (when does the firm report again -> the holding period
ends there, observable in real time).
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PEAD = os.path.abspath(os.path.join(HERE, "..", "vn-pead-2026-09"))
FF = os.path.abspath(os.path.join(HERE, "..", "vn-flow-fundamental-2026-09"))
for p in (PEAD, FF):
    if p not in sys.path:
        sys.path.insert(0, p)

import pead_data as pdta                                              # noqa: E402
import vnff_data as vd                                                # noqa: E402

# --- frozen constants (PREREG §5) ------------------------------------------
OWN_LOOKBACK_YEARS = 3        # prior fiscal years searched for the same quarter number
OWN_MIN_PRIORS = 1            # PRIMARY: >= 1 finite prior same-quarter publish lag
OWN_MIN_PRIORS_STRICT = 2     # declared sensitivity cell


# ---------------------------------------------------------------------------
def _profitability(sym: str, root: str = vd.FIN_ROOT) -> pd.DataFrame | None:
    """Per-period ROA and GP/A from the SAME statement rows the event table reads.

    Row `p` uses only periods <= p (TTM = rolling 4 discrete quarters, the store's
    quarters are discrete — DATA.md §2c). This is the profitability control of
    PREREG §11-C: 'early announcers are just the big profitable firms'.
    """
    fin = vd.read_financials(sym, root)
    if fin is None or fin.empty:
        return None
    g = vd.derive_fundamentals(fin)
    out = pd.DataFrame(index=g.index)
    out["symbol"] = sym
    out["roa"] = g["roa"]
    out["gpoa"] = g["gpoa"]
    out["npat_ttm"] = g["npat_ttm"]
    return out.reset_index()


def build_events(symbols, root: str = vd.FIN_ROOT, verbose: bool = True) -> pd.DataFrame:
    """Parent event table + the profitability control columns, one row per (sym, period)."""
    ev = pdta.build_events(symbols, root, verbose=verbose)
    prof = [x for x in (_profitability(s, root) for s in symbols) if x is not None]
    if prof:
        ev = ev.merge(pd.concat(prof, ignore_index=True), on=["symbol", "period"], how="left")
    else:
        ev["roa"] = np.nan
        ev["gpoa"] = np.nan
        ev["npat_ttm"] = np.nan
    return ev


# ---------------------------------------------------------------------------
def own_median_lag(ev: pd.DataFrame, min_priors: int = OWN_MIN_PRIORS,
                   lookback: int = OWN_LOOKBACK_YEARS) -> tuple[pd.Series, pd.Series, pd.Series]:
    """(own median lag, n priors used, the firm's own PREVIOUS-year T1) — all PIT.

    For event (symbol s, fiscal year y, quarter q) the reference set is s's own
    announcements of quarter q in fiscal years {y-1, ..., y-lookback} that
      * carry a real `publish_date` (a statutory-lag row has a CONSTANT fake lag of
        45/90 days and would poison the median), and
      * have an effective date STRICTLY EARLIER than this event's (asserted, not assumed).
    The value is the MEDIAN of their `lag_days`; NaN below `min_priors` of them.
    """
    e = ev[["symbol", "fyear", "quarter", "lag_days", "eff_date", "has_publish"]].copy()
    e["_i"] = np.arange(len(e))
    src = e[e["has_publish"].fillna(False) & np.isfinite(pd.to_numeric(e["lag_days"],
                                                                      errors="coerce"))]
    key = {}
    for sym, fy, q, lg, ed in zip(src["symbol"], src["fyear"], src["quarter"],
                                  src["lag_days"], src["eff_date"]):
        key[(sym, int(fy), int(q))] = (float(lg), pd.Timestamp(ed))

    med = np.full(len(e), np.nan)
    npri = np.zeros(len(e), dtype=int)
    prev_lag = np.full(len(e), np.nan)        # the firm's own lag one year earlier
    prev_med = np.full(len(e), np.nan)        # ... and ITS own median (for T1_lag1)
    for n, (sym, fy, q, ed) in enumerate(zip(e["symbol"], e["fyear"], e["quarter"],
                                             e["eff_date"])):
        if not isinstance(ed, pd.Timestamp) and pd.isna(ed):
            continue
        vals = []
        for k in range(1, lookback + 1):
            hit = key.get((sym, int(fy) - k, int(q)))
            if hit is None:
                continue
            lg, ed_prior = hit
            if pd.isna(ed_prior) or pd.isna(ed) or ed_prior >= ed:
                continue                       # PIT guard: prior must be strictly earlier
            vals.append(lg)
            if k == 1:
                prev_lag[n] = lg
        npri[n] = len(vals)
        if len(vals) >= min_priors:
            med[n] = float(np.median(vals))
        # the median that WAS available to the previous-year event (for T1_lag1)
        vals2 = []
        for k in range(2, lookback + 2):
            hit = key.get((sym, int(fy) - k, int(q)))
            if hit is None:
                continue
            vals2.append(hit[0])
        if len(vals2) >= min_priors:
            prev_med[n] = float(np.median(vals2))
    return (pd.Series(med, index=ev.index), pd.Series(npri, index=ev.index),
            pd.Series(prev_lag - prev_med, index=ev.index))


def pool_median_lag_parent(ev: pd.DataFrame, in_pool: np.ndarray) -> pd.Series:
    """The PARENT campaign's S4 reference, replicated bit-for-bit.

    `vn-pead-2026-09/harness.py` lines 200-208: median `lag_days` of POOL events grouped by
    (calendar year of the signal session, fiscal quarter number), shifted forward one
    calendar year. NOTE this is a POOL median, not the firm's own history — which is why
    this campaign's T1 is a different signal and the parent's S4 is replicated separately.
    """
    e = ev.copy()
    e["ann_year"] = e["t"].dt.year
    med = (e[in_pool].groupby(["ann_year", "quarter"])["lag_days"].median()
           .rename("med_lag_pool").reset_index())
    med["ann_year"] = med["ann_year"] + 1
    e = e.merge(med, on=["ann_year", "quarter"], how="left")
    return pd.Series(e["med_lag_pool"].to_numpy(), index=ev.index)


def add_timeliness(ev: pd.DataFrame, in_pool: np.ndarray,
                   min_priors: int = OWN_MIN_PRIORS) -> pd.DataFrame:
    """Attach T1 / T2raw / T3 inputs / S4_parent / T1_lag1. HIGH = EARLY everywhere."""
    ev = ev.copy()
    med, npri, t1_lag1 = own_median_lag(ev, min_priors=min_priors)
    ev["own_med_lag"] = med
    ev["own_n_priors"] = npri
    ev["T1"] = -(pd.to_numeric(ev["lag_days"], errors="coerce") - med)
    ev["T1_lag1"] = t1_lag1                       # habitual earliness, no current-event info
    ev["T2raw"] = -pd.to_numeric(ev["lag_days"], errors="coerce")   # ranked WITHIN the period
    ev["S4_parent"] = -(pd.to_numeric(ev["lag_days"], errors="coerce")
                        - pool_median_lag_parent(ev, in_pool))
    return ev
