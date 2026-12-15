"""Wyckoff-SWING (daily) mechanical backtest probe — PM/Quant, 2026-07-02.

Implements the FROZEN pre-registration in research/wyckoff-swing-prereg.md:
  S1  SPRING + TEST      (Phase-C long)
  S2  SOS   + LPS        (Phase-D long)
  S3  UTAD  + Test       (mirror short)
  S4  SOW   + LPSY       (mirror short)
all VOLUME-INCLUSIVE (Wyckoff = effort-vs-result). Daily bars resampled 1m->1D
from data_store/binance/{SYM}/1m/*.parquet (same load pattern as
research/trend_overlay_test.py). Research validation only; mainnet OFF.

NO-LOOK-AHEAD contract:
  * All setup detection at bar t uses only CLOSED bars <= t.
  * Range/ATR/vol-MA benchmarks are computed over the PRIOR window (.shift(1)),
    so the candidate bar never contaminates its own context/benchmark
    (a spring cannot redefine the range low it is supposed to break, and a
    wide/high-vol SOS bar is measured against the volatility/volume that
    PRECEDED it).
  * Entry = NEXT bar's open. SL/TP checked intrabar on subsequent bars,
    SL has priority if both hit the same bar.
  * One position at a time per symbol; no pyramiding. Longs & shorts both active.

Fees: taker 4.5bps + 2bps slippage = 6.5bps PER SIDE, charged on each side's
notional. Zero-fee variant reported as the gross/net discriminator.

Sizing: full-notional per trade (100% of equity), full compounding, one position
at a time -> total_return is a compounded equity curve. Expectancy is reported in
R (R = |entry - stop|), both NET (headline) and GROSS/zero-fee (diagnostic).

Run (CORE S1/S2 + mirror shorts S3/S4 only, addendum S5/S6 OFF by default):
    .venv/bin/python research/wyckoff_swing_test.py                      # BTC,ETH daily
    .venv/bin/python research/wyckoff_swing_test.py --tf 4h              # BTC,ETH 4-hour (TF-robustness)
    .venv/bin/python research/wyckoff_swing_test.py --symbols BTC,ETH,SOL,XRP,AAVE,NEAR   # multi-coin daily (per-coin + pooled)
    .venv/bin/python research/wyckoff_swing_test.py --addendum           # ALSO run REJECTED S5/S6 (diagnostic only)
Missing coins (no 1m parquet yet) are skipped with a notice, so the multi-coin
line is safe to run before/after SOL/XRP/AAVE/NEAR backfill lands.

--- Spec ambiguities resolved (most-faithful literal reading, noted here + report) ---
A1. Trading-range window: RH/RL/mid computed over the *prior* range_lookback bars
    (rolling(60).shift(1)) so the candidate bar is excluded. Otherwise a spring's
    own low would move RL and `low < RL` could never trigger (self-reference). This
    is the only no-look-ahead-consistent reading.
A2. "no strong trend" trend metric: |close[t-1] - close[t-61]| / close[t-61], i.e.
    net drift across the same prior 60-bar window (causal, window-matched to RH/RL).
A3. ATR20 & vol_ma benchmarks: prior-20 (.shift(1)) so the wide/high-vol candidate
    bar is compared to the volatility/volume that preceded it (not self-inflated).
    Stop buffer 0.5*ATR20 uses this same prior-20 ATR (as of the trigger bar).
A4. Setup priority when >1 setup completes on the same bar while flat:
    S1 -> S2 -> S3 -> S4 (long-Phase-C first). Conflicts are rare; noted.
A5. For S1/S3 "Test within 1-5 bars" and S2/S4 "LPS within 1-8 bars": the TRIGGER
    bar is the test/LPS bar t; we take the NEAREST valid preceding spring/SOS
    (smallest k) and enter at t+1 open.
A6. "OR exit on close back below RL/RH": implemented as an additional discretionary
    exit — each held bar, after checking SL (priority) then TP, we exit at close if
    the structure invalidates (close < RL for S1, < RH for S2; mirror for shorts).
A7. Test volume rule "volume < volume[spring_bar]" is bar-to-bar; LPS rule
    "volume < vol_ma" compares the LPS bar volume to the prior-20 vol_ma (A3).
A8. Positions still open at the last bar are marked-to-market at the final close.
A9. Pooled total_return/maxDD: BTC+ETH trades concatenated and compounded in
    entry-date order (approximation — two symbols could hold concurrently). The
    aggregation-clean metrics (n, win%, PF, expectancy-R) are exact; only the
    single pooled equity curve uses this sequential simplification.

--- ADDENDUM ambiguities (2026-07-02) ---
A10. SMA200 causal via .shift(1) (uses closes through t-1), same no-look-ahead
     convention as all other benchmarks.
A11. S6 kept DISJOINT from S1/S2 by requiring trend > TREND_MAX (the trending
     ranges the base no-trend gate EXCLUDES, per the addendum's own wording
     "capture continuation setups the trend<=0.20 filter currently excludes").
     This makes family n's additive with zero double-counting. S6 context =
     (width<=0.45) & (trend>0.20) & (close vs SMA200), replacing the no-trend gate.
A12. S5 climax does NOT require the no-trend consolidation gate (a Selling/Buying
     Climax by definition ENDS a trend and STARTS a range — requiring a prior
     no-trend consolidation would be unfaithful). Only prior-window benchmarks
     (RH/RL, ATR20, vol_ma) must be valid. AR = a higher-high (SC) / lower-low (BC)
     within 1-5 bars of the climax; ST window 3-10 bars measured from the climax.
A13. New setups are appended AFTER S1-S4 in find_setup, so S1-S4 detection is
     byte-for-byte unchanged and keeps completion priority. NOTE: with one-position-
     per-symbol, an earlier S5/S6 entry can occupy the book and BLOCK a later S1-S4
     entry (and vice-versa) — a real portfolio effect, so the integrated S1-S4 trade
     COUNT can differ slightly from the standalone (pre-addendum) run. This is the
     honest integrated result; standalone S1-S4 numbers are in git history / prior report.
"""
import glob
import numpy as np
import pandas as pd

# ---- frozen params (a-priori) ----
RANGE_LOOKBACK = 60
VOL_MA = 20
ATR_N = 20
WIDTH_MAX = 0.45          # (RH-RL)/mid
TREND_MAX = 0.20          # |dclose|/close over lookback
SPRING_UPPER = 0.50       # close in upper 50% of spring bar
UTAD_LOWER = 0.50         # close in lower 50% of UTAD bar
TEST_MIN, TEST_MAX = 1, 5 # test window (bars after spring/UTAD)
LPS_MIN, LPS_MAX = 1, 8   # LPS/LPSY window (bars after SOS/SOW)
SOS_SPREAD = 1.5          # bar range >= 1.5*ATR20
SOS_VOL = 1.5             # volume >= 1.5*vol_ma
STOP_BUF = 0.5            # 0.5*ATR20 stop buffer
# --- ADDENDUM (frozen 2026-07-02) params ---
SMA_N = 200               # S6 trend-context MA (causal)
SC_VOL = 2.0              # S5 climactic volume >= 2.0*vol_ma
AR_MIN, AR_MAX = 1, 5     # S5 AR (higher-/lower- extreme) window after climax
ST_MIN, ST_MAX = 3, 10    # S5 Secondary-Test window after climax

# ---- fees ----
FEE = (4.5 + 2.0) / 1e4   # 6.5 bps per side

# --- run switch: CORE (S1/S2 + mirror shorts S3/S4) ONLY by default. The addendum
#     S5/S6 code is retained but EXCLUDED from the reported run unless enabled
#     (owner decision 2026-07-02: addendum REJECTED — it diluted the edge & cannibalised S1/S2). ---
ENABLE_ADDENDUM = False

TRAIN = ("2020-01-01", "2023-01-01")
TEST = ("2023-01-01", "2026-07-02")


def load_ohlcv(sym: str, rule: str = "1D") -> pd.DataFrame:
    """Load 1m parquet and resample to `rule` (e.g. '1D' daily, '4H' 4-hour).
    Same load+resample pattern as research/trend_overlay_test.py."""
    fs = sorted(glob.glob(f"data_store/binance/{sym}/1m/*.parquet"))
    if not fs:
        raise FileNotFoundError(f"no 1m parquet for {sym} under data_store/binance/{sym}/1m/")
    df = pd.concat([pd.read_parquet(f) for f in fs]).drop_duplicates("ts").sort_values("ts")
    df["date"] = pd.to_datetime(df["ts"], unit="ms")
    d = df.set_index("date").resample(rule).agg(
        open=("open", "first"), high=("high", "max"),
        low=("low", "min"), close=("close", "last"), volume=("volume", "sum"),
    ).dropna()
    return d


def indicators(d: pd.DataFrame) -> pd.DataFrame:
    h, l, c = d["high"], d["low"], d["close"]
    # prior-window range (A1): exclude current bar via shift(1)
    d["RH"] = h.rolling(RANGE_LOOKBACK).max().shift(1)
    d["RL"] = l.rolling(RANGE_LOOKBACK).min().shift(1)
    d["mid"] = (d["RH"] + d["RL"]) / 2
    d["width"] = (d["RH"] - d["RL"]) / d["mid"]
    # A2: net drift over the same prior 60-bar window
    d["trend"] = (c.shift(1) - c.shift(1 + RANGE_LOOKBACK)).abs() / c.shift(1 + RANGE_LOOKBACK)
    d["ctx"] = (d["width"] <= WIDTH_MAX) & (d["trend"] <= TREND_MAX)
    # ATR20 prior-20 (A3)
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    d["atr20"] = tr.rolling(ATR_N).mean().shift(1)
    d["vol_ma"] = d["volume"].rolling(VOL_MA).mean().shift(1)
    d["sma200"] = c.rolling(SMA_N).mean().shift(1)   # causal (A10)
    # bar geometry
    rng = (h - l).replace(0, np.nan)
    d["clp"] = (c - l) / rng   # close location in bar [0,1]
    return d


def build_flags(d: pd.DataFrame):
    """Precompute per-bar setup-origin flags (spring/SOS/UTAD/SOW)."""
    n = len(d)
    O, H, L, C, V = (d[x].to_numpy() for x in ("open", "high", "low", "close", "volume"))
    RH, RL, ATR, VMA, CLP, CTX = (d[x].to_numpy() for x in ("RH", "RL", "atr20", "vol_ma", "clp", "ctx"))
    WID, TR, SMA = (d[x].to_numpy() for x in ("width", "trend", "sma200"))
    valid = ~np.isnan(RH) & ~np.isnan(ATR) & ~np.isnan(VMA) & CTX.astype(bool)

    spring = valid & (L < RL) & (C > RL) & (CLP >= SPRING_UPPER)
    sos = valid & (C > RH) & ((H - L) >= SOS_SPREAD * ATR) & (V >= SOS_VOL * VMA)
    utad = valid & (H > RH) & (C < RH) & (CLP <= UTAD_LOWER)
    sow = valid & (C < RL) & ((H - L) >= SOS_SPREAD * ATR) & (V <= 1e30) & (V >= SOS_VOL * VMA)

    # --- S5: climax flags. No CTX gate (a climax ENDS a trend, so a prior no-trend
    #     consolidation must NOT be required) — only prior-window benchmarks must be valid (A12). ---
    vbench = ~np.isnan(RH) & ~np.isnan(ATR) & ~np.isnan(VMA)
    wide = (H - L) >= SOS_SPREAD * ATR
    sc = vbench & (L < RL) & (V >= SC_VOL * VMA) & wide & (CLP >= SPRING_UPPER)          # selling climax (long)
    bc = vbench & (H > RH) & (V >= SC_VOL * VMA) & wide & (CLP <= UTAD_LOWER)            # buying climax (short)

    # --- S6: SAME spring/sos/utad/sow geometry, but the no-trend gate is REPLACED by an
    #     SMA200 context. Kept DISJOINT from S1-S4 by requiring trend > TREND_MAX (i.e. the
    #     trending ranges the base filter EXCLUDES) so family n's are additive, no double-count (A11). ---
    s6ctx = vbench & (WID <= WIDTH_MAX) & (TR > TREND_MAX) & ~np.isnan(SMA)
    up, dn = (C > SMA), (C < SMA)
    s6_spring = s6ctx & up & (L < RL) & (C > RL) & (CLP >= SPRING_UPPER)      # re-accum spring
    s6_sos = s6ctx & up & (C > RH) & wide & (V >= SOS_VOL * VMA)              # re-accum SOS
    s6_utad = s6ctx & dn & (H > RH) & (C < RH) & (CLP <= UTAD_LOWER)         # re-distrib UTAD
    s6_sow = s6ctx & dn & (C < RL) & wide & (V >= SOS_VOL * VMA)             # re-distrib SOW
    return dict(n=n, O=O, H=H, L=L, C=C, V=V, RH=RH, RL=RL, ATR=ATR, VMA=VMA,
                spring=spring, sos=sos, utad=utad, sow=sow, sc=sc, bc=bc,
                s6_spring=s6_spring, s6_sos=s6_sos, s6_utad=s6_utad, s6_sow=s6_sow)


def find_setup(t, F):
    """If bar t completes a setup while flat, return the trade plan, else None.
    Priority S1->S2->S3->S4 (A4). Nearest preceding origin (A5)."""
    O, H, L, C, V, RH, RL, ATR, VMA = (F[k] for k in ("O", "H", "L", "C", "V", "RH", "RL", "ATR", "VMA"))
    atr_t = ATR[t]
    if np.isnan(atr_t):
        return None
    # S1 SPRING+TEST (long): test bar t holds higher-low above spring low, lower vol
    for k in range(TEST_MIN, TEST_MAX + 1):
        s = t - k
        if s < 0:
            break
        if F["spring"][s] and L[t] > L[s] and V[t] < V[s]:
            entry = O[t + 1]
            stop = L[s] - STOP_BUF * atr_t
            tgt = entry + (RH[s] - L[s])
            return dict(fam="S1_spring", dir=+1, entry=entry, stop=stop, tgt=tgt,
                        exit_lvl=RL[s], exit_below=True)
    # S2 SOS+LPS (long): pullback low holds above old resistance RH, lower vol than vol_ma
    for k in range(LPS_MIN, LPS_MAX + 1):
        s = t - k
        if s < 0:
            break
        if F["sos"][s] and L[t] > RH[s] and V[t] < VMA[t]:
            entry = O[t + 1]
            stop = L[t] - STOP_BUF * atr_t
            tgt = entry + (RH[s] - RL[s])
            return dict(fam="S2_sos", dir=+1, entry=entry, stop=stop, tgt=tgt,
                        exit_lvl=RH[s], exit_below=True)
    # S3 UTAD+Test (short): lower-high below utad high, lower vol
    for k in range(TEST_MIN, TEST_MAX + 1):
        s = t - k
        if s < 0:
            break
        if F["utad"][s] and H[t] < H[s] and V[t] < V[s]:
            entry = O[t + 1]
            stop = H[s] + STOP_BUF * atr_t
            tgt = entry - (H[s] - RL[s])
            return dict(fam="short", dir=-1, entry=entry, stop=stop, tgt=tgt,
                        exit_lvl=RH[s], exit_below=False)
    # S4 SOW+LPSY (short): lower-high pullback below old support RL, lower vol
    for k in range(LPS_MIN, LPS_MAX + 1):
        s = t - k
        if s < 0:
            break
        if F["sow"][s] and H[t] < RL[s] and V[t] < VMA[t]:
            entry = O[t + 1]
            stop = H[t] + STOP_BUF * atr_t
            tgt = entry - (RH[s] - RL[s])
            return dict(fam="short", dir=-1, entry=entry, stop=stop, tgt=tgt,
                        exit_lvl=RL[s], exit_below=False)

    # ===== ADDENDUM setups (appended AFTER S1-S4 so their detection is unchanged; S1-S4 keep priority) =====
    # REJECTED by owner (2026-07-02); retained but only fire when ENABLE_ADDENDUM is True (default OFF).
    if not ENABLE_ADDENDUM:
        return None
    # S5 SELLING CLIMAX + AR + SECONDARY TEST (long): ST bar t holds above SC low on low vol, AR occurred between.
    for k in range(ST_MIN, ST_MAX + 1):
        s = t - k
        if s < 0:
            break
        if F["sc"][s] and L[t] > L[s] and V[t] < VMA[t]:
            hi = min(s + AR_MAX + 1, t)                    # AR window s+1..min(s+5, t-1)
            if hi > s + 1 and np.nanmax(H[s + 1:hi]) > H[s]:   # AR = higher-high formed
                entry = O[t + 1]
                stop = L[s] - STOP_BUF * atr_t
                tgt = entry + (RH[s] - L[s])
                return dict(fam="S5", dir=+1, entry=entry, stop=stop, tgt=tgt,
                            exit_lvl=L[s], exit_below=True)
    # S5 mirror BUYING CLIMAX + AR + ST (short)
    for k in range(ST_MIN, ST_MAX + 1):
        s = t - k
        if s < 0:
            break
        if F["bc"][s] and H[t] < H[s] and V[t] < VMA[t]:
            hi = min(s + AR_MAX + 1, t)
            if hi > s + 1 and np.nanmin(L[s + 1:hi]) < L[s]:  # AR = lower-low formed
                entry = O[t + 1]
                stop = H[s] + STOP_BUF * atr_t
                tgt = entry - (H[s] - RL[s])
                return dict(fam="S5", dir=-1, entry=entry, stop=stop, tgt=tgt,
                            exit_lvl=H[s], exit_below=False)
    # S6 RE-ACCUMULATION (long): spring geom (as S1) then SOS+LPS geom (as S2), SMA200-up context
    for k in range(TEST_MIN, TEST_MAX + 1):
        s = t - k
        if s < 0:
            break
        if F["s6_spring"][s] and L[t] > L[s] and V[t] < V[s]:
            entry = O[t + 1]
            return dict(fam="S6_reaccum", dir=+1, entry=entry, stop=L[s] - STOP_BUF * atr_t,
                        tgt=entry + (RH[s] - L[s]), exit_lvl=RL[s], exit_below=True)
    for k in range(LPS_MIN, LPS_MAX + 1):
        s = t - k
        if s < 0:
            break
        if F["s6_sos"][s] and L[t] > RH[s] and V[t] < VMA[t]:
            entry = O[t + 1]
            return dict(fam="S6_reaccum", dir=+1, entry=entry, stop=L[t] - STOP_BUF * atr_t,
                        tgt=entry + (RH[s] - RL[s]), exit_lvl=RH[s], exit_below=True)
    # S6 RE-DISTRIBUTION (short): UTAD geom (as S3) then SOW+LPSY geom (as S4), SMA200-down context
    for k in range(TEST_MIN, TEST_MAX + 1):
        s = t - k
        if s < 0:
            break
        if F["s6_utad"][s] and H[t] < H[s] and V[t] < V[s]:
            entry = O[t + 1]
            return dict(fam="S6_redist", dir=-1, entry=entry, stop=H[s] + STOP_BUF * atr_t,
                        tgt=entry - (H[s] - RL[s]), exit_lvl=RH[s], exit_below=False)
    for k in range(LPS_MIN, LPS_MAX + 1):
        s = t - k
        if s < 0:
            break
        if F["s6_sow"][s] and H[t] < RL[s] and V[t] < VMA[t]:
            entry = O[t + 1]
            return dict(fam="S6_redist", dir=-1, entry=entry, stop=H[t] + STOP_BUF * atr_t,
                        tgt=entry - (RH[s] - RL[s]), exit_lvl=RL[s], exit_below=False)
    return None


def simulate(d: pd.DataFrame, sym: str):
    F = build_flags(d)
    n = F["n"]
    O, H, L, C = F["O"], F["H"], F["L"], F["C"]
    dates = d.index
    trades = []
    t = RANGE_LOOKBACK + ATR_N + 2  # warmup
    while t < n - 1:
        plan = find_setup(t, F)
        if plan is None:
            t += 1
            continue
        d_ = plan["dir"]
        entry, stop, tgt, xlvl, xbel = plan["entry"], plan["stop"], plan["tgt"], plan["exit_lvl"], plan["exit_below"]
        # degenerate guard: risk must be positive & target on correct side
        if not np.isfinite(entry) or abs(entry - stop) <= 0 or (d_ == 1 and tgt <= entry) or (d_ == -1 and tgt >= entry):
            t += 1
            continue
        exit_px, exit_j, reason = None, None, None
        for j in range(t + 1, n):
            if d_ == 1:
                if L[j] <= stop:
                    exit_px, exit_j, reason = stop, j, "SL"; break
                if H[j] >= tgt:
                    exit_px, exit_j, reason = tgt, j, "TP"; break
                if xbel and C[j] < xlvl:
                    exit_px, exit_j, reason = C[j], j, "struct"; break
            else:
                if H[j] >= stop:
                    exit_px, exit_j, reason = stop, j, "SL"; break
                if L[j] <= tgt:
                    exit_px, exit_j, reason = tgt, j, "TP"; break
                if (not xbel) and C[j] > xlvl:
                    exit_px, exit_j, reason = C[j], j, "struct"; break
        if exit_px is None:  # A8 mark-to-market at final close
            exit_px, exit_j, reason = C[n - 1], n - 1, "EOD"
        E, X = entry, exit_px
        R = abs(E - stop)
        gross_pnl = d_ * (X - E)
        fee_cost = FEE * E + FEE * X
        net_pnl = gross_pnl - fee_cost
        if d_ == 1:
            frac_net = (X / E) * (1 - FEE) - (1 + FEE)
            frac_gross = X / E - 1
        else:
            frac_net = (1 - FEE) - (X / E) * (1 + FEE)
            frac_gross = 1 - X / E
        trades.append(dict(
            sym=sym, fam=plan["fam"], dir=d_, entry_date=dates[t + 1],
            R_gross=gross_pnl / R, R_net=net_pnl / R,
            frac_net=frac_net, frac_gross=frac_gross, reason=reason,
        ))
        t = exit_j + 1  # flat only after exit bar
    return trades, F


def in_window(dt, win):
    return (dt >= pd.Timestamp(win[0])) and (dt < pd.Timestamp(win[1]))


def agg(trades):
    """Return metrics dict for a list of trades (already filtered)."""
    n = len(trades)
    if n == 0:
        return None
    Rn = np.array([x["R_net"] for x in trades])
    Rg = np.array([x["R_gross"] for x in trades])
    fn = np.array([x["frac_net"] for x in trades])
    fg = np.array([x["frac_gross"] for x in trades])
    order = np.argsort([x["entry_date"] for x in trades])
    fn_o = fn[order]
    win = float((fn > 0).mean())
    gp = fn[fn > 0].sum(); gl = -fn[fn < 0].sum()
    pf_net = gp / gl if gl > 0 else np.inf
    gpg = fg[fg > 0].sum(); glg = -fg[fg < 0].sum()
    pf_gross = gpg / glg if glg > 0 else np.inf
    eq = np.cumprod(1 + fn_o)
    total = eq[-1] - 1
    peak = np.maximum.accumulate(eq)
    maxdd = float((eq / peak - 1).min())
    return dict(n=n, win=win, pf_net=pf_net, pf_gross=pf_gross,
                expR_net=float(Rn.mean()), expR_gross=float(Rg.mean()),
                total=float(total), maxdd=maxdd)


def bh_return(d, win):
    sub = d[(d.index >= pd.Timestamp(win[0])) & (d.index < pd.Timestamp(win[1]))]
    if len(sub) < 2:
        return float("nan")
    return sub["close"].iloc[-1] / sub["close"].iloc[0] - 1


def fmt(m):
    if m is None:
        return f"{'n=0':>6}  {'--':>5} {'--':>6} {'--':>6} {'--':>7} {'--':>7} {'--':>8} {'--':>7}"
    inc = "  *INCONCLUSIVE(n<30)*" if m["n"] < 30 else ""
    pf_n = "inf" if np.isinf(m["pf_net"]) else f"{m['pf_net']:.2f}"
    pf_g = "inf" if np.isinf(m["pf_gross"]) else f"{m['pf_gross']:.2f}"
    return (f"n={m['n']:<4d} win={m['win']:5.0%} PFnet={pf_n:>5} PFgrs={pf_g:>5} "
            f"expR_net={m['expR_net']:+6.2f} expR_grs={m['expR_gross']:+6.2f} "
            f"ret={m['total']:+8.1%} DD={m['maxdd']:+7.1%}{inc}")


CORE_FAMS = ("S1_spring", "S2_sos", "short")
ADD_FAMS = ("S5", "S6_reaccum", "S6_redist")


def families():
    rows = [("S1_spring", ("S1_spring",)),
            ("S2_sos", ("S2_sos",)),
            ("shorts", ("short",))]
    combo = list(CORE_FAMS)
    if ENABLE_ADDENDUM:
        rows += [("S5_climax", ("S5",)),
                 ("S6_reaccum", ("S6_reaccum",)),
                 ("S6_redist", ("S6_redist",))]
        combo += list(ADD_FAMS)
    rows.append(("COMBINED", tuple(combo)))
    return rows


def report(label, trades, dsets):
    print(f"\n{'='*118}\n{label}\n{'='*118}")
    for wlabel, win in [("TRAIN 2020-01->2023-01", TRAIN), ("TEST  2023-01->2026-07", TEST)]:
        print(f"\n  --- {wlabel} ---")
        wt = [x for x in trades if in_window(x["entry_date"], win)]
        for fam_label, fams in families():
            ft = [x for x in wt if x["fam"] in fams]
            print(f"    {fam_label:<10} {fmt(agg(ft))}")
        # buy & hold benchmark
        bhs = ", ".join(f"{s} B&H={bh_return(dsets[s], win):+.1%}" for s in dsets)
        print(f"    {'':<10} [benchmark] {bhs}")


def main():
    import argparse
    global ENABLE_ADDENDUM
    ap = argparse.ArgumentParser(description="Wyckoff-SWING CORE (S1/S2 + mirror shorts) backtest probe.")
    ap.add_argument("--symbols", default="BTC,ETH",
                    help="comma-separated coin list, e.g. BTC,ETH,SOL,XRP,AAVE,NEAR (default BTC,ETH)")
    ap.add_argument("--tf", default="1d", choices=["1d", "4h"],
                    help="timeframe: 1d (daily, default) or 4h")
    ap.add_argument("--addendum", action="store_true",
                    help="ALSO run the REJECTED S5/S6 addendum families (default OFF)")
    args = ap.parse_args()
    ENABLE_ADDENDUM = args.addendum
    rule = {"1d": "1D", "4h": "4h"}[args.tf]   # pandas>=2.2 wants lowercase 'h'
    tflabel = args.tf.upper()
    symbols = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]

    dsets, per_sym, all_trades = {}, {}, []
    for sym in symbols:
        try:
            d = indicators(load_ohlcv(sym, rule))
        except FileNotFoundError as e:
            print(f"[SKIP {sym}: {e}]")
            continue
        dsets[sym] = d
        tr, _ = simulate(d, sym)
        per_sym[sym] = tr
        all_trades += tr
        print(f"[loaded {sym}: {d.index[0].date()}->{d.index[-1].date()} n={len(d)} {tflabel} bars, {len(tr)} trades]")

    if not dsets:
        print("[no symbols loaded — check data_store/binance/{SYM}/1m]")
        return
    print(f"\n### RUN: {tflabel}  symbols={list(dsets)}  addendum={'ON' if ENABLE_ADDENDUM else 'OFF (CORE only)'}")
    for sym in dsets:
        report(f"{sym} {tflabel}", per_sym[sym], {sym: dsets[sym]})
    if len(dsets) > 1:
        report(f"POOLED ({'+'.join(dsets)})", all_trades, dsets)

    print(f"\n{'='*118}")
    print("NOTE: expR_net/PFnet include 6.5bps/side fees; expR_grs/PFgrs are ZERO-FEE (gross/net discriminator).")
    print("Sizing: full-notional (100%) per trade, one position/symbol, compounded. See docstring for ambiguity A1-A13.")


if __name__ == "__main__":
    main()
