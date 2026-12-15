"""Selectivity test: does a top-decile textbook-quality subset carry GROSS
edge? Implements the frozen PREREG-SELECTIVITY.md score. Reuses my own
pa_lib + setups only. IS-derived percentile maps + thresholds applied to OOS."""

import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "./research/priceaction-fable")
import pa_lib as P
import setups as S

COST = 4.5  # bps/side crypto taker
SPLIT = "2024-01-01"
CONT = ["brooks_h2l2", "brooks_breakout_pb", "volman_pbpb", "volman_bb",
        "volman_irb", "volman_dd"]
REV = ["brooks_range_fade", "brooks_wedge_rev"]
SETUPS = CONT + REV
MARKETS = [("BTC", "5m"), ("ETH", "5m"), ("BTC", "15m"), ("ETH", "15m")]


def bar_factors(df):
    """Per-bar arrays used by the frozen score. All trailing / no look-ahead."""
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    rng = np.maximum(h - l, 1e-12)
    body = np.abs(c - o) / rng
    cloc = (c - l) / rng                       # 1 = close at high
    e20 = P.ema(df["close"], 20)
    a = P.atr(df, 14).values
    above = pd.Series(c > e20.values).rolling(20).mean().values
    slope = (np.abs(e20.values - e20.shift(10).values) / np.maximum(a, 1e-12))
    hh20 = df["high"].rolling(20).max().shift(1).values
    ll20 = df["low"].rolling(20).min().shift(1).values
    over_long = np.maximum(0.0, ll20 - l) / np.maximum(a, 1e-12)
    over_short = np.maximum(0.0, h - hh20) / np.maximum(a, 1e-12)
    return dict(body=body, cloc=cloc, above=above, slope=slope,
                over_long=over_long, over_short=over_short)


def trade_factors(setup, trades, bf):
    """Return DataFrame of the 4 frozen factors per trade (direction-aware)."""
    rows = []
    for t in trades:
        i, d = t.sig_i, t.direction
        Q1 = bf["body"][i]
        Q2 = bf["cloc"][i] if d > 0 else (1 - bf["cloc"][i])
        if setup in CONT:
            Q3 = bf["above"][i] if d > 0 else (1 - bf["above"][i])
        else:  # reversal/fade: exhaustion overshoot
            Q3 = bf["over_long"][i] if d > 0 else bf["over_short"][i]
        Q4 = bf["slope"][i]
        rows.append((Q1, Q2, Q3, Q4))
    return np.array(rows, dtype=float)


def pctile_maps(F_is):
    """Build per-factor percentile mapping from IS factor arrays (sorted refs)."""
    return [np.sort(F_is[:, k]) for k in range(F_is.shape[1])]


def score(F, refs):
    """Map each factor value to its percentile within the IS ref, average."""
    s = np.zeros(len(F))
    for k, ref in enumerate(refs):
        pr = np.searchsorted(ref, F[:, k], side="right") / max(len(ref), 1)
        s += pr
    return s / len(refs)


def cell_stats(df, trades, mask):
    sub = [t for t, m in zip(trades, mask) if m]
    if len(sub) == 0:
        return dict(n=0, gross=np.nan, net=np.nan, pct=np.nan)
    gross = np.array([t.gross() for t in sub])
    net = gross - 2 * COST * 1e-4
    d = dict(n=len(sub), gross=float(gross.mean() * 1e4),
             net=float(net.mean() * 1e4))
    b = P.random_entry_percentile(df, sub, net, COST, n_draws=500, seed=1)
    d["pct"] = b["pctile_mean"]
    return d


def main():
    out_lines = []
    summary = {}
    for setup in SETUPS:
        # gather trades + factors per market, keep IS/OOS separate but pool BTC+ETH
        agg = {"IS": dict(df=[], tr=[], F=[]), "OOS": dict(df=[], tr=[], F=[])}
        # to pool across markets we score within each market using that market's
        # IS refs+thresholds, then concatenate resulting scores.
        pooled = {"IS": [], "OOS": []}   # (trade, df_ref_idx, score)
        dfs = {}
        for mi, (sym, tf) in enumerate(MARKETS):
            df_all = P.load_symbol("binance", sym, tf)
            is_df, oos_df = P.split_df(df_all, SPLIT)
            dfs[(mi, "IS")] = is_df
            dfs[(mi, "OOS")] = oos_df
            for seg, d in (("IS", is_df), ("OOS", oos_df)):
                sigs = getattr(S, setup)(d, tf)
                trades, _ = P.run_backtest(d, sigs, COST)
                if len(trades) == 0:
                    continue
                bf = bar_factors(d)
                F = trade_factors(setup, trades, bf)
                agg[seg]["_stash"] = None
                # store per market
                pooled[seg].append((mi, seg, trades, F))
        # build IS refs+thresholds per market, then score IS and OOS
        buckets = {seg: {"bot": [], "full": [], "topq": [], "topd": []}
                   for seg in ("IS", "OOS")}
        # need per-market IS refs -> map to score; compute global-ish thresholds
        # from pooled IS scores.
        is_scores_all, is_index = [], []
        market_refs = {}
        for (mi, seg, trades, F) in pooled["IS"]:
            refs = pctile_maps(F)
            market_refs[mi] = refs
            sc = score(F, refs)
            for j, t in enumerate(trades):
                is_scores_all.append(sc[j])
                is_index.append((mi, j, t))
        is_scores_all = np.array(is_scores_all)
        if len(is_scores_all) == 0:
            continue
        thr_bot = np.quantile(is_scores_all, 0.10)
        thr_q = np.quantile(is_scores_all, 0.75)
        thr_d = np.quantile(is_scores_all, 0.90)

        def bucketize(seg_records):
            # returns dict of trade-lists + df map for stat computation
            res = {"bot": [], "full": [], "topq": [], "topd": []}
            dfmap = {"bot": [], "full": [], "topq": [], "topd": []}
            for (mi, seg, trades, F) in seg_records:
                refs = market_refs.get(mi)
                if refs is None:
                    continue
                sc = score(F, refs)
                d_ref = dfs[(mi, seg)]
                for j, t in enumerate(trades):
                    res["full"].append(t); dfmap["full"].append(d_ref)
                    if sc[j] <= thr_bot:
                        res["bot"].append(t); dfmap["bot"].append(d_ref)
                    if sc[j] >= thr_q:
                        res["topq"].append(t); dfmap["topq"].append(d_ref)
                    if sc[j] >= thr_d:
                        res["topd"].append(t); dfmap["topd"].append(d_ref)
            return res, dfmap

        for seg in ("IS", "OOS"):
            recs = pooled[seg]
            res, dfmap = bucketize(recs)
            row = {"setup": setup, "seg": seg}
            for bk in ("bot", "full", "topq", "topd"):
                tl = res[bk]
                if len(tl) == 0:
                    row[bk] = dict(n=0, gross=np.nan, net=np.nan, pct=np.nan)
                    continue
                gross = np.array([t.gross() for t in tl])
                net = gross - 2 * COST * 1e-4
                # drift benchmark needs a single df; run per-df then n-weight
                pcts, ns = [], []
                for dref in set(id(x) for x in dfmap[bk]):
                    idx = [k for k, x in enumerate(dfmap[bk]) if id(x) == dref]
                    sub = [tl[k] for k in idx]
                    dobj = dfmap[bk][idx[0]]
                    nn = np.array([t.gross() - 2 * COST * 1e-4 for t in sub])
                    b = P.random_entry_percentile(dobj, sub, nn, COST,
                                                  n_draws=400, seed=7)
                    pcts.append(b["pctile_mean"] * len(sub)); ns.append(len(sub))
                pct = float(np.nansum(pcts) / max(sum(ns), 1))
                row[bk] = dict(n=len(tl), gross=float(gross.mean() * 1e4),
                               net=float(net.mean() * 1e4), pct=pct)
            summary[(setup, seg)] = row
            b = row
            print(f"{setup:18s} {seg:3s} | "
                  f"bot n={b['bot']['n']:4d} g={b['bot']['gross']:6.2f} | "
                  f"full n={b['full']['n']:5d} g={b['full']['gross']:6.2f} | "
                  f"topQ n={b['topq']['n']:4d} g={b['topq']['gross']:6.2f} | "
                  f"topD n={b['topd']['n']:4d} g={b['topd']['gross']:6.2f} "
                  f"net={b['topd']['net']:6.2f} pct={b['topd']['pct']:5.1f}",
                  flush=True)
    # persist
    import json
    with open("./research/priceaction-fable/"
              "selectivity_results.json", "w") as fh:
        json.dump({f"{k[0]}|{k[1]}": v for k, v in summary.items()}, fh,
                  indent=1, default=lambda x: None if (isinstance(x, float)
                  and np.isnan(x)) else x)
    print("saved selectivity_results.json")


if __name__ == "__main__":
    main()
