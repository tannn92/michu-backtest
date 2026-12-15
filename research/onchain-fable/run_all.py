"""Run all 22 pre-registered on-chain tests (PREREG.md). No grids beyond the
frozen list. Prints full table + writes results.csv."""
import numpy as np
import pandas as pd

import oc_lib as oc

IS_A, SPLIT, END = "2016-01-01", "2024-01-01", "2026-07-04"
H6_IS_A, H6_SPLIT = "2023-05-12", "2025-01-01"


def signals(f: pd.DataFrame, sym: str):
    """Return list of (test_id, hypothesis, w_series, split) per PREREG."""
    out = []
    # H1 stablecoin flow
    for W in (30, 90):
        w = (np.log(f["stablecoin_supply_usd"]).diff(W) > 0).astype(float)
        out.append((f"H1_stbl{W}_{sym}", "H1", w, SPLIT))
    # H2 NVT valuation (BTC only)
    if sym == "BTC":
        for met, tag in (("btc_active_addresses", "aa"), ("btc_tx_count", "tx")):
            z = oc.zscore(np.log(f["close"] / oc.med7(f[met])), 365)
            out.append((f"H2a_val_{tag}_{sym}", "H2",
                        (z < -0.5).astype(float), SPLIT))
            out.append((f"H2b_derisk_{tag}_{sym}", "H2",
                        (z <= 1.5).astype(float), SPLIT))
        # H3 network-growth momentum (BTC only)
        for met, tag in (("btc_active_addresses", "aa"), ("btc_tx_count", "tx")):
            w = (np.log(oc.med7(f[met])).diff(30) > 0).astype(float)
            out.append((f"H3_mom_{tag}_{sym}", "H3", w, SPLIT))
    # H4 TVL regime
    tvl = oc.med7(f["tvl_total_usd"])
    for W in (90, 200):
        out.append((f"H4_tvl{W}_{sym}", "H4",
                    (tvl > tvl.rolling(W).mean()).astype(float), SPLIT))
    # H5 DEX froth de-risk
    z5 = oc.zscore(np.log(oc.med7(f["dex_volume_usd"])), 365)
    for Z in (1.5, 2.0):
        out.append((f"H5_dex{Z}_{sym}", "H5", (z5 <= Z).astype(float), SPLIT))
    # H6 funding regime
    z6 = oc.zscore(f["fund_sig"], 90)
    out.append((f"H6a_fund_derisk_{sym}", "H6", (z6 <= 2).astype(float), H6_SPLIT))
    out.append((f"H6b_fund_contra_{sym}", "H6", (z6 < -1).astype(float), H6_SPLIT))
    return out


def eval_one(f, w, split, is_start, b1_net_oos, cost=oc.TAKER_COST, lag_frame=None):
    frame = lag_frame if lag_frame is not None else f
    b = oc.bt(frame, w, cost=cost)
    b = oc.with_rfwd(b, frame)
    is_df = oc.seg(b, is_start, split)
    oos = oc.seg(b, split, END)
    s_is, s_oos = oc.stats(is_df), oc.stats(oos)
    pct = oc.drift_pct(oos)
    a_ann, a_t = oc.nw_alpha(oos["net"], b1_net_oos)
    bl = oc.blend_sr(oos["net"], b1_net_oos)
    return b, s_is, s_oos, pct, a_ann, a_t, bl


def main():
    rows = []
    frames = {s: oc.build_frame(s, lag=1) for s in ("BTC", "ETH")}
    frames2 = {s: oc.build_frame(s, lag=2) for s in ("BTC", "ETH")}

    # baselines per symbol / per split
    base = {}
    for sym, f in frames.items():
        for split, is_a in ((SPLIT, IS_A), (H6_SPLIT, H6_IS_A)):
            for k in ("B0", "B1", "B2"):
                bb = oc.bt(f, oc.baseline_w(f, k))
                base[(sym, split, k)] = bb
                st_is = oc.stats(oc.seg(bb, is_a, split))
                st_oo = oc.stats(oc.seg(bb, split, END))
                if split == SPLIT:
                    rows.append(dict(test=f"{k}_{sym}", hyp="BASE",
                                     sr_is=st_is["sr"], sr_oos=st_oo["sr"],
                                     tot_oos=st_oo["tot"], dd_oos=st_oo["dd"],
                                     tim=st_oo["tim"], nsw=st_oo["nsw"]))

    for sym, f in frames.items():
        for tid, hyp, w, split in signals(f, sym):
            is_a = IS_A if split == SPLIT else H6_IS_A
            b1oos = oc.seg(base[(sym, split, "B1")], split, END)["net"]
            b, s_is, s_oos, pct, a_ann, a_t, bl = eval_one(
                f, w, split, is_a, b1oos)
            # sensitivities
            _, _, s_mkr, _, _, _, _ = eval_one(f, w, split, is_a, b1oos,
                                               cost=oc.MAKER_COST)
            # lag=2: recompute signal on lag-2 frame
            f2 = frames2[sym]
            sig2 = {t: ww for t, _, ww, _ in signals(f2, sym)}
            _, _, s_l2, _, _, _, _ = eval_one(f2, sig2[tid], split, is_a, b1oos,
                                              lag_frame=f2)
            # cheat probe
            bc = oc.bt(f, w, cheat=True)
            s_cheat = oc.stats(oc.seg(bc, split, END))
            b1_sr = oc.stats(oc.seg(base[(sym, split, "B1")], split, END))["sr"]
            rows.append(dict(
                test=tid, hyp=hyp, sr_is=s_is["sr"], sr_oos=s_oos["sr"],
                tot_oos=s_oos["tot"], dd_oos=s_oos["dd"], tim=s_oos["tim"],
                nsw=s_oos["nsw"], drift_pct=pct, alpha_ann=a_ann, alpha_t=a_t,
                blend_sr=bl, b1_sr_oos=b1_sr, sr_maker=s_mkr["sr"],
                sr_lag2=s_l2["sr"], sr_cheat=s_cheat["sr"]))

    df = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 50)
    print(df.round(2).to_string(index=False))
    df.to_csv("./research/onchain-fable/results.csv",
              index=False)
    print("\nsaved results.csv")


if __name__ == "__main__":
    main()
