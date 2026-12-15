"""Does the QA-validated SMA200 trend-overlay GENERALIZE to Vietnamese stocks? — PM/Quant 2026-07-03.

Candidate #014 (see michu-trend-overlay-pass) was validated on BTC/ETH: hold when close>SMA200(daily)
else cash. Claim = DRAWDOWN-REDUCTION (reliable, universal), NOT beats-hold-return. VN is a market
fully independent of US/crypto -> the strongest out-of-sample generalization test available.

Same validated methodology, reused exactly:
  pos = (close > SMA200).shift(1)      # no look-ahead (decide on close T, hold from T+1)
  ret = pos*r - |pos.diff|*FEE         # fee charged per position change (per side)
Metrics identical to research/trend_overlay_short_test.py (Sharpe ann. sqrt(252) for stocks).

VN transaction cost is MUCH higher than crypto: brokerage ~0.15-0.2%/side + 0.1% sell tax.
Primary FEE = 0.25%/side (round-trip ~0.5%); sensitivity at 0.15% and 0.35% reported.

Run: .venv/bin/python research/trend_overlay_vn_test.py
"""
import glob
import numpy as np
import pandas as pd

FEE = 0.0025          # per side (per position change), VN-realistic primary
SMA = 200
MIN_ACTIVE = 750      # require >=~3yr of post-warmup daily bars to be in the sample
ANN = 252             # trading days/yr (stocks)


def load_daily(sym):
    fs = sorted(glob.glob(f"data_store/stock_vn/{sym}/1d/*.parquet"))
    if not fs:
        return None
    df = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("ts").sort_values("ts")
    df["d"] = pd.to_datetime(df["ts"], unit="ms")
    return df.set_index("d")["close"].astype(float)


def metrics(ret):
    eq = (1 + ret).cumprod()
    total = eq.iloc[-1] - 1
    dd = (eq / eq.cummax() - 1).min()
    sh = ret.mean() / ret.std() * np.sqrt(ANN) if ret.std() > 0 else 0.0
    cagr = eq.iloc[-1] ** (ANN / len(ret)) - 1 if len(ret) > 0 else 0.0
    return total, dd, sh, cagr


def eval_sym(c, fee=FEE):
    r = c.pct_change().fillna(0)
    sma = c.rolling(SMA).mean()
    above = (c > sma)
    # only score where SMA200 is defined (drop warmup) -> honest active window
    valid = sma.notna()
    r, above = r[valid], above[valid]
    if len(r) < MIN_ACTIVE:
        return None
    pos = above.shift(1).fillna(False).astype(float)
    switches = int((pos.diff().abs() > 0).sum())
    ov_ret = pos * r - pos.diff().abs().fillna(0) * fee
    hold = metrics(r)                         # buy-and-hold over the same active window
    ovl = metrics(ov_ret)
    inmkt = float(pos.mean())
    return dict(n=len(r), inmkt=inmkt, switches=switches,
                h_ret=hold[0], h_dd=hold[1], h_sh=hold[2], h_cagr=hold[3],
                o_ret=ovl[0], o_dd=ovl[1], o_sh=ovl[2], o_cagr=ovl[3])


if __name__ == "__main__":
    syms = sorted(p.split("/")[-1] for p in glob.glob("data_store/stock_vn/*"))
    rows = {}
    for s in syms:
        c = load_daily(s)
        if c is None:
            continue
        res = eval_sym(c)
        if res:
            rows[s] = res

    idx = [s for s in rows if s == "VNINDEX"]
    stocks = [s for s in rows if s != "VNINDEX"]

    hdr = (f"{'sym':<8} {'n':>5} {'inMkt':>6} {'sw':>4} | "
           f"{'HOLD ret':>9} {'DD':>7} {'Sh':>6} | {'OVL ret':>9} {'DD':>7} {'Sh':>6} | "
           f"{'dDD':>7} {'dSh':>6}")

    def line(s, x):
        return (f"{s:<8} {x['n']:>5} {x['inmkt']:>5.0%} {x['switches']:>4} | "
                f"{x['h_ret']:>+8.0%} {x['h_dd']:>6.0%} {x['h_sh']:>6.2f} | "
                f"{x['o_ret']:>+8.0%} {x['o_dd']:>6.0%} {x['o_sh']:>6.2f} | "
                f"{x['o_dd']-x['h_dd']:>+6.0%} {x['o_sh']-x['h_sh']:>+6.2f}")

    print(f"\n===== SMA{SMA} LONG/FLAT overlay on VN stocks (fee={FEE:.2%}/side, ann=sqrt{ANN}) =====")
    print("  claim under test = DRAWDOWN-REDUCTION (dDD<0 = overlay less deep) + Sharpe; NOT beats-return")
    print("\n-- INDEX --")
    print(hdr)
    for s in idx:
        print(line(s, rows[s]))
    print("\n-- TRADEABLE STOCKS --")
    print(hdr)
    for s in sorted(stocks):
        print(line(s, rows[s]))

    # aggregate over tradeable stocks (the universal-claim check)
    ddred = sum(1 for s in stocks if rows[s]["o_dd"] > rows[s]["h_dd"])  # o_dd,h_dd<0; o>h = shallower
    shimp = sum(1 for s in stocks if rows[s]["o_sh"] > rows[s]["h_sh"])
    retbeat = sum(1 for s in stocks if rows[s]["o_ret"] > rows[s]["h_ret"])
    med_ddelta = np.median([rows[s]["o_dd"] - rows[s]["h_dd"] for s in stocks])
    med_shdelta = np.median([rows[s]["o_sh"] - rows[s]["h_sh"] for s in stocks])
    med_hdd = np.median([rows[s]["h_dd"] for s in stocks])
    med_odd = np.median([rows[s]["o_dd"] for s in stocks])
    n = len(stocks)
    print(f"\n===== AGGREGATE over {n} tradeable VN stocks (fee={FEE:.2%}/side) =====")
    print(f"  DD-REDUCED (overlay shallower):   {ddred}/{n}   median dDD = {med_ddelta:+.1%} "
          f"(hold median DD {med_hdd:.0%} -> overlay {med_odd:.0%})")
    print(f"  Sharpe-IMPROVED:                  {shimp}/{n}   median dSharpe = {med_shdelta:+.2f}")
    print(f"  Return-BEATS-hold:                {retbeat}/{n}   (expected minority = insurance premium)")

    # fee sensitivity on the DD-reduction claim
    print("\n-- fee sensitivity (DD-reduced count / Sharpe-improved count over stocks) --")
    for f in (0.0015, 0.0025, 0.0035):
        dd_c = sh_c = 0
        for s in stocks:
            c = load_daily(s)
            x = eval_sym(c, fee=f)
            if x:
                dd_c += x["o_dd"] > x["h_dd"]
                sh_c += x["o_sh"] > x["h_sh"]
        print(f"  fee={f:.2%}/side: DD-reduced {dd_c}/{n}, Sharpe-improved {sh_c}/{n}")
