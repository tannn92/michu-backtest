"""Hyperliquid collector — true venue OHLCV (decision #004).

Two parts:
- ``fetch_candle_snapshot`` — historical/recent candles via the ``info`` POST
  endpoint (``candleSnapshot``). HL returns *named* fields per candle
  (``t,T,s,i,o,c,h,l,v,n``); we map by name (never by positional order — the
  raw object lists them o,c,h,l, NOT o,h,l,c).
- ``HLWebSocketCollector`` — live ``candle`` subscription stub (live feed is a
  later milestone; backtest bootstrap does not need it yet).

HL's ``candleSnapshot`` window is limited (old start-times return ``[]``), so
Binance remains the long-history source; HL fills the recent, true-venue tail.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

import pandas as pd

from ._compat import OHLCV_COLUMNS, Candle
from .binance_loader import INTERVAL_MS

log = logging.getLogger("hlbot.data.hl_collector")

_DEFAULT_INFO_URL = "https://api.hyperliquid.xyz/info"
_DEFAULT_WS_URL = "wss://api.hyperliquid.xyz/ws"
_HL_CANDLE_CAP = 5000  # HL candleSnapshot returns at most ~5000 candles/request


def candles_to_frame(raw: list[dict], *, drop_backfill: bool = True) -> pd.DataFrame:
    """Convert HL candle objects to the canonical OHLCV frame (mapped by name).

    HL serves **backfill** candles (index/markPx, ``n==0`` trades, ``v==0``) for
    dates before the coin actually traded on the venue (verified live: BTC 1d
    backfill 2022-02-10→2023-02-25, real trades from 2023-02-26). These are NOT
    real venue data and would distort a backtest, so by default rows with no
    trades (``n==0``) are dropped — the store holds only genuine traded candles.
    """
    if not raw:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    rows = [
        (int(c["t"]), float(c["o"]), float(c["h"]), float(c["l"]),
         float(c["c"]), float(c["v"]))
        for c in raw
        if not drop_backfill or int(c.get("n", 0) or 0) > 0
    ]
    if not rows:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    out = pd.DataFrame(rows, columns=OHLCV_COLUMNS)
    out = out.drop_duplicates(subset=["ts"], keep="last")
    return out.sort_values("ts", kind="mergesort").reset_index(drop=True)


def fetch_candle_snapshot(
    coin: str,
    interval: str,
    start_ms: int,
    end_ms: int,
    *,
    info_url: str = _DEFAULT_INFO_URL,
    post: Callable[[dict], list[dict]] | None = None,
) -> pd.DataFrame:
    """Fetch HL candles for ``[start_ms, end_ms]`` -> canonical OHLCV frame.

    ``coin`` is the HL symbol (e.g. ``BTC``). ``post`` overrides the HTTP POST
    (given the request body) for testing.
    """
    body = {
        "type": "candleSnapshot",
        "req": {"coin": coin, "interval": interval,
                "startTime": start_ms, "endTime": end_ms},
    }
    _post = post or _http_post(info_url)
    raw = _post(body)
    return candles_to_frame(raw or [])


def fetch_candle_snapshot_paged(
    coin: str,
    interval: str,
    start_ms: int,
    end_ms: int,
    *,
    info_url: str = _DEFAULT_INFO_URL,
    post: Callable[[dict], list[dict]] | None = None,
    cap: int = _HL_CANDLE_CAP,
) -> pd.DataFrame:
    """Page ``candleSnapshot`` over the full ``[start_ms, end_ms]`` window.

    HL caps a single ``candleSnapshot`` at ~5000 candles and returns the **most
    recent** ≤5000 within the requested window (anchored to ``endTime``, not
    ``startTime`` — verified live). So long ranges are paged **backward**: fetch
    ``[start, cursor_end]`` (gets the newest ≤5000 there), then move
    ``cursor_end`` to just before the earliest candle returned, repeat until the
    start is reached or a short page. Returns the canonical OHLCV frame (deduped,
    sorted, clipped to ``[start_ms, end_ms]``). 12mo of 15m ≈ 35k candles → ~7 pages.
    """
    if interval not in INTERVAL_MS:
        raise ValueError(f"unsupported interval {interval!r}")
    step = INTERVAL_MS[interval]
    frames: list[pd.DataFrame] = []
    cursor_end = end_ms
    while cursor_end >= start_ms:
        df = fetch_candle_snapshot(coin, interval, start_ms, cursor_end,
                                   info_url=info_url, post=post)
        if df.empty:
            break
        frames.append(df)
        first = int(df["ts"].iloc[0])
        if first <= start_ms or len(df) < cap:
            break  # reached the window start (or a partial page = nothing older)
        prev_end = first - step
        if prev_end >= cursor_end:
            break  # no backward progress — guard against a stuck cursor
        cursor_end = prev_end
    if not frames:
        return pd.DataFrame(columns=OHLCV_COLUMNS)
    out = pd.concat(frames, ignore_index=True)
    out = out.drop_duplicates("ts", keep="last").sort_values("ts")
    return out[(out["ts"] >= start_ms) & (out["ts"] <= end_ms)].reset_index(drop=True)


def _is_transient(exc: Exception) -> bool:
    """A retryable HL info-POST failure: rate-limit, server-side 5xx, or a
    transport error (connect/read/timeout). Other 4xx responses fail fast: retrying
    a malformed or unauthorised request would only create more traffic."""
    import httpx

    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code == 429 or exc.response.status_code >= 500
    return isinstance(exc, httpx.TransportError)


def retrying_post(
    post: Callable[[dict], list[dict]],
    *,
    attempts: int = 5,
    base: float = 1.0,
    cap: float = 30.0,
    sleep: Callable[[float], None] | None = None,
) -> Callable[[dict], list[dict]]:
    """Wrap an info-POST callable with retry-on-transient + capped exponential backoff.

    Rides out a transient HL API blip (``429``/``502``/timeout) so a startup warmup fetch no
    longer crashes the paper run into a systemd restart-loop (2026-07-04 HL-502 x10).
    Non-transient errors (4xx, JSON decode, …) raise immediately. The last attempt's
    exception re-raises unchanged after ``attempts`` tries. ``sleep`` is injectable for
    tests (defaults to ``time.sleep``)."""
    if sleep is None:
        import time
        sleep = time.sleep

    def _do(body: dict) -> list[dict]:
        for attempt in range(1, attempts + 1):
            try:
                return post(body)
            except Exception as exc:  # noqa: BLE001 - re-raised below when not transient/exhausted
                if attempt >= attempts or not _is_transient(exc):
                    raise
                delay = reconnect_delay(attempt, base=base, cap=cap)
                log.warning("HL info-POST transient failure (attempt %d/%d: %s); retrying in %.1fs",
                            attempt, attempts, type(exc).__name__, delay)
                sleep(delay)
        raise AssertionError("unreachable")  # pragma: no cover

    return _do


def _http_post(info_url: str) -> Callable[[dict], list[dict]]:
    import httpx

    def _raw(body: dict) -> list[dict]:
        r = httpx.post(info_url, json=body, timeout=30.0)
        r.raise_for_status()
        return r.json()

    return retrying_post(_raw)


class CandleAssembler:
    """Turns a stream of HL ``candle`` messages into CLOSED ``Candle`` events.

    HL pushes many in-progress updates per bar (same open-time ``t``), then the
    next bar arrives with a larger ``t``. A bar is only **closed** once a strictly
    newer open-time is seen, so we cache the latest message per coin and emit the
    cached bar when its successor begins — no look-ahead, mirrors the backtest
    contract (act on a bar only after it has closed). Fields are mapped BY NAME
    (``o,h,l,c`` — never positional).

    Pure and deterministic: ``push(msg)`` returns a closed ``Candle`` or ``None``.
    """

    def __init__(self, interval: str):
        self.interval = interval
        self._last: dict[str, tuple[int, dict]] = {}  # coin -> (open_ts, raw)

    @staticmethod
    def _candle(coin: str, interval: str, raw: dict) -> Candle:
        return Candle(
            symbol=coin,
            ts=int(raw["t"]),
            timeframe=interval,
            open=float(raw["o"]),
            high=float(raw["h"]),
            low=float(raw["l"]),
            close=float(raw["c"]),
            volume=float(raw["v"]),
        )

    def push(self, raw: dict) -> Candle | None:
        coin = raw["s"]
        t = int(raw["t"])
        prev = self._last.get(coin)
        if prev is None or t == prev[0]:
            self._last[coin] = (t, raw)           # first sight / in-progress update
            return None
        if t < prev[0]:
            return None                            # stale/out-of-order — ignore
        closed = self._candle(coin, self.interval, prev[1])  # successor began -> prev closed
        self._last[coin] = (t, raw)
        return closed


def reconnect_delay(attempt: int, base: float = 1.0, cap: float = 30.0) -> float:
    """Exponential backoff (capped) for reconnect ``attempt`` (1-based)."""
    return min(cap, base * 2 ** max(0, attempt - 1))


def _reconnect_errors() -> tuple:
    try:
        from websockets.exceptions import ConnectionClosed
    except Exception:  # pragma: no cover - websockets always present in deps
        ConnectionClosed = None
    return tuple(e for e in (OSError, ConnectionError, ConnectionClosed) if e)


class HLWebSocketCollector:
    """Live Hyperliquid ``candle`` WS subscription → closed ``Candle`` events.

    READ-ONLY: subscribes to the public candle channel and yields closed bars;
    it never sends orders. **Self-healing**: on a dropped connection it
    reconnects with exponential backoff and re-subscribes; the
    :class:`CandleAssembler` keeps its state across reconnects (HL resends a
    snapshot on subscribe, so an in-progress bar still closes correctly). A
    *clean* server close ends the stream. ``connect``/``sleep`` are injectable
    for offline tests.
    """

    def __init__(self, coins: list[str], interval: str = "15m",
                 ws_url: str = _DEFAULT_WS_URL, *,
                 backoff_base: float = 1.0, backoff_max: float = 30.0,
                 max_reconnects: int | None = None,
                 on_reconnect=None, connect=None, sleep=None):
        self.coins = coins
        self.interval = interval
        self.ws_url = ws_url
        self.backoff_base = backoff_base
        self.backoff_max = backoff_max
        self.max_reconnects = max_reconnects
        # Called after a *reconnect* + re-subscribe, BEFORE the next bar is
        # yielded — so the live-runner can re-fetch account state + re-evaluate
        # the Guardian (close-if-breached) before acting on new bars. Sync or
        # async; not called on the initial connect.
        self.on_reconnect = on_reconnect
        self._connect = connect  # () -> async context manager yielding raw-str iterable
        self._sleep = sleep      # async (seconds) -> None

    def _default_connect(self):
        import websockets
        return websockets.connect(self.ws_url)

    async def _subscribe(self, ws) -> None:
        import json
        for coin in self.coins:
            await ws.send(json.dumps({
                "method": "subscribe",
                "subscription": {"type": "candle", "coin": coin,
                                 "interval": self.interval},
            }))

    async def stream(self):
        """Async-yield closed ``Candle`` objects, reconnecting on drop."""
        import asyncio
        import json

        connect = self._connect or self._default_connect
        sleep = self._sleep or asyncio.sleep
        retryable = _reconnect_errors()
        asm = CandleAssembler(self.interval)  # persists across reconnects
        attempt = 0
        while True:
            try:
                async with connect() as ws:
                    reconnected = attempt > 0
                    attempt = 0  # connected — reset backoff
                    await self._subscribe(ws)
                    if reconnected and self.on_reconnect is not None:
                        res = self.on_reconnect()  # re-sync hook (Guardian re-eval)
                        if hasattr(res, "__await__"):
                            await res
                    async for raw in ws:
                        msg = json.loads(raw)
                        if msg.get("channel") != "candle":
                            continue  # skip subscriptionResponse / pong / etc.
                        closed = asm.push(msg["data"])
                        if closed is not None:
                            yield closed
                # Server closed the connection (HL periodically closes long-lived
                # WS sessions). For a live feed this is NOT a stop — reconnect and
                # resume exactly like a dropped connection, so the stream never
                # self-terminates (else the paper runner would need an external
                # auto-restart every few hours). Bounded by ``max_reconnects``.
                attempt += 1
                if self.max_reconnects is not None and attempt > self.max_reconnects:
                    return
                delay = reconnect_delay(attempt, self.backoff_base, self.backoff_max)
                log.warning("HL WS closed by server; reconnecting in %.1fs (attempt %d)",
                            delay, attempt)
                await sleep(delay)
            except retryable as exc:
                attempt += 1
                if self.max_reconnects is not None and attempt > self.max_reconnects:
                    raise
                delay = reconnect_delay(attempt, self.backoff_base, self.backoff_max)
                log.warning("HL WS dropped (%r); reconnecting in %.1fs (attempt %d)",
                            exc, delay, attempt)
                await sleep(delay)


def live_candles(coins: list[str], interval: str = "15m",
                 ws_url: str = _DEFAULT_WS_URL, *, on_reconnect=None):
    """Sync generator bridging the async WS collector → ``Iterator[Candle]``.

    Lets the (sync) paper runner consume live closed candles exactly like
    ``BacktestDataFeed.stream()``. Blocks waiting for each next closed bar.
    ``on_reconnect`` is forwarded to the collector (re-sync hook on WS reconnect).
    """
    import asyncio

    agen = HLWebSocketCollector(coins, interval, ws_url,
                                on_reconnect=on_reconnect).stream()
    loop = asyncio.new_event_loop()
    try:
        while True:
            try:
                yield loop.run_until_complete(agen.__anext__())
            except StopAsyncIteration:
                return
    finally:
        loop.run_until_complete(agen.aclose())
        loop.close()
