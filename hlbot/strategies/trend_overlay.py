"""SMA trend-overlay strategy (#014, PM overlay-engine-repr).

A deliberately minimal regime filter used to reproduce the pandas trend-overlay
study inside the production engine (``assemble_from_config`` + ``run_backtest``):

    hold 100% long while ``close > SMA(sma_len)``, else flat.

The SMA is a simple mean of the last ``sma_len`` closes *including the current
bar*, exactly matching pandas ``close.rolling(sma_len).mean()``. The decision is
causal: it reads only the current *closed* bar, and the engine fills the order at
the next bar's open — this reproduces the study's ``pos = cond.shift(1)``
no-look-ahead convention (decide on close_t, earn the return of t+1).

Sizing/stop are *not* the strategy's concern (decision #016): it emits a bare
LONG/FLAT signal; the risk config sizes it to 100% notional and, for a faithful
long/flat overlay, uses never-firing stops (see the overlay config).
"""
from __future__ import annotations

import math

from hlbot.core.strategy import Context, PortfolioStrategy, Strategy
from hlbot.core.types import Candle, Side, Signal

# Daily-bar annualization factor for realized-vol (research spec: sqrt(365) for 1d bars).
_ANNUALIZE_DAILY = math.sqrt(365.0)


class TrendOverlayStrategy(Strategy):
    name = "trend_overlay"

    def __init__(self, *, sma_len: int = 200) -> None:
        if sma_len < 1:
            raise ValueError("sma_len must be >= 1")
        self.sma_len = int(sma_len)

    @property
    def warmup(self) -> int:
        # Need ``sma_len`` closes to form the SMA (pandas rolling(sma_len) is NaN
        # until then, i.e. flat).
        return self.sma_len

    def on_bar(self, candle: Candle, ctx: Context) -> Signal:
        df = ctx.history(candle.symbol)
        if len(df) < self.sma_len:
            return Signal(Side.FLAT, reason="warmup")
        sma = float(df["close"].tail(self.sma_len).mean())
        if candle.close > sma:
            return Signal(Side.LONG, reason=f"close>{self.sma_len}sma")
        return Signal(Side.FLAT, reason=f"close<=sma:flat")


class TrendOverlayPortfolio(PortfolioStrategy):
    """Target-weight (allocation-mode) form of the overlay — the LIVE-path vehicle
    (#014, overlay-alloc-path). Emits a per-symbol target weight sized by
    ``PortfolioRiskManager`` (target notional = weight × equity, decision #018), which
    is the clean allocation-mode sizing — NO 100%-notional / phantom-stop config hack.

    Per symbol in the feed universe: ``target_weight`` when ``close > SMA(sma_len)``,
    else ``0.0`` (an *active* flat so the risk manager closes any open leg). Same causal
    SMA read as :class:`TrendOverlayStrategy`; the ``PortfolioBarEngine`` fills next bar.

    ``target_weight`` default 0.20 — the conservative Risk-confirmed FIRST-DEPLOY f for
    ETH-perp 1x (portfolio-DD ≈ 0.20 × strategy-DD, wide buffer under Risk's ≤20% ceiling
    given QA's band-drift DD-underestimate finding). Safe-by-default: never the aggressive
    post-ramp 0.30, so a no-config instantiation can't over-size; ramp to 0.30 is an
    explicit config change after ≥3mo forward-paper. ``max_leverage=1`` in the risk config
    is the hard ceiling; ``f`` is the primary control.

    VOLATILITY TARGETING (research/voltarget-overlay-research.md, PM 2026-07-06):
    when ``target_vol`` is set, the long-weight is scaled by realized vol so the strategy
    holds a roughly constant risk budget instead of a fixed notional::

        weight = target_weight × clip(target_vol / realized_vol, 0.0, vol_cap)

    ``realized_vol`` is the annualized (sqrt(365), daily bars) std of the symbol's per-bar
    returns over the last ``vol_lookback`` **closed** bars — computed causally from
    ``ctx.history(sym)`` (same no-look-ahead convention as the SMA read; the engine fills
    next bar). ``vol_cap=1.0`` = de-risk-ONLY (michu 1x mandate: scale DOWN when vol is high,
    never lever UP above ``target_weight``); ``vol_cap>1`` would need leverage. Vol-targeting
    is a risk refinement, not new alpha. PRODUCTION-engine (majors basket 2021-2026, taker+slip
    6.5bps, rebalance-band 20%): DD 50.4%->27.0% (~halved) for a MODEST Sharpe uplift 0.840->0.892;
    return traded off +412%->+191%. (The idealized pandas probe in voltarget-overlay-research.md
    overstated the Sharpe gain; the engine number is the faithful one -- xs_momentum sim-artifact lesson.)

    BACKWARD-COMPAT: ``target_vol=None`` (the default) is byte-identical to the plain fixed
    ``target_weight`` overlay — the vol scale is never computed and the plain path is untouched.
    """
    name = "trend_overlay_portfolio"

    def __init__(
        self,
        *,
        sma_len: int = 200,
        target_weight: float = 0.20,
        target_vol: float | None = None,
        vol_lookback: int = 30,
        vol_cap: float = 1.0,
    ) -> None:
        if sma_len < 1:
            raise ValueError("sma_len must be >= 1")
        if vol_lookback < 2:
            raise ValueError("vol_lookback must be >= 2 (need >=2 returns for a std)")
        if target_vol is not None and target_vol < 0:
            raise ValueError("target_vol must be >= 0 (or None to disable vol-targeting)")
        if vol_cap < 0:
            raise ValueError("vol_cap must be >= 0")
        self.sma_len = int(sma_len)
        self.target_weight = float(target_weight)
        self.target_vol = None if target_vol is None else float(target_vol)
        self.vol_lookback = int(vol_lookback)
        self.vol_cap = float(vol_cap)

    @property
    def warmup(self) -> int:
        # Plain path: exactly sma_len (byte-identical to the fixed-weight overlay). With
        # vol-targeting on, also require vol_lookback+1 closes for the returns window — sma_len
        # (200) normally dominates vol_lookback (~30), so this only bites if a caller inverts them.
        if self.target_vol is None:
            return self.sma_len
        return max(self.sma_len, self.vol_lookback + 1)

    def _vol_scale(self, close) -> float:
        """Causal vol-targeting multiplier for the long-weight, clipped to [0, vol_cap].

        ``realized_vol`` = annualized std (sqrt(365), daily) of the last ``vol_lookback``
        per-bar returns from the closed-bar history. ZERO/WARMUP GUARD: if realized_vol is
        non-finite or ~0 (constant price / not enough returns), return 0.0 — i.e. stay FLAT.
        This is the conservative choice: a 0 (or near-0) denominator would otherwise blow the
        scale up to the cap on essentially no information, so we decline to size instead of
        max-sizing. It matches the strategy's warmup-flat convention and only bites in
        degenerate constant-price windows (past sma_len warmup there are always >> vol_lookback
        returns available)."""
        rets = close.pct_change().dropna()
        if len(rets) < self.vol_lookback:
            return 0.0
        realized_vol = float(rets.tail(self.vol_lookback).std()) * _ANNUALIZE_DAILY
        if not math.isfinite(realized_vol) or realized_vol <= 1e-12:
            return 0.0
        scale = self.target_vol / realized_vol
        return max(0.0, min(self.vol_cap, scale))

    def decide(self, ctx: Context) -> dict:
        weights: dict[str, float] = {}
        for sym in ctx.symbols():
            df = ctx.history(sym)
            if len(df) < self.sma_len:
                weights[sym] = 0.0  # warmup -> active flat (RM closes any stray leg)
                continue
            close = df["close"]
            sma = float(close.tail(self.sma_len).mean())
            if float(close.iloc[-1]) > sma:
                if self.target_vol is None:
                    weights[sym] = self.target_weight  # plain path (byte-identical)
                else:
                    weights[sym] = self.target_weight * self._vol_scale(close)
            else:
                weights[sym] = 0.0
        return weights
