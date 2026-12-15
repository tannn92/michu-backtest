"""Cross-sectional momentum (PortfolioStrategy, decision #018) — market-neutral
candidate, OVERFIT-SUSPECT (see caveat).

Rank the universe by trailing return; long the top, short the bottom — dollar-neutral.

CAVEAT (QA provenance audit 2026-07-02, ref xsm-overfit-provenance): params
(lookback=14, k=2, crash 0.80/0.3/20) were SELECTED from a broad in-sample sweep
(v1-v29, docs/alpha-research-backlog.md L36) and the crash filter was fit to observed
drawdown — treat as OVERFIT-SUSPECT, not clean OOS. The earlier "all 3 walk-forward
thirds positive / DD 37%→29% / +195%" figures were on the ORIGINAL research universe and
do NOT reproduce on the 9-coin 2025-26 basket (third1 = −18%; PRODUCTION real = −2.6%
under the $200 session cap — see memory michu-xsmomentum-sim-artifact; the "+258%" raw
runs disable the cap and carry ~54% DD). A clean read needs a FORWARD paper-trade with
FROZEN params on unseen data. Size SMALL / do NOT deploy on these figures alone.

Daily rebalance (stateless: weights recomputed each portfolio-bar from ctx). Best on a daily
timeframe over a basket of liquid names.
"""
from __future__ import annotations

from hlbot.core.strategy import Context, PortfolioStrategy


class CrossSectionalMomentum(PortfolioStrategy):
    name = "xs_momentum"

    def __init__(self, *, lookback: int = 14, k: int = 2, gross: float = 1.0,
                 crash_filter: bool = True, crash_vol_window: int = 20,
                 crash_pct: float = 0.80, crash_scale: float = 0.3,
                 min_symbols: int | None = None) -> None:
        self.lookback = lookback
        self.k = k
        self.gross = gross
        self.crash_filter = crash_filter
        self.crash_vol_window = crash_vol_window
        self.crash_pct = crash_pct
        self.crash_scale = crash_scale
        # Require the FULL configured basket present before trading. Without this, a
        # mixed-listing universe (late-listing alts) lets the feed pre-roll with only
        # the early names (e.g. BTC/ETH), so decide() trades a degenerate 2-coin book
        # at collapsed k → oversized legs → Guardian halt before the real basket ever
        # trades. Set to the universe size to gate the whole basket in together.
        self.min_symbols = min_symbols

    @property
    def warmup(self) -> int:
        return max(self.lookback, self.crash_vol_window) + 2

    def decide(self, ctx: Context) -> dict:
        syms = ctx.symbols()
        if len(syms) < max(2, self.min_symbols or 2):
            return {}  # hold until the full configured basket is present
        mom = {}
        for s in syms:
            if ctx.bar_count(s) < self.warmup:
                return {}  # warm up the whole basket together
            close = ctx.history(s)["close"]
            past = float(close.iloc[-1 - self.lookback])
            if past <= 0:
                return {}
            mom[s] = float(close.iloc[-1]) / past - 1.0

        ranked = sorted(syms, key=lambda s: mom[s])
        k = min(self.k, len(ranked) // 2)
        if k == 0:
            return {}
        shorts, longs = ranked[:k], ranked[-k:]

        half = self.gross / 2.0
        weights = {s: half / k for s in longs}
        weights.update({s: -half / k for s in shorts})

        # momentum-crash protection: scale exposure down in high-BTC-vol regimes.
        if self.crash_filter and "BTC" in syms:
            ret = ctx.history("BTC")["close"].pct_change()
            rv = ret.rolling(self.crash_vol_window).std()
            cur = rv.iloc[-1]
            thr = rv.iloc[:-1].quantile(self.crash_pct)
            if cur == cur and thr == thr and cur > thr:
                weights = {s: w * self.crash_scale for s, w in weights.items()}
        return weights
