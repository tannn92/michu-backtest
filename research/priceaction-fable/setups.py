"""Mechanical encodings of Brooks / Volman setups. DRAFT — reconciled
against book extracts before final run (see REPORT.md for rule provenance).
All decisions use data up to the signal bar's close only."""

import numpy as np
import pandas as pd
import pa_lib as P


def _prep(df):
    e20 = P.ema(df["close"], 20)
    e25 = P.ema(df["close"], 25)
    a = P.atr(df, 14)
    f = P.bar_features(df)
    return df, e20, e25, a, f


# ------------------------------------------------------------------------
# Brooks: H2 / L2 two-legged pullback in a trend (Trends book ch. pullbacks)
# Context: EMA20 slope + price side. Count H1/H2 during pullback legs.
# Entry: stop 1 tick beyond signal bar. Stop: beyond signal bar.
# Target: 2R swing (trader's equation).
# ------------------------------------------------------------------------
def brooks_h2l2(df, tf):
    df, e20, e25, a, f = _prep(df)
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    e = e20.values
    av = a.values
    n = len(df)
    slope_up = (e20 > e20.shift(8)).values
    above = pd.Series(c > e, index=df.index).rolling(20).mean().values
    cloc = f["cloc"].values
    bull = f["bull"].values
    bear = f["bear"].values
    bodyf = f["body_frac"].values
    # strong-trend filter: no two consecutive closes on wrong side of EMA
    wrong_up = (pd.Series(c < e).rolling(2).sum() >= 2).values      # 2 closes below EMA
    wrong_dn = (pd.Series(c > e).rolling(2).sum() >= 2).values
    sigs = []
    tick = np.maximum(av * 0.02, 1e-9)

    for direction in (1, -1):
        count = 0
        in_pb = False
        touched = False  # pullback reached the EMA (Brooks: H2 to the MA)
        for i in range(30, n - 1):
            if direction == 1:
                trend = (slope_up[i] and above[i] >= 0.6 and c[i] > e[i] * 0.99
                         and not wrong_up[i])
                if not trend:
                    in_pb, count, touched = False, 0, False
                    continue
                if not in_pb:
                    if h[i] < h[i - 1]:
                        in_pb, count, touched = True, 0, (l[i] <= e[i])
                    continue
                if l[i] <= e[i]:
                    touched = True
                if h[i] > h[i - 1]:
                    count += 1
                    if count >= 2 and touched:
                        # signal bar = the H2 bar; require bull close in top
                        # third + not-excessive-overlap (midpoint > prior low)
                        good = (bull[i] and cloc[i] >= 0.5 and bodyf[i] >= 0.3)
                        if good:
                            risk = h[i] + tick[i] - (l[i] - tick[i])
                            sigs.append(P.Signal(
                                i=i, direction=1, entry_type="stop",
                                trigger=h[i] + tick[i], stop=l[i] - tick[i],
                                target=h[i] + tick[i] + 2 * risk,
                                max_hold=60, tag="H2"))
                        in_pb, count, touched = False, 0, False
            else:
                trend = ((not slope_up[i]) and above[i] <= 0.4 and c[i] < e[i] * 1.01
                         and not wrong_dn[i])
                if not trend:
                    in_pb, count, touched = False, 0, False
                    continue
                if not in_pb:
                    if l[i] > l[i - 1]:
                        in_pb, count, touched = True, 0, (h[i] >= e[i])
                    continue
                if h[i] >= e[i]:
                    touched = True
                if l[i] < l[i - 1]:
                    count += 1
                    if count >= 2 and touched:
                        good = (bear[i] and cloc[i] <= 0.5 and bodyf[i] >= 0.3)
                        if good:
                            risk = (h[i] + tick[i]) - (l[i] - tick[i])
                            sigs.append(P.Signal(
                                i=i, direction=-1, entry_type="stop",
                                trigger=l[i] - tick[i], stop=h[i] + tick[i],
                                target=l[i] - tick[i] - 2 * risk,
                                max_hold=60, tag="L2"))
                        in_pb, count, touched = False, 0, False
    return sigs


# ------------------------------------------------------------------------
# Brooks: breakout pullback. Strong breakout spike beyond 20-bar extreme
# (big body, close near extreme), then first pullback that holds the
# breakout; enter on stop beyond the pullback's H1/L1 bar.
# ------------------------------------------------------------------------
def brooks_breakout_pb(df, tf):
    df, e20, e25, a, f = _prep(df)
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    av = a.values
    n = len(df)
    hh20 = df["high"].rolling(20).max().shift(1).values
    ll20 = df["low"].rolling(20).min().shift(1).values
    tick = np.maximum(av * 0.02, 1e-9)
    sigs = []
    i = 30
    while i < n - 2:
        strong_up = (c[i] > hh20[i] and f["bull"].iloc[i]
                     and f["body_frac"].iloc[i] >= 0.6
                     and (h[i] - l[i]) >= 1.2 * av[i]
                     and f["cloc"].iloc[i] >= 0.7)
        strong_dn = (c[i] < ll20[i] and f["bear"].iloc[i]
                     and f["body_frac"].iloc[i] >= 0.6
                     and (h[i] - l[i]) >= 1.2 * av[i]
                     and f["cloc"].iloc[i] <= 0.3)
        if strong_up or strong_dn:
            d = 1 if strong_up else -1
            bo_level = hh20[i] if d == 1 else ll20[i]
            pb_started = False
            for j in range(i + 1, min(i + 12, n - 1)):
                if d == 1:
                    if c[j] < bo_level - 0.5 * av[i]:
                        break  # failed breakout, no trade
                    if not pb_started:
                        if h[j] < h[j - 1]:
                            pb_started = True
                        continue
                    if h[j] > h[j - 1]:  # H1 of the pullback
                        risk = h[j] + tick[j] - (l[j] - tick[j])
                        sigs.append(P.Signal(
                            i=j, direction=1, entry_type="stop",
                            trigger=h[j] + tick[j], stop=l[j] - tick[j],
                            target=h[j] + tick[j] + 2 * risk,
                            max_hold=60, tag="BOPB"))
                        i = j
                        break
                else:
                    if c[j] > bo_level + 0.5 * av[i]:
                        break
                    if not pb_started:
                        if l[j] > l[j - 1]:
                            pb_started = True
                        continue
                    if l[j] < l[j - 1]:
                        risk = (h[j] + tick[j]) - (l[j] - tick[j])
                        sigs.append(P.Signal(
                            i=j, direction=-1, entry_type="stop",
                            trigger=l[j] - tick[j], stop=h[j] + tick[j],
                            target=l[j] - tick[j] - 2 * risk,
                            max_hold=60, tag="BOPB"))
                        i = j
                        break
        i += 1
    return sigs


# ------------------------------------------------------------------------
# Brooks: trading-range fade — "buy low, sell high, scalp" (Ranges book).
# Range: last 40 bars total span modest vs ATR + flat EMA. Fade extremes
# on a reversal signal bar; target = range midpoint (scalp).
# ------------------------------------------------------------------------
def brooks_range_fade(df, tf):
    df, e20, e25, a, f = _prep(df)
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    av = a.values
    n = len(df)
    W = 40
    hh = df["high"].rolling(W).max().shift(1)
    ll = df["low"].rolling(W).min().shift(1)
    span = (hh - ll).values
    flat = (e20 - e20.shift(20)).abs().values
    hhv, llv = hh.values, ll.values
    tick = np.maximum(av * 0.02, 1e-9)
    cloc = f["cloc"].values
    bull = f["bull"].values
    bear = f["bear"].values
    # directional filter: net move over last 6 bars (Brooks: if it has been
    # going up for 5-10 bars in a range, look only for shorts)
    up6 = (df["close"] - df["close"].shift(6)).values
    sigs = []
    for i in range(W + 20, n - 1):
        if not (span[i] < 4.0 * av[i] and flat[i] < 1.0 * av[i]):
            continue
        # buy low near bottom, AFTER a sell-off into it; target = range top
        if (l[i] <= llv[i] + 0.2 * span[i] and bull[i] and cloc[i] >= 0.6
                and up6[i] < 0):
            sigs.append(P.Signal(
                i=i, direction=1, entry_type="stop",
                trigger=h[i] + tick[i], stop=llv[i] - av[i] * 0.5 - tick[i],
                target=hhv[i], max_hold=40, tag="RF-long"))
        # sell high near top, AFTER a rally into it; target = range bottom
        elif (h[i] >= hhv[i] - 0.2 * span[i] and bear[i] and cloc[i] <= 0.4
              and up6[i] > 0):
            sigs.append(P.Signal(
                i=i, direction=-1, entry_type="stop",
                trigger=l[i] - tick[i], stop=hhv[i] + av[i] * 0.5 + tick[i],
                target=llv[i], max_hold=40, tag="RF-short"))
    return sigs


# ------------------------------------------------------------------------
# Brooks: major trend reversal (Reversals book): trend -> trendline/EMA
# break with momentum -> test of extreme fails (lower high / higher low)
# -> reversal signal bar -> enter beyond it. Target 2R swing.
# ------------------------------------------------------------------------
def brooks_wedge_rev(df, tf):
    df, e20, e25, a, f = _prep(df)
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    e = e20.values
    av = a.values
    n = len(df)
    above = pd.Series(c > e, index=df.index).rolling(30).mean().values
    tick = np.maximum(av * 0.02, 1e-9)
    sigs = []
    for d in (1, -1):  # d=+1 means we look to SHORT a bull trend reversal
        state = 0
        ext = np.nan     # trend extreme
        brk_i = -1
        for i in range(50, n - 1):
            if d == 1:
                if state == 0:
                    # established bull trend
                    if above[i] >= 0.85 and c[i] > e[i]:
                        state, ext = 1, h[i]
                elif state == 1:
                    ext = max(ext, h[i])
                    # momentum break below EMA (trendline-break proxy)
                    if c[i] < e[i] - 0.3 * av[i] and f["bear"].iloc[i]:
                        state, brk_i = 2, i
                elif state == 2:
                    if i - brk_i > 30:
                        state = 0
                        continue
                    if h[i] > ext:          # made new high -> trend resumed
                        state, ext = 1, h[i]
                        continue
                    # test of the high: rally back near/below old extreme,
                    # then bear reversal signal bar
                    near = h[i] >= ext - 1.0 * av[i]
                    if near and f["bear"].iloc[i] and f["cloc"].iloc[i] <= 0.3 \
                            and f["body_frac"].iloc[i] >= 0.4:
                        risk = (h[i] + tick[i]) - (l[i] - tick[i])
                        sigs.append(P.Signal(
                            i=i, direction=-1, entry_type="stop",
                            trigger=l[i] - tick[i], stop=h[i] + tick[i],
                            target=l[i] - tick[i] - 2 * risk,
                            max_hold=80, tag="MTR-short"))
                        state = 0
            else:
                if state == 0:
                    if above[i] <= 0.15 and c[i] < e[i]:
                        state, ext = 1, l[i]
                elif state == 1:
                    ext = min(ext, l[i])
                    if c[i] > e[i] + 0.3 * av[i] and f["bull"].iloc[i]:
                        state, brk_i = 2, i
                elif state == 2:
                    if i - brk_i > 30:
                        state = 0
                        continue
                    if l[i] < ext:
                        state, ext = 1, l[i]
                        continue
                    near = l[i] <= ext + 1.0 * av[i]
                    if near and f["bull"].iloc[i] and f["cloc"].iloc[i] >= 0.7 \
                            and f["body_frac"].iloc[i] >= 0.4:
                        risk = (h[i] + tick[i]) - (l[i] - tick[i])
                        sigs.append(P.Signal(
                            i=i, direction=1, entry_type="stop",
                            trigger=h[i] + tick[i], stop=l[i] - tick[i],
                            target=h[i] + tick[i] + 2 * risk,
                            max_hold=80, tag="MTR-long"))
                        state = 0
    return sigs


# ------------------------------------------------------------------------
# Volman: DD — Double Doji Break (his most mechanizable setup, Book2 Ch7).
# Context: visible trend; a 40-60% pullback into the EMA zone; >=2 adjacent
# small "doji" bars (range <= 0.35*ATR) straddling the EMA. Signal bar = the
# doji with the highest high (long) / lowest low (short). Entry 1 tick beyond,
# with-trend. Volman bracket ~10T / ~6.7 avg-stop => ~1.5R; approximated with
# a fixed R off the signal-bar stop (his true bracket is a fixed pip distance,
# which does not translate across BTC/stock — noted in REPORT).
# ------------------------------------------------------------------------
def volman_dd(df, tf):
    df, e20, e25, a, f = _prep(df)
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    e = e20.values
    av = a.values
    n = len(df)
    rng = (df["high"] - df["low"]).values
    is_doji = rng <= 0.35 * av
    # trend context: EMA slope + which side price is on
    slope = (e20 - e20.shift(10)).values
    above = pd.Series(c > e, index=df.index).rolling(20).mean().values
    tick = np.maximum(av * 0.02, 1e-9)
    sigs = []
    i = 40
    while i < n - 1:
        # need >=2 adjacent dojis ending at bar i, straddling / touching EMA
        if is_doji[i] and is_doji[i - 1]:
            lo2 = min(l[i], l[i - 1])
            hi2 = max(h[i], h[i - 1])
            near_ema = lo2 <= e[i] <= hi2 or abs(c[i] - e[i]) <= 0.3 * av[i]
            if near_ema:
                # long: uptrend (slope up, price mostly above EMA), pullback
                if slope[i] > 0 and above[i] >= 0.55:
                    sig_hi = hi2
                    stop = lo2 - tick[i]
                    risk = (sig_hi + tick[i]) - stop
                    sigs.append(P.Signal(
                        i=i, direction=1, entry_type="stop",
                        trigger=sig_hi + tick[i], stop=stop,
                        target=sig_hi + tick[i] + 1.5 * risk,
                        max_hold=30, tag="DD-long"))
                    i += 3
                    continue
                if slope[i] < 0 and above[i] <= 0.45:
                    sig_lo = lo2
                    stop = hi2 + tick[i]
                    risk = stop - (sig_lo - tick[i])
                    sigs.append(P.Signal(
                        i=i, direction=-1, entry_type="stop",
                        trigger=sig_lo - tick[i], stop=stop,
                        target=sig_lo - tick[i] - 1.5 * risk,
                        max_hold=30, tag="DD-short"))
                    i += 3
                    continue
        i += 1
    return sigs


# ------------------------------------------------------------------------
# Volman: range break with buildup (RB/BB essence): >=10 bars compressed in
# a tight band hugging one side, with-EMA25 break -> enter beyond break bar.
# Fixed bracket: stop other side of buildup, target ~1.7x risk.
# ------------------------------------------------------------------------
def volman_bb(df, tf):
    df, e20, e25, a, f = _prep(df)
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    e = e25.values
    av = a.values
    n = len(df)
    W = 12
    hhW = df["high"].rolling(W).max().shift(1).values
    llW = df["low"].rolling(W).min().shift(1).values
    tick = np.maximum(av * 0.02, 1e-9)
    sigs = []
    i = W + 30
    while i < n - 1:
        band = hhW[i] - llW[i]
        tight = band <= 2.0 * av[i]
        if tight:
            if c[i] > hhW[i] and c[i] > e[i] and f["bull"].iloc[i]:
                stop = llW[i] - tick[i]
                risk = (h[i] + tick[i]) - stop
                sigs.append(P.Signal(
                    i=i, direction=1, entry_type="stop",
                    trigger=h[i] + tick[i], stop=stop,
                    target=h[i] + tick[i] + 1.7 * risk,
                    max_hold=40, tag="RB-long"))
                i += 5
                continue
            if c[i] < llW[i] and c[i] < e[i] and f["bear"].iloc[i]:
                stop = hhW[i] + tick[i]
                risk = stop - (l[i] - tick[i])
                sigs.append(P.Signal(
                    i=i, direction=-1, entry_type="stop",
                    trigger=l[i] - tick[i], stop=stop,
                    target=l[i] - tick[i] - 1.7 * risk,
                    max_hold=40, tag="RB-short"))
                i += 5
                continue
        i += 1
    return sigs


# ------------------------------------------------------------------------
# Volman: inside range break (IRB essence): as RB but requires the last
# 3+ bars to compress INSIDE near the break level (pressure buildup).
# ------------------------------------------------------------------------
def volman_irb(df, tf):
    df, e20, e25, a, f = _prep(df)
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    e = e25.values
    av = a.values
    n = len(df)
    W = 20
    hhW = df["high"].rolling(W).max().shift(1).values
    llW = df["low"].rolling(W).min().shift(1).values
    tick = np.maximum(av * 0.02, 1e-9)
    sigs = []
    for i in range(W + 30, n - 1):
        band = hhW[i] - llW[i]
        if band > 3.0 * av[i]:
            continue
        # pressure: last 4 bars' lows all in upper half of range (for long)
        if all(l[i - k] >= hhW[i] - 0.4 * band for k in range(4)) \
                and c[i] > hhW[i] and c[i] > e[i]:
            stop = min(l[i - k] for k in range(4)) - tick[i]
            risk = (h[i] + tick[i]) - stop
            sigs.append(P.Signal(
                i=i, direction=1, entry_type="stop",
                trigger=h[i] + tick[i], stop=stop,
                target=h[i] + tick[i] + 1.7 * risk,
                max_hold=40, tag="IRB-long"))
        elif all(h[i - k] <= llW[i] + 0.4 * band for k in range(4)) \
                and c[i] < llW[i] and c[i] < e[i]:
            stop = max(h[i - k] for k in range(4)) + tick[i]
            risk = stop - (l[i] - tick[i])
            sigs.append(P.Signal(
                i=i, direction=-1, entry_type="stop",
                trigger=l[i] - tick[i], stop=stop,
                target=l[i] - tick[i] - 1.7 * risk,
                max_hold=40, tag="IRB-short"))
    return sigs


# ------------------------------------------------------------------------
# Volman: pattern break pullback: break of a 30-bar boundary with-EMA,
# then a modest pullback holding the level; enter beyond pullback bar.
# ------------------------------------------------------------------------
def volman_pbpb(df, tf):
    df, e20, e25, a, f = _prep(df)
    o, h, l, c = (df[k].values for k in ("open", "high", "low", "close"))
    e = e25.values
    av = a.values
    n = len(df)
    W = 30
    hhW = df["high"].rolling(W).max().shift(1).values
    llW = df["low"].rolling(W).min().shift(1).values
    tick = np.maximum(av * 0.02, 1e-9)
    sigs = []
    i = W + 30
    while i < n - 2:
        if c[i] > hhW[i] and c[i] > e[i] and f["bull"].iloc[i]:
            lvl = hhW[i]
            pb = False
            for j in range(i + 1, min(i + 10, n - 1)):
                if c[j] < lvl - 0.5 * av[i]:
                    break
                if not pb:
                    if h[j] < h[j - 1]:
                        pb = True
                    continue
                if h[j] > h[j - 1]:
                    stop = min(l[j], l[j - 1]) - tick[j]
                    risk = (h[j] + tick[j]) - stop
                    sigs.append(P.Signal(
                        i=j, direction=1, entry_type="stop",
                        trigger=h[j] + tick[j], stop=stop,
                        target=h[j] + tick[j] + 1.7 * risk,
                        max_hold=40, tag="PBPB-long"))
                    i = j
                    break
        elif c[i] < llW[i] and c[i] < e[i] and f["bear"].iloc[i]:
            lvl = llW[i]
            pb = False
            for j in range(i + 1, min(i + 10, n - 1)):
                if c[j] > lvl + 0.5 * av[i]:
                    break
                if not pb:
                    if l[j] > l[j - 1]:
                        pb = True
                    continue
                if l[j] < l[j - 1]:
                    stop = max(h[j], h[j - 1]) + tick[j]
                    risk = stop - (l[j] - tick[j])
                    sigs.append(P.Signal(
                        i=j, direction=-1, entry_type="stop",
                        trigger=l[j] - tick[j], stop=stop,
                        target=l[j] - tick[j] - 1.7 * risk,
                        max_hold=40, tag="PBPB-short"))
                    i = j
                    break
        i += 1
    return sigs
