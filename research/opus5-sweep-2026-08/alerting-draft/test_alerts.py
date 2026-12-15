"""Alerting draft — pipe (rate-limit/truncate/never-raise) + policy (dedup/latch)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))  # standalone: import the draft module

import pytest  # noqa: E402

from alerts import (  # noqa: E402
    MAX_LEN,
    AlertPolicy,
    TelegramAlerter,
    build_alerter_from_env,
)


class _FakeTransport:
    def __init__(self, ok=True, raise_exc=None):
        self.calls: list[tuple[str, dict]] = []
        self.ok = ok
        self.raise_exc = raise_exc

    def __call__(self, url, payload):
        if self.raise_exc:
            raise self.raise_exc
        self.calls.append((url, payload))
        return self.ok


class _Clock:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t


def _alerter(transport=None, clock=None, **kw):
    return TelegramAlerter("TOK", "42", transport=transport or _FakeTransport(),
                           clock=clock or _Clock(), **kw)


# -- TelegramAlerter (the pipe) ---------------------------------------------

def test_send_posts_to_bot_api_with_chat_id():
    tr = _FakeTransport()
    a = _alerter(tr)
    assert a.send("hello") is True
    url, payload = tr.calls[0]
    assert url == "https://api.telegram.org/botTOK/sendMessage"
    assert payload == {"chat_id": "42", "text": "hello"}


def test_send_truncates_to_api_limit():
    tr = _FakeTransport()
    _alerter(tr).send("x" * (MAX_LEN + 500))
    assert len(tr.calls[0][1]["text"]) == MAX_LEN


def test_send_never_raises_and_returns_false_on_transport_error():
    a = _alerter(_FakeTransport(raise_exc=RuntimeError("telegram down")))
    assert a.send("boom") is False  # contract: log-and-drop, no exception


def test_send_returns_false_on_not_ok_ack():
    assert _alerter(_FakeTransport(ok=False)).send("m") is False


def test_rate_limit_collapses_burst_into_suppressed_summary():
    tr, clk = _FakeTransport(), _Clock()
    a = _alerter(tr, clk, max_per_min=3)
    for i in range(5):
        a.send(f"msg{i}")
    assert len(tr.calls) == 3  # 2 dropped
    clk.t += 61  # window passes → next send carries the suppressed count
    a.send("after")
    assert tr.calls[-1][1]["text"] == "(+2 alerts suppressed in the last minute)\nafter"
    a.send("clean")  # counter reset after being surfaced once
    assert tr.calls[-1][1]["text"] == "clean"


def test_rate_limit_window_slides():
    tr, clk = _FakeTransport(), _Clock()
    a = _alerter(tr, clk, max_per_min=2)
    a.send("a"), a.send("b")
    assert a.send("c") is False
    clk.t += 61
    assert a.send("d") is True


def test_build_alerter_from_env_gates_on_both_vars(monkeypatch):
    for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"):
        monkeypatch.delenv(k, raising=False)
    assert build_alerter_from_env() is None
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    assert build_alerter_from_env() is None  # chat_id still missing
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "c")
    assert build_alerter_from_env() is not None


# -- AlertPolicy (what + dedup) ----------------------------------------------

def _policy(clock=None, **kw):
    tr = _FakeTransport()
    a = TelegramAlerter("TOK", "42", transport=tr, clock=clock or _Clock())
    return AlertPolicy(a, session_id="live-overlay-eth",
                       clock=clock or _Clock(), **kw), tr


def test_policy_is_total_noop_without_alerter():
    p = AlertPolicy(None)
    assert p.fill("ETH", "long", 0.01, 2464.0) is False
    assert p.guardian_halt(12.0) is False
    assert p.heartbeat(100, 1, 0.5) is False  # and nothing raises


def test_fill_message_contents():
    p, tr = _policy()
    p.fill("ETH", "long", 0.0082, 2464.0, fee=0.009092)
    txt = tr.calls[0][1]["text"]
    assert "💰" in txt and "LONG 0.0082 ETH" in txt
    assert "$2,464.00" in txt and "[live-overlay-eth]" in txt
    p.fill("ETH", "short", 0.0082, 2500.0, reduce_only=True)
    assert "CLOSE" in tr.calls[1][1]["text"]


def test_guardian_halt_latches_once_per_process():
    p, tr = _policy()
    assert p.guardian_halt(25.0) is True
    assert p.guardian_halt(30.0) is False  # latched — a halt is one incident
    assert len(tr.calls) == 1 and "🛑" in tr.calls[0][1]["text"]


def test_order_rejected_dedups_per_symbol_reason_window():
    clk = _Clock()
    p, tr = _policy(clock=clk)
    assert p.order_rejected("ETH", "minTradeNtl") is True
    assert p.order_rejected("ETH", "minTradeNtl") is False   # same key, in window
    assert p.order_rejected("BTC", "minTradeNtl") is True    # other key passes
    clk.t += 3601
    assert p.order_rejected("ETH", "minTradeNtl") is True    # window elapsed


def test_ws_reconnect_dedup_and_heartbeat_daily():
    clk = _Clock()
    p, tr = _policy(clock=clk)
    assert p.ws_reconnect(12.0) is True
    assert p.ws_reconnect(3.0) is False       # storm collapsed (10-min window)
    clk.t += 601
    assert p.ws_reconnect() is True
    assert p.heartbeat(99.63, 1, -0.06) is True
    clk.t += 3600
    assert p.heartbeat(99.63, 1, -0.06) is False  # ~daily
    clk.t += 23.5 * 3600
    assert p.heartbeat(99.63, 1, -0.06) is True


def test_treasury_and_process_events():
    p, tr = _policy()
    p.treasury_deposit(89.83, "0x8598d52b3a02")
    p.treasury_withdraw(10.0, "0xA61CD27283")
    p.process_start("ETH tf=1d")
    p.process_stop("operator interrupt")
    texts = [c[1]["text"] for c in tr.calls]
    assert any("📥" in t and "$89.83" in t for t in texts)
    assert any("📤" in t and "$10.00" in t for t in texts)
    assert any("🟢" in t for t in texts) and any("🔴" in t for t in texts)


def test_policy_dedup_override():
    clk = _Clock()
    p, tr = _policy(clock=clk, dedup_s={"order_rejected": 5.0})
    p.order_rejected("ETH", "x")
    clk.t += 6
    assert p.order_rejected("ETH", "x") is True


def test_policy_survives_transport_failure():
    clk = _Clock()
    a = TelegramAlerter("TOK", "42",
                        transport=_FakeTransport(raise_exc=OSError("net")), clock=clk)
    p = AlertPolicy(a, clock=clk)
    assert p.fill("ETH", "long", 1, 2000.0) is False  # no exception escapes


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-q"]))
