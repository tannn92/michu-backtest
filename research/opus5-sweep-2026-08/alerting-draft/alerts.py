"""Telegram alerting for the live bot — operator push alerts (deploy README §alerting).

Two layers, deliberately separated:

- :class:`TelegramAlerter` — the dumb pipe. Sends one plain-text message to one chat
  via the Bot API. NEVER raises into the trading loop (log-and-drop), truncates to the
  API's 4096-char limit, and rate-limits itself (default 20 msg/min; excess messages
  are counted and surfaced as one "(+N suppressed)" prefix on the next send, so a
  crash-loop can't flood the chat — the deploy README explicitly warns against
  spamming transient errors).
- :class:`AlertPolicy` — decides WHAT is alert-worthy and owns per-event dedup
  windows (a reject repeating every bar alerts once an hour, not 24×; the Guardian
  halt alerts exactly once per process). Every method is a safe no-op when no
  alerter is configured, so call sites never need an `if`.

Plain text on purpose: MarkdownV2 requires escaping 18 metacharacters and a single
unescaped `.` in a symbol name silently kills the message. Alerts must be boring and
reliable, not pretty.

Env contract (both optional — the bot runs fine without alerting):
- ``TELEGRAM_BOT_TOKEN``  — from @BotFather.
- ``TELEGRAM_CHAT_ID``    — the operator chat (getUpdates after messaging the bot).
"""
from __future__ import annotations

import logging
import os
import threading
import time
from collections import deque
from typing import Callable

__all__ = ["TelegramAlerter", "AlertPolicy", "build_alerter_from_env"]

_log = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org"
MAX_LEN = 4096          # Bot API hard limit per message
DEFAULT_MAX_PER_MIN = 20


def _default_transport(url: str, payload: dict) -> bool:
    """POST to the Bot API; True iff Telegram acked ok. Raises on transport errors
    (the caller catches — keeping this raw makes it trivially fake-able in tests)."""
    import httpx

    r = httpx.post(url, json=payload, timeout=10.0)
    r.raise_for_status()
    return bool(r.json().get("ok"))


class TelegramAlerter:
    """One chat, plain text, never raises, self-rate-limited. Thread-safe: the live
    loop, the Monitor and the dashboard may all hold the same instance."""

    def __init__(
        self,
        bot_token: str,
        chat_id: str,
        *,
        transport: Callable[[str, dict], bool] | None = None,
        max_per_min: int = DEFAULT_MAX_PER_MIN,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._url = f"{TELEGRAM_API}/bot{bot_token}/sendMessage"
        self.chat_id = str(chat_id)
        self._post = transport or _default_transport
        self._max_per_min = int(max_per_min)
        self._clock = clock
        self._lock = threading.Lock()
        self._sent: deque[float] = deque()   # monotonic ts of sends in the last 60s
        self._suppressed = 0                 # dropped by the rate limit since last send

    def send(self, text: str) -> bool:
        """Send one message. Returns True on Telegram ack; False on drop/failure.
        NEVER raises — a dead Telegram must not take down a trading loop."""
        try:
            with self._lock:
                now = self._clock()
                while self._sent and now - self._sent[0] > 60.0:
                    self._sent.popleft()
                if len(self._sent) >= self._max_per_min:
                    self._suppressed += 1
                    _log.warning("alert rate-limited (%d suppressed): %.80s",
                                 self._suppressed, text)
                    return False
                if self._suppressed:
                    text = f"(+{self._suppressed} alerts suppressed in the last minute)\n{text}"
                    self._suppressed = 0
                self._sent.append(now)
            ok = self._post(self._url, {"chat_id": self.chat_id,
                                        "text": str(text)[:MAX_LEN]})
            if not ok:
                _log.warning("telegram send not-ok: %.120s", text)
            return bool(ok)
        except Exception as exc:  # noqa: BLE001 — by contract: log-and-drop
            _log.warning("telegram send failed (%s): %.120s", exc, text)
            return False


def build_alerter_from_env() -> TelegramAlerter | None:
    """Alerter from env, or None when unconfigured (alerting is optional)."""
    token = (os.environ.get("TELEGRAM_BOT_TOKEN") or "").strip()
    chat = (os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
    if not token or not chat:
        return None
    return TelegramAlerter(token, chat)


class AlertPolicy:
    """WHAT to alert, with per-event dedup so transient blips don't spam.

    Every method is a no-op returning False when ``alerter`` is None — call sites
    stay unconditional. Dedup windows (seconds) are per event-key; the Guardian halt
    is a per-process latch (a halt is a once-per-incident fact, not a heartbeat)."""

    DEDUP_S: dict[str, float] = {
        "order_rejected": 3600.0,   # same symbol+reason at most 1/hour
        "ws_reconnect": 600.0,      # reconnect storms → 1/10min
        "heartbeat": 23.5 * 3600,   # ~daily (slightly under 24h so a fixed-time
                                    # caller never skips a day to drift)
    }

    def __init__(self, alerter: TelegramAlerter | None, *,
                 session_id: str = "", clock: Callable[[], float] = time.monotonic,
                 dedup_s: dict[str, float] | None = None) -> None:
        self.alerter = alerter
        self.session_id = session_id
        self._clock = clock
        self._dedup = {**self.DEDUP_S, **(dedup_s or {})}
        self._last: dict[str, float] = {}    # dedup-key -> last sent (monotonic)
        self._halt_fired = False

    # -- plumbing ------------------------------------------------------------
    def _tag(self) -> str:
        return f" [{self.session_id}]" if self.session_id else ""

    def _emit(self, kind: str, key: str, text: str) -> bool:
        if self.alerter is None:
            return False
        window = self._dedup.get(kind, 0.0)
        now = self._clock()
        last = self._last.get(key)
        if window and last is not None and now - last < window:
            return False
        self._last[key] = now
        return self.alerter.send(text)

    # -- events --------------------------------------------------------------
    def fill(self, symbol: str, side: str, qty: float, px: float,
             fee: float = 0.0, reduce_only: bool = False) -> bool:
        act = "CLOSE" if reduce_only else side.upper()
        return self._emit("fill", f"fill:{symbol}:{px}:{qty}",
                          f"💰 FILL{self._tag()} {act} {qty:g} {symbol} @ ${px:,.2f}"
                          f" · fee ${fee:.4f}")

    def guardian_halt(self, net_loss: float) -> bool:
        if self._halt_fired:
            return False
        self._halt_fired = True
        return self._emit("guardian_halt", "guardian_halt",
                          f"🛑 GUARDIAN SAFE-HALT{self._tag()} — trading paused."
                          f" Net loss ${net_loss:,.2f}. Manual review required.")

    def order_rejected(self, symbol: str, reason: str) -> bool:
        return self._emit("order_rejected", f"reject:{symbol}:{reason}",
                          f"⚠️ ORDER REJECTED{self._tag()} {symbol}: {reason}")

    def ws_reconnect(self, outage_s: float | None = None) -> bool:
        dur = f" after ~{outage_s:.0f}s outage" if outage_s else ""
        return self._emit("ws_reconnect", "ws_reconnect",
                          f"📡 WS reconnected{self._tag()}{dur} — feed live again.")

    def heartbeat(self, equity: float, positions: int, upnl: float) -> bool:
        return self._emit("heartbeat", "heartbeat",
                          f"💓 Daily{self._tag()} equity ${equity:,.2f}"
                          f" · {positions} open · uPnL ${upnl:+,.2f}")

    def treasury_deposit(self, usdc: float, tx_hash: str = "") -> bool:
        tx = f" · tx {tx_hash[:12]}…" if tx_hash else ""
        return self._emit("treasury", f"dep:{tx_hash or usdc}",
                          f"📥 DEPOSIT bridged ${usdc:,.2f} USDC → Hyperliquid{tx}")

    def treasury_withdraw(self, usdc: float, destination: str = "") -> bool:
        dest = f" → {destination[:10]}…" if destination else ""
        return self._emit("treasury", f"wd:{usdc}:{destination}",
                          f"📤 WITHDRAW ${usdc:,.2f} USDC sent{dest}")

    def process_start(self, detail: str = "") -> bool:
        return self._emit("process", "start",
                          f"🟢 LIVE bot started{self._tag()}"
                          + (f" — {detail}" if detail else ""))

    def process_stop(self, reason: str = "") -> bool:
        return self._emit("process", f"stop:{reason}",
                          f"🔴 LIVE bot stopped{self._tag()}"
                          + (f" — {reason}" if reason else ""))
