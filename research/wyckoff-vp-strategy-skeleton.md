# WyckoffVP Strategy — build skeleton (spec, NOT production code yet)

Grounded in the real engine interface (`hlbot/strategies/candlestick_reversal.py`, `hlbot/core/strategy.py`):
- `class X(Strategy)`: `name`, `__init__(**params)`, `@property warmup -> int`, `on_bar(candle, ctx) -> Signal`.
- ctx API: `ctx.position(sym)` (None / Position.side), `ctx.history(sym)` → DataFrame[open,high,low,close,volume].
- `Signal(Side.LONG|SHORT|FLAT, stop_loss=, take_profit=, limit_price=, reason=)`. SL/TP carried on Signal (#016).
- **STATELESS rolling-window recompute each bar** (ADR #001 backtest==live; deterministic). No mutable cross-bar state.

## 1. Feature layer (pure functions on the rolling df — new file `hlbot/strategies/volume_profile.py`)
```
def volume_profile(df, window:int, bins:int=48) -> VP:
    # slice last `window` bars; price grid = linspace(low.min, high.max, bins+1)
    # distribute each bar's volume across the [low,high] range it spans (uniform split per overlapped bin)
    # hist[bin] = sum volume. Returns:
    #   vpoc   = price of argmax(hist)
    #   va_low, va_high = expand outward from vpoc bin until cum vol >= 0.682*total  (Value Area)
    #   hvn = local maxima of hist (peaks, prominence-gated); lvn = local minima (valleys)
    #   naked_vpoc(s) = prior-window VPOCs never since revisited (optional)
def vwap(df, window:int|None) -> float        # rolling or anchored Σ(typical*vol)/Σvol
```
VP is computed on TWO scopes (book2 5.3): (a) **structure-anchored** window for T1/T2 entries; (b) **session/rolling**
window for value-area trades + macro HVN targets. Both from OHLCV — no L2 (Part 6 order-flow deferred, no data).

## 2. Directional gates (book1 + book2 5.7) — both must agree before any structural entry
- `accumulation_score(df) ∈ [-1,1]` — 6-sign objective bias (book1): w1*test_A + w2*test_B + w3*phaseC_falsebreak(max w)
  + w4*phaseD_bar + w5*(-vol_slope) + w6*weis_balance.
- `bias_score(df, vp, vwap) ∈ [-1,1]` — VP directional gate (book2 5.7.2): last-HVN side + count(operating-levels-in-
  favor: VPOC/VWAP/HVN/VAL below=long) + (price vs BOTH vwap&vpoc) + va_migration_sign (trend health 5.7.3).
- GATE: take a long only if `sign(price-vpoc)==+1 AND accumulation_score>θ AND bias_score>θ` (mirror for short).
  VWAP≈VPOC (|vwap-vpoc|<ε) ⇒ "balanced" flag → only value-area range-fade allowed, no structural breakout.

## 3. Setups (each = a stateless detector returning an entry or None)
- **T1 Spring (Phase C, reversal):** price pokes below structure low / VAL (a LVN), then closes back ABOVE VAL/VWAP/
  structure-low (book2 5.7.2(d) context-prevails: must RECLAIM or it's distributive → skip). Trigger = reclaim bar
  (SOS-type: wide range, close in top third, vol high) OR no-supply test. SL = below the spring low (the LVN). TP1 =
  nearest HVN / VPOC; TP2 = VAH / opposite extreme.
- **T2 LPS / Continuation (Phase D / book2 5.8.3):** after breakout above VA, price tests just OUTSIDE the value edge
  (long: test above VAH; short: below VAL), holds → continuation. SL beyond the LVN edge; TP next HVN.
- **Value-area regime (book2 5.8, balanced):** Range-fade (inside VA → buy VAL/sell VAH→VPOC); Reversion (re-enter VA →
  traverse to opposite extreme, decision at VPOC); Failed-reversion (rejected at VPOC → flip to continuation). Gate by
  the "balanced" flag. Lower priority than T1/T2; may ship later.

## 4. Position management (book2 5.7.5 — authoritative SL/TP)
ENTRY trigger ON an operating level; **SL = at a LVN** (prior-rejection zone, not a fixed %); **TP = at an HVN** (magnet).
Fixed-risk sizing handled by engine via Signal SL (michu 0.2%/trade). maker_entry option = rest limit at the level.

## 5. Class skeleton
```python
class WyckoffVPStrategy(Strategy):
    name = "wyckoff_vp"
    def __init__(self, *, struct_window=240, session_window=96, bins=48, vp_va=0.682,
                 acc_theta=0.34, bias_theta=0.34, enable_value_area=False, maker_entry=False,
                 warmup_bars=600): ...
    @property
    def warmup(self): return self._warmup
    def on_bar(self, candle, ctx):
        pos = ctx.position(candle.symbol)
        if pos and pos.side is not Side.FLAT: return Signal(pos.side, reason="hold")
        df = ctx.history(candle.symbol)
        if len(df) < self._warmup: return Signal(Side.FLAT, reason="warmup")
        vp_s = volume_profile(df, self.struct_window, self.bins)     # structure scope
        vw   = vwap(df, self.session_window)
        acc  = accumulation_score(df); bias = bias_score(df, vp_s, vw)
        # T1 then T2; each checks the AND-gate + context-reclaim; returns Signal(SL@lvn, TP@hvn) or None
        for setup in (self._t1_spring, self._t2_continuation):
            sig = setup(df, candle, vp_s, vw, acc, bias)
            if sig is not None: return sig
        return Signal(Side.FLAT, reason="no-setup")
```

## 6. Validation plan (before paper, never skip)
Backtest via PRODUCTION path `run_from_config` (NOT a sim shim — michu xs_momentum "+195%" was a sim mirage).
Battery #026 + Deflated-Sharpe gate (`hlbot/backtest/deflated_sharpe.py`, DSR>0.95) counting the FULL param grid as the
trial budget. Honest caveat: Wyckoff mechanization risks the same overtrade-without-confluence failure that killed the
SMC patterns — the double directional gate (acc AND bias) + SL@LVN selectivity is the defense; expect LOW trade
frequency (book1: "vast majority of moves are random — be highly selective"). Report failures honestly; do not ship a
setup that only passes via a single lucky param cell.

## 7. QA gatekeeping criteria (MUST honor in the build — from QA, session +12h)
1. PRODUCTION-PATH ONLY: backtest via run_from_config/engine (ADR #001) — NO sim shim / vectorised shortcut.
2. CLOSED-BARS-ONLY: VP/VWAP computed from ctx.history() (already closed bars). Do NOT use the forming bar's H/L to
   compute the profile and enter the SAME bar = look-ahead. Enter at signal-bar CLOSE or next open.
3. REALISTIC FILL: enter at an achievable price (signal-bar close = taker, or honest maker limit with limit_good_bars +
   fill only when price actually crosses). NEVER assume a fill at a VPOC/VAL/VAH touch (price may sit inside the bar range
   and never fill) — classic optimism bug.
4. HONEST DSR: N = FULL param grid swept (window/bins/va_fraction/node_prominence/rr/universe/tf); variance over full grid;
   no cherry-pick. SRhat must clearly exceed SR0 hurdle (candlestick failed because SRhat<SR0).
5. MIN trades ≥100-200; walk-forward OOS ≥0.5×IS + regime split; cost-robust (HL fee+slippage); universe-dependence=red flag.
