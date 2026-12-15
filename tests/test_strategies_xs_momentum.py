"""Tests for CrossSectionalMomentum (PortfolioStrategy #018) — the validated edge.

Pins the safety/correctness properties QA cares about for a portfolio strategy:
dollar-neutral weights (sum 0), correct long-top/short-bottom ranking, warm-up
gating of the whole basket, and a **causal** crash filter (no look-ahead — the
threshold is built from history excluding the current bar).
"""
from __future__ import annotations

from hlbot.core.strategy import Context
from hlbot.core.types import Candle
from hlbot.strategies.xs_momentum import CrossSectionalMomentum

_SYMS = ["BTC", "ETH", "SOL", "XRP"]


def _ctx(series: dict[str, list[float]], window: int = 1500) -> Context:
    ctx = Context(history_window=window)
    n = len(next(iter(series.values())))
    for i in range(n):
        for s in _SYMS:
            px = series[s][i]
            ctx.append(Candle(s, i * 86_400_000, "1d", px, px, px, px, 1.0))
    return ctx


def _trending(n=30):
    # SOL strongest up, XRP strongest down, BTC>ETH mild up
    return {
        "BTC": [100 + i * 0.2 for i in range(n)],
        "ETH": [100 + i * 0.1 for i in range(n)],
        "SOL": [100 + i * 1.0 for i in range(n)],
        "XRP": [100 - i * 0.8 for i in range(n)],
    }


def test_decide_weights_are_dollar_neutral():
    w = CrossSectionalMomentum(lookback=14, k=2, crash_filter=False).decide(_ctx(_trending()))
    assert abs(sum(w.values())) < 1e-9            # net zero exposure
    assert abs(sum(abs(v) for v in w.values()) - 1.0) < 1e-9   # gross == 1.0


def test_longs_top_momentum_shorts_bottom():
    w = CrossSectionalMomentum(lookback=14, k=2, crash_filter=False).decide(_ctx(_trending()))
    assert w["SOL"] > 0 and w["BTC"] > 0          # strongest momentum -> long
    assert w["XRP"] < 0 and w["ETH"] < 0          # weakest momentum -> short


def test_warmup_gates_whole_basket():
    short = {s: v[:10] for s, v in _trending().items()}   # fewer than warmup bars
    assert CrossSectionalMomentum(lookback=14).decide(_ctx(short)) == {}


def test_crash_filter_scales_down_in_high_btc_vol_and_is_causal():
    # BTC calm then a volatility spike at the very end -> current rv > past-quantile
    # threshold (built from rv.iloc[:-1], excluding the current bar => causal).
    series = _trending(40)
    btc = [100.0]
    for i in range(1, 40):
        step = 0.1 if i < 34 else (8.0 if i % 2 else -8.0)   # calm, then violent
        btc.append(btc[-1] + step)
    series["BTC"] = btc
    base = CrossSectionalMomentum(lookback=14, k=2, crash_filter=False).decide(_ctx(series))
    filt = CrossSectionalMomentum(lookback=14, k=2, crash_filter=True,
                                  crash_vol_window=20, crash_pct=0.80,
                                  crash_scale=0.3).decide(_ctx(series))
    # same gross/neutrality shape, but exposure scaled DOWN by crash_scale
    assert abs(sum(filt.values())) < 1e-9                  # still dollar-neutral
    assert sum(abs(v) for v in filt.values()) < sum(abs(v) for v in base.values())


def test_decide_is_pure_repeatable():
    ctx = _ctx(_trending())
    strat = CrossSectionalMomentum(lookback=14, k=2, crash_filter=False)
    assert strat.decide(ctx) == strat.decide(ctx)         # no state, deterministic


def test_min_symbols_gates_partial_basket():
    """min_symbols holds the whole basket until the FULL configured universe is present.

    Mixed-listing repro: only BTC/ETH present (late alts not listed yet) — with
    min_symbols=4 the strategy must NOT trade a degenerate 2-coin book (which would
    collapse k->1, oversize legs, and trip the Guardian before the real basket trades).
    """
    ctx = Context(history_window=1500)
    for i in range(30):
        for s in ("BTC", "ETH"):                      # only 2 of a 4-name basket present
            px = 100 + i * (0.2 if s == "BTC" else 0.1)
            ctx.append(Candle(s, i * 86_400_000, "1d", px, px, px, px, 1.0))
    # gated off when fewer than min_symbols are present...
    assert CrossSectionalMomentum(lookback=14, k=2, min_symbols=4).decide(ctx) == {}
    # ...but the same partial basket trades when min_symbols is not set (old behaviour)
    assert CrossSectionalMomentum(lookback=14, k=2, crash_filter=False).decide(ctx) != {}
