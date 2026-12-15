"""Event table for `vn-pead-2026-09`: one row per (symbol, fiscal period) announcement.

This is the ONLY new data-layer code in the campaign. Everything else — the price panel,
the PIT liquidity universe, the simulator, the frictions, the split, the null machinery —
is imported unchanged from the three incumbent VN campaigns, so this campaign's frictions
are bit-identical to the VN verdicts it sits next to.

PIT rule (inherited VERBATIM from `vnff_data.effective_date`, DATA.md §2c):
    a fiscal period's numbers become usable on the first session STRICTLY AFTER its
    effective date E, where E = VCI `publish_date` when present (2018Q1+) and otherwise
    the statutory lag (Q1/Q2/Q3 + 45 days, Q4 + 90 days). `created_date` is NEVER used.

Anchor / entry convention (PREREG §5):
    a = last session <= E              (the "announcement session")
    t = first session  > E   (== a+1)  (the SIGNAL session: the rank is computed at its
                                        close, from data through its close)
    f = t + 1                          (the FILL session — the simulator's lag=1)

Stored fundamentals are the LATEST restated version. That is a declared, undismissable
restatement-survivorship (no free VN source carries the as-first-reported vintage).
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
FF = os.path.abspath(os.path.join(HERE, "..", "vn-flow-fundamental-2026-09"))
if FF not in sys.path:
    sys.path.insert(0, FF)

import vnff_data as vd                                               # noqa: E402

PUBLISH_ERA_START = pd.Timestamp("2018-01-01")   # first fiscal period with publish_date
MIN_PRIOR_DIFFS = 6                              # of the prior 8 seasonal differences
N_PRIOR_DIFFS = 8


# ---------------------------------------------------------------------------
def _period_grid(periods) -> pd.Index:
    """Complete YYYYQn grid between the first and last period seen (no gaps).

    A missing quarter must become a NaN row, never silently shift the seasonal
    difference by one quarter — that is the classic way a SUE study fabricates news.
    """
    ps = sorted(periods)
    y0, q0 = int(ps[0][:4]), int(ps[0][-1])
    y1, q1 = int(ps[-1][:4]), int(ps[-1][-1])
    out = []
    y, q = y0, q0
    while (y, q) <= (y1, q1):
        out.append(f"{y}Q{q}")
        q += 1
        if q == 5:
            y, q = y + 1, 1
    return pd.Index(out, name="period")


def _seasonal_sue(x: pd.Series) -> tuple[pd.Series, pd.Series]:
    """(SUE, sigma) for a per-period series on a complete quarterly grid.

    d_q   = x_q - x_{q-4}
    sig_q = std of {d_{q-1} .. d_{q-8}}, at least MIN_PRIOR_DIFFS finite      (STRICTLY
            prior quarters only -> the scale never uses the quarter being scored)
    SUE_q = d_q / sig_q
    """
    d = x - x.shift(4)
    sig = d.shift(1).rolling(N_PRIOR_DIFFS, min_periods=MIN_PRIOR_DIFFS).std()
    sig = sig.where(sig > 0)
    return d / sig, sig


def symbol_events(sym: str, root: str = vd.FIN_ROOT) -> pd.DataFrame | None:
    """One row per fiscal period of one symbol, with the frozen surprise inputs."""
    fin = vd.read_financials(sym, root)
    if fin is None or fin.empty:
        return None
    grid = _period_grid(fin.index)
    f = fin.reindex(grid)

    npat = f.get("net_profit_after_tax_of_parent_company")
    npat_all = f.get("net_profit_after_tax")
    if npat is None:
        npat = npat_all
    elif npat_all is not None:
        npat = npat.where(npat.notna(), npat_all)
    sales = f.get("net_sales")
    ta = f.get("total_assets")

    g = pd.DataFrame(index=grid)
    g["symbol"] = sym
    g["model_type"] = pd.to_numeric(f.get("model_type"), errors="coerce")
    g["npat"] = npat
    g["sales"] = sales
    g["total_assets"] = ta
    # PIT share count for the log-mcap control (PREREG §11-C4): the event's OWN report.
    # Same rule as vnff_data.derive_fundamentals -> paid-in capital / par 10,000 VND.
    sh = f.get("common_shares")
    pic = f.get("paid_in_capital")
    if sh is None:
        sh = pic
    elif pic is not None:
        sh = sh.where(sh.notna() & (sh > 0), pic)
    g["shares"] = (sh / vd.PAR_VALUE_VND) if sh is not None else np.nan
    g["owners_equity"] = f.get("owners_equity")
    g["avg_ta"] = (ta + ta.shift(4)) / 2.0 if ta is not None else np.nan

    sue, sig = _seasonal_sue(npat) if npat is not None else (np.nan, np.nan)
    g["sue"] = sue
    g["sue_sigma"] = sig
    if sales is not None:
        rsue, rsig = _seasonal_sue(sales)
        g["rsue"] = rsue
        g["rsue_sigma"] = rsig
    else:
        g["rsue"] = np.nan
        g["rsue_sigma"] = np.nan
    # scale variant (sensitivity only): profit surprise scaled by average total assets
    dn = (npat - npat.shift(4)) if npat is not None else None
    g["sue_ta"] = (dn / g["avg_ta"].abs()) if dn is not None else np.nan

    # dates: publish_date -> effective date -> the statutory-only variant
    pub = pd.to_datetime(f.get("publish_date"), errors="coerce")
    g["publish_date"] = pub
    g["period_end"] = [vd._period_end(p) for p in grid]
    g["eff_date"] = [vd.effective_date(p, pub.get(p)) for p in grid]
    g["eff_date_stat"] = [vd.statutory_effective_date(p) for p in grid]
    g["has_publish"] = pub.notna()
    g["lag_days"] = (g["eff_date"] - g["period_end"]).dt.days
    g["quarter"] = [int(p[-1]) for p in grid]
    g["fyear"] = [int(p[:4]) for p in grid]
    g = g.reset_index()
    return g


def build_events(symbols, root: str = vd.FIN_ROOT, verbose: bool = True) -> pd.DataFrame:
    frames, n_missing = [], 0
    for s in symbols:
        g = symbol_events(s, root)
        if g is None:
            n_missing += 1
            continue
        frames.append(g)
    if not frames:
        raise RuntimeError("no financial statements found")
    ev = pd.concat(frames, ignore_index=True)
    if verbose:
        print(f"[pead_data] events: {len(frames)} symbols, {len(ev):,} symbol-periods, "
              f"{n_missing} symbols without statements")
    return ev


def attach_sessions(ev: pd.DataFrame, cal: pd.DatetimeIndex,
                    date_col: str = "eff_date") -> pd.DataFrame:
    """Add the anchor session `a`, signal session `t` and their integer positions.

    `t` = first session STRICTLY after E; `a` = the session before it (== last session
    <= E whenever E is on or after the first session of the calendar).
    """
    ev = ev.copy()
    e = pd.to_datetime(ev[date_col])
    arr = cal.to_numpy()
    pos_t = np.searchsorted(arr, e.to_numpy(), side="right")     # first index with cal > E
    ok = (pos_t < len(cal)) & (pos_t >= 1) & e.notna().to_numpy()
    ev["i_t"] = np.where(ok, pos_t, -1)
    ev["i_a"] = np.where(ok, pos_t - 1, -1)
    ev["t"] = pd.to_datetime(np.where(ok, arr[np.clip(pos_t, 0, len(cal) - 1)],
                                      np.datetime64("NaT")))
    ev["a"] = pd.to_datetime(np.where(ok, arr[np.clip(pos_t - 1, 0, len(cal) - 1)],
                                      np.datetime64("NaT")))
    return ev


# ---------------------------------------------------------------------------
if __name__ == "__main__":                      # data facts only — no signal->return
    import glob
    root = vd.FIN_ROOT
    syms = sorted(os.path.basename(p) for p in glob.glob(os.path.join(root, "*"))
                  if os.path.isdir(p))
    ev = build_events(syms)
    ev.to_parquet(sys.argv[1] if len(sys.argv) > 1 else "/tmp/pead_events.parquet")
    print(ev.groupby("quarter")["lag_days"].describe(percentiles=[.5]).round(1).to_string())
