"""Strategy registry (PM/Quant-owned).

Lets the backtest runner / CLI instantiate a strategy by config name without
importing concrete classes directly:

    from hlbot.strategies import build_strategy
    strat = build_strategy("ema_rsi", **params)   # params from configs
"""
from __future__ import annotations

from hlbot.core.strategy import Strategy
from hlbot.strategies.al_brooks_h2 import AlBrooksH2
from hlbot.strategies.asian_session import AsianSessionStrategy
from hlbot.strategies.breakout_pullback import BreakoutPullback
from hlbot.strategies.failed_breakout import FailedBreakout
from hlbot.strategies.ii_breakout import IiBreakout
from hlbot.strategies.awesome import AwesomeOscillatorStrategy
from hlbot.strategies.candlestick_reversal import CandlestickReversalStrategy
from hlbot.strategies.double_tap_fakeout import DoubleTapFakeout
from hlbot.strategies.ema_rsi import EmaRsiStrategy
from hlbot.strategies.funding_fade import FundingFadeStrategy
from hlbot.strategies.impulse_ob import ImpulseOrderBlockStrategy
from hlbot.strategies.liquidity_sweep import LiquiditySweepChochStrategy
from hlbot.strategies.mean_reversion import MeanReversionStrategy
from hlbot.strategies.orb import OpeningRangeBreakout
from hlbot.strategies.trend_pullback import TrendPullback
from hlbot.strategies.pdhl_sweep import PdhlSweep
from hlbot.strategies.quasimodo import Quasimodo
from hlbot.strategies.regime_switch import RegimeSwitchStrategy
from hlbot.strategies.rsi2_meanrev import Rsi2MeanReversion
from hlbot.strategies.rsi_divergence import RsiDivergenceStrategy
from hlbot.strategies.squeeze_breakout import SqueezeBreakout
from hlbot.strategies.template_xau import TemplateXau
from hlbot.strategies.trend_overlay import TrendOverlayPortfolio, TrendOverlayStrategy
from hlbot.strategies.volman_combi import VolmanCombi
from hlbot.strategies.volman_turns import VolmanPullbackReversal, VolmanTradeForFailure
from hlbot.strategies.vwap_reversion import VwapReversion
from hlbot.strategies.wedge_breakout import WedgeBreakout
from hlbot.strategies.wyckoff_score import WyckoffScoreStrategy
from hlbot.strategies.wyckoff_vp import WyckoffVPStrategy
from hlbot.strategies.xs_momentum import CrossSectionalMomentum

__all__ = [
    "REGISTRY", "build_strategy",
    "EmaRsiStrategy", "MeanReversionStrategy", "RegimeSwitchStrategy", "FundingFadeStrategy",
]

REGISTRY: dict[str, type[Strategy]] = {
    TemplateXau.name: TemplateXau,
    AlBrooksH2.name: AlBrooksH2,
    BreakoutPullback.name: BreakoutPullback,
    FailedBreakout.name: FailedBreakout,
    IiBreakout.name: IiBreakout,
    AwesomeOscillatorStrategy.name: AwesomeOscillatorStrategy,
    AsianSessionStrategy.name: AsianSessionStrategy,
    CandlestickReversalStrategy.name: CandlestickReversalStrategy,
    EmaRsiStrategy.name: EmaRsiStrategy,
    MeanReversionStrategy.name: MeanReversionStrategy,
    RegimeSwitchStrategy.name: RegimeSwitchStrategy,
    ImpulseOrderBlockStrategy.name: ImpulseOrderBlockStrategy,
    LiquiditySweepChochStrategy.name: LiquiditySweepChochStrategy,
    # funding_fade needs a funding_provider injected -> build via build_strategy(..., funding_provider=...)
    FundingFadeStrategy.name: FundingFadeStrategy,
    Rsi2MeanReversion.name: Rsi2MeanReversion,
    RsiDivergenceStrategy.name: RsiDivergenceStrategy,
    VwapReversion.name: VwapReversion,
    SqueezeBreakout.name: SqueezeBreakout,
    CrossSectionalMomentum.name: CrossSectionalMomentum,
    DoubleTapFakeout.name: DoubleTapFakeout,
    Quasimodo.name: Quasimodo,
    PdhlSweep.name: PdhlSweep,
    OpeningRangeBreakout.name: OpeningRangeBreakout,
    TrendPullback.name: TrendPullback,
    WedgeBreakout.name: WedgeBreakout,
    VolmanCombi.name: VolmanCombi,
    VolmanPullbackReversal.name: VolmanPullbackReversal,
    VolmanTradeForFailure.name: VolmanTradeForFailure,
    WyckoffVPStrategy.name: WyckoffVPStrategy,
    WyckoffScoreStrategy.name: WyckoffScoreStrategy,
    TrendOverlayStrategy.name: TrendOverlayStrategy,
    TrendOverlayPortfolio.name: TrendOverlayPortfolio,
}


def build_strategy(name: str, **params) -> Strategy:
    """Instantiate a registered strategy by name with keyword params."""
    try:
        cls = REGISTRY[name]
    except KeyError:
        raise KeyError(f"unknown strategy {name!r}; known: {sorted(REGISTRY)}") from None
    return cls(**params)
