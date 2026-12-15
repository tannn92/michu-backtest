"""Signal models — thin wrappers over the repo's strategies, each tagged with its LAB STATUS.

Honesty by construction: the lab found NO validated short-horizon price-action alpha on crypto
(``research/alpha-lab/registry/GRAVEYARD.md``). The only validated thing is the daily SMA200
regime (drawdown reduction). So every model here carries the exact status tag the lab gave it,
and the entry models are gated WITH-TREND by the 1d regime (the only scope the lab allowed for
PA; mean-reversion is the noted exception but is still gated here — conservative).

SL/TP come from STRUCTURE (``levels.py``): SL just beyond the nearest support/resistance zone
(for mean-reversion models the extreme that defines the setup), TP1/TP2 at the next zones;
ATR(14) is only the buffer / distance yardstick and the explicit fallback (``--levels atr`` =
the old ``entry ∓ 1.5×ATR``, 1R/2R baseline kept for A/B). Setups whose structure gives
R:R < ``min_rr``, a stop tighter than 0.5 ATR or farther than 4 ATR, or no target within
6 ATR are REJECTED (counted in the ledger, logged at DEBUG). Entry = signal-bar close as a
LIMIT (maker) — the fill is NOT guaranteed; the ledger states that assumption.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import logging
import math
from dataclasses import asdict, dataclass, field

import pandas as pd

from hlbot.core.types import Candle, Side
from hlbot.strategies.candlestick_reversal import CandlestickReversalStrategy
from hlbot.strategies.indicators import atr, rsi
from hlbot.strategies.liquidity_sweep import LiquiditySweepChochStrategy

from .levels import (
    LONG,
    SHORT,
    Level,
    LevelConfig,
    Rejected,
    atr_levels,
    choose_levels,
    setup_extreme,
)
from .levels import config_version as config_version_of

__all__ = ["LONG", "SHORT", "Signal", "Rejection", "SignalModel", "ModelRegistry", "TAGS",
           "atr_levels", "default_models", "regime_state", "regime_detail", "signal_id"]

log = logging.getLogger("hlbot.signals.models")

REGIME_UP, REGIME_DOWN, REGIME_NA = "UP", "DOWN", "NA"
REGIME_INTERVAL = "1d"
REGIME_SMA = 200

TAGS = {
    "trend_regime": "lab: validated as DD-reduction only",
    "rsi2_meanrev": "lab: SHELVED — edge was maker-fill artifact",
    "candlestick_reversal": "lab: PARKED — tiny, maker-dependent",
    "liquidity_sweep": "lab: KILLED on BTC15m — zero-info gross",
    "funding_extreme": "lab: funding-level KILLED",
}


@dataclass
class Signal:
    id: str
    model: str
    model_status_tag: str
    symbol: str
    interval: str
    side: str                 # LONG | SHORT
    entry: float              # limit price (signal-bar close)
    stop: float
    tp1: float
    tp2: float
    r_price: float            # |entry - stop|
    r_pct: float              # r_price / entry * 100
    atr: float
    regime: str               # 1d SMA200 state at signal time
    reason: str
    bar_ts: int               # open time of the signal bar (ms UTC)
    timestamp: str            # ISO-8601 UTC when the signal was produced
    stop_pct: float = 0.0     # signed % from entry to stop (negative for LONG)
    sl_origin: str = ""       # which structure the stop sits beyond (Vietnamese label)
    tp1_origin: str = ""
    tp2_origin: str = ""
    rr1: float = 0.0          # (tp1 − entry) / R at entry
    rr2: float = 0.0
    level_mode: str = ""      # structure | structure+atr_fallback | atr
    params: dict = field(default_factory=dict)   # active parameter set (LevelConfig + ...)
    config_version: str = ""  # scorer groups by this — never mixes parameter regimes
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> Signal:
        known = {k: d[k] for k in cls.__dataclass_fields__ if k in d}
        return cls(**known)


@dataclass
class Rejection:
    """A setup the structure filters refused (see ``levels.REJECT_REASONS``)."""

    model: str
    symbol: str
    interval: str
    side: str
    reason: str
    detail: str
    bar_ts: int
    config_version: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------------------- helpers

def regime_state(frame_1d: pd.DataFrame | None, sma_len: int = REGIME_SMA) -> str:
    """UP if the last CLOSED 1d close > SMA(sma_len) (inclusive of the bar), DOWN if below,
    NA if fewer than ``sma_len`` bars."""
    if frame_1d is None or len(frame_1d) < sma_len:
        return REGIME_NA
    close = frame_1d["close"]
    sma = float(close.tail(sma_len).mean())
    c = float(close.iloc[-1])
    return REGIME_UP if c > sma else REGIME_DOWN


def regime_detail(frame_1d: pd.DataFrame | None, sma_len: int = REGIME_SMA) -> dict:
    if frame_1d is None or len(frame_1d) < sma_len:
        return {"state": REGIME_NA, "close": None, "sma": None, "pct": None}
    close = frame_1d["close"]
    sma = float(close.tail(sma_len).mean())
    c = float(close.iloc[-1])
    return {"state": REGIME_UP if c > sma else REGIME_DOWN, "close": c, "sma": sma,
            "pct": (c / sma - 1.0) * 100.0}


def signal_id(model: str, symbol: str, interval: str, bar_ts: int) -> str:
    h = hashlib.sha1(f"{model}|{symbol}|{interval}|{bar_ts}".encode()).hexdigest()[:8]
    return f"{symbol[:3].lower()}-{interval}-{h}"


def _iso(ms: int) -> str:
    return _dt.datetime.fromtimestamp(ms / 1000, tz=_dt.timezone.utc).isoformat(timespec="seconds")


class _Ctx:
    """Minimal ``Context`` stand-in so repo strategies run on a plain frame (always flat)."""

    def __init__(self, df: pd.DataFrame) -> None:
        self._df = df

    def history(self, symbol: str) -> pd.DataFrame:
        return self._df

    def position(self, symbol: str):
        return None


def _candle(symbol: str, interval: str, df: pd.DataFrame) -> Candle:
    r = df.iloc[-1]
    return Candle(symbol=symbol, ts=int(r["ts"]), timeframe=interval, open=float(r["open"]),
                  high=float(r["high"]), low=float(r["low"]), close=float(r["close"]),
                  volume=float(r["volume"]))


# ---------------------------------------------------------------------------- models

class SignalModel:
    """Base: ``evaluate(symbol, interval, frames_by_interval) -> Signal | None`` on a CLOSED bar.

    Subclasses implement ``_raw(symbol, interval, df) -> (side, reason) | None``; the base
    applies the with-trend regime gate, the SL/TP choice (structure or ATR per ``cfg``) and
    the status tag. ``evaluate_ex`` also returns a ``Rejection`` when structure rules refuse
    the setup; ``evaluate`` maps that to ``None`` (and logs at DEBUG).

    ``setup_bars`` (mean-reversion models): the extreme of the last N bars defines the setup
    and is the SL anchor (``levels.setup_extreme``).
    """

    name = "base"
    intervals: tuple[str, ...] = ("15m", "1h")
    warmup = 50
    with_trend = True
    setup_bars: int | None = None

    def __init__(self, *, cfg: LevelConfig | None = None, sl_atr: float | None = None,
                 tp_r: tuple[float, float] | None = None, atr_len: int = 14,
                 intervals: tuple[str, ...] | None = None, params: dict | None = None,
                 config_version: str | None = None) -> None:
        cfg = cfg or LevelConfig()
        if sl_atr is not None or tp_r is not None:     # legacy kwargs → override cfg fields
            cfg = LevelConfig(**{**cfg.to_dict(), **({"sl_atr": sl_atr} if sl_atr is not None
                                                     else {}),
                                 **({"tp_r": tuple(tp_r)} if tp_r is not None else {})})
        self.cfg = cfg
        self.atr_len = atr_len
        if intervals is not None:
            self.intervals = tuple(intervals)
        self.params = dict(params) if params is not None else {**cfg.to_dict(),
                                                                "atr_len": atr_len}
        self.config_version = config_version or config_version_of(self.params)
        self.rejections: dict[str, int] = {}
        self.last_rejection: Rejection | None = None

    # legacy accessors (tests / callers used ``sl_atr`` / ``tp_r`` directly)
    @property
    def sl_atr(self) -> float:
        return self.cfg.sl_atr

    @property
    def tp_r(self) -> tuple[float, float]:
        return self.cfg.tp_r

    @property
    def status_tag(self) -> str:
        return TAGS[self.name]

    def _raw(self, symbol: str, interval: str, df: pd.DataFrame) -> tuple[str, str] | None:
        raise NotImplementedError

    def _setup(self, df: pd.DataFrame, side: str, interval: str) -> Level | None:
        if self.setup_bars is None or self.cfg.mode == "atr":
            return None
        return setup_extreme(df, self.setup_bars, side, interval)

    def _build(self, symbol: str, interval: str, frames: dict[str, pd.DataFrame], side: str,
               reason: str, regime: str, *, now_ms: int | None) -> Signal | Rejection:
        """Levels + Signal for an accepted raw setup. Raises ValueError on a bad ATR."""
        df = frames[interval]
        a = float(atr(df["high"], df["low"], df["close"], self.atr_len).iloc[-1])
        entry = float(df["close"].iloc[-1])
        if not (a > 0) or not math.isfinite(a):
            raise ValueError("ATR not positive")
        bar_ts = int(df["ts"].iloc[-1])
        setup = self._setup(df, side, interval)
        try:
            lv = choose_levels(entry, side, a, cfg=self.cfg, frames=frames, interval=interval,
                               setup=setup)
        except Rejected as rej:
            self.rejections[rej.reason] = self.rejections.get(rej.reason, 0) + 1
            log.debug("reject %s %s %s %s: %s", self.name, symbol, interval, side, rej)
            return Rejection(self.name, symbol, interval, side, rej.reason, rej.detail, bar_ts,
                             self.config_version)
        ts_ms = now_ms if now_ms is not None else int(pd.Timestamp.utcnow().timestamp() * 1000)
        return Signal(
            id=signal_id(self.name, symbol, interval, bar_ts), model=self.name,
            model_status_tag=self.status_tag, symbol=symbol, interval=interval, side=side,
            entry=entry, stop=lv["stop"], tp1=lv["tp1"], tp2=lv["tp2"], r_price=lv["r_price"],
            r_pct=lv["r_pct"], stop_pct=lv["stop_pct"], atr=a, regime=regime, reason=reason,
            bar_ts=bar_ts, timestamp=_iso(ts_ms), sl_origin=lv["sl_origin"],
            tp1_origin=lv["tp1_origin"], tp2_origin=lv["tp2_origin"], rr1=lv["rr1"],
            rr2=lv["rr2"], level_mode=lv["mode"], params=dict(self.params),
            config_version=self.config_version,
        )

    def evaluate_ex(self, symbol: str, interval: str, frames: dict[str, pd.DataFrame],
                    *, now_ms: int | None = None) -> Signal | Rejection | None:
        self.last_rejection = None
        if interval not in self.intervals:
            return None
        df = frames.get(interval)
        if df is None or len(df) < self.warmup:
            return None
        regime = regime_state(frames.get(REGIME_INTERVAL))
        raw = self._raw(symbol, interval, df)
        if raw is None:
            return None
        side, reason = raw
        if self.with_trend:
            if regime == REGIME_NA:
                return None
            if (side == LONG) != (regime == REGIME_UP):
                return None   # counter-trend → suppressed (lab: with-trend only)
        try:
            out = self._build(symbol, interval, frames, side, reason, regime, now_ms=now_ms)
        except ValueError:
            return None
        if isinstance(out, Rejection):
            self.last_rejection = out
        return out

    def evaluate(self, symbol: str, interval: str, frames: dict[str, pd.DataFrame],
                 *, now_ms: int | None = None) -> Signal | None:
        out = self.evaluate_ex(symbol, interval, frames, now_ms=now_ms)
        return out if isinstance(out, Signal) else None


class TrendRegimeModel(SignalModel):
    """Informational only — no entry signal by itself; exposes the 1d SMA200 state."""

    name = "trend_regime"
    intervals = (REGIME_INTERVAL,)

    def evaluate(self, symbol, interval, frames, *, now_ms=None) -> None:
        return None

    def state(self, frames: dict[str, pd.DataFrame]) -> dict:
        return regime_detail(frames.get(REGIME_INTERVAL))


class Rsi2MeanRevModel(SignalModel):
    """RSI(2) < 10 → LONG, > 90 → SHORT, only WITH the 1d regime. Default 1h."""

    name = "rsi2_meanrev"
    intervals = ("1h", "4h")
    warmup = 30
    setup_bars = 3            # the 3-bar drop/pop that pushed RSI(2) to the extreme

    def __init__(self, *, oversold: float = 10.0, **kw) -> None:
        super().__init__(**kw)
        self.oversold = oversold

    def _raw(self, symbol, interval, df):
        r = float(rsi(df["close"], 2).iloc[-1])
        if r != r:
            return None
        if r < self.oversold:
            return LONG, f"RSI(2)={r:.0f} < {self.oversold:.0f} (quá bán, thuận xu hướng 1d)"
        if r > 100.0 - self.oversold:
            return SHORT, f"RSI(2)={r:.0f} > {100 - self.oversold:.0f} (quá mua, thuận xu hướng 1d)"
        return None


class CandlestickReversalModel(SignalModel):
    """Repo ``CandlestickReversalStrategy`` (engulfing / pinbar / star at a swing level with
    volume + HTF EMA trend). Warm-up shortened to fit the 500-bar backfill."""

    name = "candlestick_reversal"
    intervals = ("15m", "1h", "4h")
    warmup = 300
    setup_bars = 2            # the reversal pattern (pinbar / engulfing pair / star)

    def __init__(self, **kw) -> None:
        super().__init__(**kw)
        self._strat = {
            "15m": CandlestickReversalStrategy(trend_tf_hours=1.0, trend_ema=50,
                                               warmup_bars=self.warmup),
            "1h": CandlestickReversalStrategy(trend_tf_hours=4.0, trend_ema=50,
                                              warmup_bars=self.warmup),
            "4h": CandlestickReversalStrategy(trend_tf_hours=24.0, trend_ema=50,
                                              warmup_bars=self.warmup),
        }

    def _raw(self, symbol, interval, df):
        strat = self._strat.get(interval)
        if strat is None:
            return None
        sig = strat.on_bar(_candle(symbol, interval, df), _Ctx(df))
        if sig.side is Side.LONG:
            return LONG, f"nến đảo chiều tăng tại hỗ trợ ({sig.reason})"
        if sig.side is Side.SHORT:
            return SHORT, f"nến đảo chiều giảm tại kháng cự ({sig.reason})"
        return None


class LiquiditySweepModel(SignalModel):
    """Repo ``LiquiditySweepChochStrategy``: swing liquidity swept, then CHoCH close."""

    name = "liquidity_sweep"
    intervals = ("15m", "1h", "4h")
    warmup = 80
    setup_bars = 8            # = the strategy's sweep_lookback: the sweep wick is the anchor

    def __init__(self, **kw) -> None:
        super().__init__(**kw)
        self._strat = LiquiditySweepChochStrategy(warmup_bars=60)

    def _raw(self, symbol, interval, df):
        sig = self._strat.on_bar(_candle(symbol, interval, df), _Ctx(df))
        if sig.side is Side.LONG:
            return LONG, f"quét thanh khoản đáy + CHoCH lên ({sig.reason})"
        if sig.side is Side.SHORT:
            return SHORT, f"quét thanh khoản đỉnh + CHoCH xuống ({sig.reason})"
        return None


class FundingExtremeModel(SignalModel):
    """Contrarian NOTE when |funding| is > ``z``σ from its rolling mean. Reads a ``funding``
    series the caller injects via ``frames['funding']`` (DataFrame ts/rate); no network here.
    Counter-trend by nature → ``with_trend=False`` and the message says it is a note."""

    name = "funding_extreme"
    intervals = ("1h",)
    warmup = 30
    with_trend = False

    def __init__(self, *, z: float = 3.0, lookback: int = 240, **kw) -> None:
        super().__init__(**kw)
        self.z = z
        self.lookback = lookback

    def _raw(self, symbol, interval, df):
        return None

    def evaluate_ex(self, symbol, interval, frames, *, now_ms=None):
        self.last_rejection = None
        fr = frames.get("funding")
        if interval not in self.intervals or fr is None or len(fr) < self.warmup:
            return None
        rates = fr["rate"].astype(float).tail(self.lookback)
        mu, sd = float(rates.mean()), float(rates.std())
        last = float(rates.iloc[-1])
        if not (sd > 0) or abs(last - mu) <= self.z * sd:
            return None
        side = SHORT if last > mu else LONG   # crowded longs pay → contrarian short, and vice versa
        df = frames.get(interval)
        if df is None or len(df) < self.atr_len + 1:
            return None
        reason = (f"funding {last * 100:+.4f}%/8h lệch {abs(last - mu) / sd:.1f}σ "
                  f"— GHI CHÚ ngược chiều, không phải setup")
        try:
            out = self._build(symbol, interval, frames, side, reason,
                              regime_state(frames.get(REGIME_INTERVAL)), now_ms=now_ms)
        except ValueError:
            return None
        if isinstance(out, Rejection):
            self.last_rejection = out
        return out


def default_models(*, cfg: LevelConfig | None = None, sl_atr: float | None = None,
                   tp_r: tuple[float, float] | None = None, funding: bool = False,
                   params: dict | None = None, config_version: str | None = None
                   ) -> list[SignalModel]:
    kw = {"cfg": cfg, "sl_atr": sl_atr, "tp_r": tp_r, "params": params,
          "config_version": config_version}
    out: list[SignalModel] = [Rsi2MeanRevModel(**kw), CandlestickReversalModel(**kw),
                              LiquiditySweepModel(**kw)]
    if funding:
        out.append(FundingExtremeModel(**kw))
    from .confluence import ConfluenceModel  # local imports: both modules import this one
    from .pnf import PnFModel
    from .rare_setups import S2Compression, S4WyckoffDaily  # the two PARKED rare setups only
    out.append(ConfluenceModel(**kw))
    out.append(PnFModel(**kw))
    from .prism import PrismModel  # PRISM book port (research/prism-2026-09): KILL 4h / n-blocked 1d
    out.append(S2Compression(**kw))
    out.append(S4WyckoffDaily(**kw))
    from .va_retest import VARetestModel  # author-style impulse→VA retest→POC (research/va-retest-2026-09): KILL 1
    from .prism_claims import StackedBalanceModel  # C1 "3 vùng chồng → fade về POC vùng trước": PARKED
    out.append(PrismModel(**kw))
    out.append(VARetestModel(**kw))
    out.append(StackedBalanceModel(**kw))
    return out


# ---------------------------------------------------------------------------- registry

class ModelRegistry:
    """Runs every model on a closed bar with dedupe + cooldown + open-in-ledger suppression.

    - at most one signal per (model, symbol, interval, bar_ts);
    - cooldown: after a signal, that (model, symbol, interval) is silent for ``cooldown_bars``;
    - ``is_open(model, symbol)`` (ledger hook) suppresses while the last signal is still open;
    - ``on_reject(rejection)`` (ledger hook) receives every structure-filter rejection.
    """

    def __init__(self, models: list[SignalModel], *, cooldown_bars: int = 4,
                 is_open=None, on_reject=None) -> None:
        self.models = list(models)
        self.regime = TrendRegimeModel()
        self.cooldown_bars = int(cooldown_bars)
        self._is_open = is_open or (lambda model, symbol: False)
        self._on_reject = on_reject          # Rejection -> None (ledger hook)
        self.rejections: list[Rejection] = []
        self._last_bar: dict[tuple[str, str, str], int] = {}
        self._bars_seen: dict[tuple[str, str], int] = {}   # (symbol, interval) -> bar counter
        self._last_ts: dict[tuple[str, str], int] = {}     # (symbol, interval) -> last bar_ts
        self._last_fired: dict[tuple[str, str, str], int] = {}  # -> bar counter at fire

    def on_bar(self, symbol: str, interval: str, frames: dict[str, pd.DataFrame],
               *, now_ms: int | None = None) -> list[Signal]:
        df = frames.get(interval)
        if df is None or df.empty:
            return []
        bar_ts = int(df["ts"].iloc[-1])
        n = self._bars_seen.get((symbol, interval), 0)
        if self._last_ts.get((symbol, interval)) != bar_ts:
            n += 1
            self._bars_seen[(symbol, interval)] = n
            self._last_ts[(symbol, interval)] = bar_ts
        out: list[Signal] = []
        for m in self.models:
            if interval not in m.intervals:
                continue
            key = (m.name, symbol, interval)
            if self._last_bar.get(key) == bar_ts:
                continue
            fired = self._last_fired.get(key)
            if fired is not None and n - fired <= self.cooldown_bars:
                continue
            if self._is_open(m.name, symbol):
                continue
            try:
                sig = m.evaluate_ex(symbol, interval, frames, now_ms=now_ms)
            except Exception as exc:  # noqa: BLE001 — one bad model must not kill the loop
                log.warning("model %s failed on %s %s: %s", m.name, symbol, interval, exc)
                continue
            if isinstance(sig, Rejection):
                self.rejections.append(sig)
                if self._on_reject is not None:
                    self._on_reject(sig)
                continue
            if sig is None:
                continue
            self._last_bar[key] = bar_ts
            self._last_fired[key] = n
            out.append(sig)
        return out
