"""DataFeed — uniform candle stream for the engine (SESSION-001 contract).

Backtest feed replays from the :class:`Store`:
- ``load_candles(symbol, tf, start, end) -> DataFrame`` (canonical schema).
- ``stream() -> Iterator[Candle]`` merged across symbols in global
  ``(ts, symbol)`` order (deterministic; symbol breaks ties alphabetically).

Gaps are **never fabricated** (decision: no synthetic gap-fill). Missing
candles are detected, logged, and exposed via ``gap_report()`` for the run
report; the engine decides how to handle a discontinuity.

Warm-up: with ``warmup_bars=N`` the stream begins ``N`` bars *before* ``start``
so Core's rolling Context (history_window=1500) is primed before the first
tradable bar.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from dataclasses import dataclass

import pandas as pd

from ._compat import OHLCV_COLUMNS, Candle
from .binance_effort import EffortStore, align_effort_to_grid
from .binance_loader import INTERVAL_MS
from .hl_collector import live_candles
from .store import Store

# Default canonical-symbol → effort-store key (effort is keyed by the Binance
# spot pair the CVD is built from; OHLCV may use the canonical ticker).
DEFAULT_EFFORT_SYMBOLS = {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}

log = logging.getLogger("hlbot.data.feed")


@dataclass(frozen=True)
class Gap:
    symbol: str
    prev_ts: int       # last present candle before the gap (open-time ms)
    next_ts: int       # first present candle after the gap
    missing: int       # number of absent candles


def detect_gaps(df: pd.DataFrame, symbol: str, interval_ms: int) -> list[Gap]:
    """Find missing candles in a single-symbol, ts-sorted frame."""
    if len(df) < 2:
        return []
    ts = df["ts"].to_numpy()
    gaps: list[Gap] = []
    for i in range(1, len(ts)):
        step = int(ts[i] - ts[i - 1])
        if step > interval_ms:
            missing = step // interval_ms - 1
            if missing > 0:
                gaps.append(Gap(symbol, int(ts[i - 1]), int(ts[i]), int(missing)))
    return gaps


class BacktestDataFeed:
    """Replays stored candles for the engine."""

    def __init__(
        self,
        store: Store,
        source: str,
        symbols: list[str],
        timeframe: str,
        start: int | None = None,
        end: int | None = None,
        warmup_bars: int = 0,
        effort_store: EffortStore | None = None,
        effort_source: str = "effort",
        effort_symbols: dict[str, str] | None = None,
    ):
        if timeframe not in INTERVAL_MS:
            raise ValueError(f"unsupported timeframe {timeframe!r}")
        self.store = store
        self.source = source
        self.symbols = sorted(symbols)  # deterministic tie-break
        self.timeframe = timeframe
        self.interval_ms = INTERVAL_MS[timeframe]
        self.start = start
        self.end = end
        self.warmup_bars = max(0, warmup_bars)
        self._gaps: list[Gap] = []
        # Modern-effort aux frame (CVD/OI/funding). Auto-wired from the OHLCV
        # store's root when possible; explicit store overrides.
        self._effort = effort_store
        self.effort_source = effort_source
        self.effort_symbols = (dict(effort_symbols) if effort_symbols is not None
                               else dict(DEFAULT_EFFORT_SYMBOLS))

    @property
    def effective_start(self) -> int | None:
        if self.start is None:
            return None
        return self.start - self.warmup_bars * self.interval_ms

    def load_candles(
        self,
        symbol: str,
        tf: str | None = None,
        start: int | None = None,
        end: int | None = None,
    ) -> pd.DataFrame:
        """Canonical OHLCV frame for one symbol from the store."""
        tf = tf or self.timeframe
        return self.store.read(self.source, symbol, tf,
                               start if start is not None else self.effective_start,
                               end if end is not None else self.end)

    def _effort_store(self) -> EffortStore | None:
        """The EffortStore to read from — explicit if given, else derived from the
        OHLCV store's ``root`` (effort lives at ``<root>/<effort_source>/...``).
        Returns None when no root is available (⇒ effort() yields None)."""
        if self._effort is not None:
            return self._effort
        root = getattr(self.store, "root", None)
        if root is None:
            return None
        self._effort = EffortStore(root, self.effort_source)
        return self._effort

    def effort(self, symbol: str) -> pd.DataFrame | None:
        """Modern-effort aux frame (CVD/OI/funding) aligned 1:1 to this symbol's
        OHLCV grid over the feed window (AUX-FRAME-CONTRACT §3/§4): one row per
        stored bar ts, NaN where a metric is absent — never zero, for the runner
        to seed ``ctx.append(effort=)`` in lockstep with candles.

        Returns None when no effort store is wireable or the symbol has no OHLCV
        grid (⇒ runner treats effort as neutral).
        """
        store = self._effort_store()
        if store is None:
            return None
        ohlcv = self.load_candles(symbol)
        if ohlcv.empty:
            return None
        esym = self.effort_symbols.get(symbol, symbol)
        eff = store.read(esym, self.timeframe, self.effective_start, self.end)
        return align_effort_to_grid(eff, ohlcv["ts"])

    def gap_report(self) -> list[Gap]:
        """Gaps found during the most recent ``stream()`` pass."""
        return list(self._gaps)

    def stream(self) -> Iterator[Candle]:
        """Yield candles merged across symbols in global (ts, symbol) order."""
        self._gaps = []
        merged: list[tuple[int, str, Candle]] = []
        for symbol in self.symbols:
            df = self.load_candles(symbol)
            if df.empty:
                log.warning("no candles for %s %s in [%s,%s]",
                            symbol, self.timeframe, self.effective_start, self.end)
                continue
            gaps = detect_gaps(df, symbol, self.interval_ms)
            if gaps:
                total = sum(g.missing for g in gaps)
                log.warning("%s: %d gap(s), %d missing candle(s) — NOT fabricated",
                            symbol, len(gaps), total)
                self._gaps.extend(gaps)
            for row in df.itertuples(index=False):
                rec = dict(zip(OHLCV_COLUMNS, row))
                candle = Candle(
                    symbol=symbol,
                    ts=int(rec["ts"]),
                    timeframe=self.timeframe,
                    open=float(rec["open"]),
                    high=float(rec["high"]),
                    low=float(rec["low"]),
                    close=float(rec["close"]),
                    volume=float(rec["volume"]),
                )
                merged.append((candle.ts, symbol, candle))
        merged.sort(key=lambda t: (t[0], t[1]))
        for _, _, candle in merged:
            yield candle


class LiveDataFeed:
    """Live feed for the paper/live runner: store warm-up, then Hyperliquid WS.

    Same surface as :class:`BacktestDataFeed` (``load_candles`` + ``stream``) so
    it drops into ``prep_data``'s slot in ``build_paper_runner`` with no other
    change. ``stream()`` first replays the last ``warmup_bars`` closed candles
    from the store (so the strategy's rolling Context is primed — strategy
    ``warmup`` can be ~900 bars), then yields real-time **closed** candles from
    the venue. READ-ONLY: never places orders.
    """

    def __init__(
        self,
        store: Store,
        source: str,
        symbols: list[str],
        timeframe: str,
        ws_url: str = "wss://api.hyperliquid.xyz/ws",
        warmup_bars: int = 0,
        now_ms: int | None = None,
        on_reconnect=None,
    ):
        if timeframe not in INTERVAL_MS:
            raise ValueError(f"unsupported timeframe {timeframe!r}")
        self.store = store
        self.source = source
        self.symbols = sorted(symbols)
        self.timeframe = timeframe
        self.interval_ms = INTERVAL_MS[timeframe]
        self.ws_url = ws_url
        self.warmup_bars = max(0, warmup_bars)
        self.now_ms = now_ms
        # Forwarded to the WS collector — live-runner re-sync (Guardian re-eval)
        # after a reconnect, before the next bar.
        self.on_reconnect = on_reconnect

    def load_candles(self, symbol: str, tf: str | None = None,
                     start: int | None = None, end: int | None = None) -> pd.DataFrame:
        """Canonical OHLCV frame for one symbol from the store (warm-up source)."""
        return self.store.read(self.source, symbol, tf or self.timeframe, start, end)

    def effort(self, symbol: str) -> pd.DataFrame | None:
        """Live effort is out of scope (AUX-FRAME-CONTRACT §6) — always None, so
        the runner treats effort as neutral in paper/live."""
        return None

    def warmup_candles(self) -> list[Candle]:
        """Last ``warmup_bars`` *closed* stored candles per symbol, merged (ts, symbol).

        Excludes an in-progress trailing bar — the going-forward collector persists the
        current period's partial bar (ts == this period's open), which must NOT be
        replayed as closed: it would (1) short the warm-up by one so an SMA(len)==warmup
        strategy stays NaN/flat, and (2) shadow the WS's later CLOSED bar for that ts via
        the stream overlap-guard. Dropping it yields ``warmup_bars`` closed bars and lets
        the WS supply the current bar closed (#014 overlay warm-up gate).
        """
        if self.warmup_bars <= 0:
            return []
        import time
        now_ms = self.now_ms if self.now_ms is not None else int(time.time() * 1000)
        cur_period = (now_ms // self.interval_ms) * self.interval_ms
        merged: list[tuple[int, str, Candle]] = []
        for symbol in self.symbols:
            df = self.store.read(self.source, symbol, self.timeframe)
            if df.empty:
                log.warning("live warm-up: no stored candles for %s %s",
                            symbol, self.timeframe)
                continue
            df = df[df["ts"] < cur_period]  # drop the in-progress (not-yet-closed) bar
            df = df.tail(self.warmup_bars)
            for row in df.itertuples(index=False):
                rec = dict(zip(OHLCV_COLUMNS, row))
                merged.append((int(rec["ts"]), symbol, Candle(
                    symbol=symbol, ts=int(rec["ts"]), timeframe=self.timeframe,
                    open=float(rec["open"]), high=float(rec["high"]),
                    low=float(rec["low"]), close=float(rec["close"]),
                    volume=float(rec["volume"]),
                )))
        merged.sort(key=lambda t: (t[0], t[1]))
        return [c for _, _, c in merged]

    def stream(self) -> Iterator[Candle]:
        """Warm-up from store, then real-time closed candles from Hyperliquid WS."""
        seen_max: dict[str, int] = {}
        for candle in self.warmup_candles():
            seen_max[candle.symbol] = candle.ts
            yield candle
        for candle in live_candles(self.symbols, self.timeframe, self.ws_url,
                                   on_reconnect=self.on_reconnect):
            # guard against a live bar that overlaps the warm-up tail
            if candle.ts <= seen_max.get(candle.symbol, -1):
                continue
            seen_max[candle.symbol] = candle.ts
            yield candle
