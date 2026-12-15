"""HL info-POST retry/backoff (2026-07-04 HL-502 crash-loop).

A transient HL API blip (``502 Bad Gateway`` / read-timeout) during startup warmup
fetch raised straight out of ``_http_post`` -> propagated to cli.py -> the paper run
exited(1) -> systemd restarted -> hit the same 502 -> **crash-loop** (10x on 2026-07-04,
NRestarts=10 until HL recovered). ``retrying_post`` rides out transient 5xx/transport
errors with capped exponential backoff so a blip no longer crashes the run; genuine
client errors (4xx) still fail fast (no point retrying a bad request).
"""
from __future__ import annotations

import httpx
import pytest

from hlbot.data.hl_collector import retrying_post


def _http_error(status: int) -> httpx.HTTPStatusError:
    req = httpx.Request("POST", "https://api.hyperliquid.xyz/info")
    resp = httpx.Response(status, request=req)
    return httpx.HTTPStatusError(f"{status}", request=req, response=resp)


def test_retries_transient_5xx_then_succeeds():
    calls = {"n": 0}
    sleeps: list[float] = []

    def post(body):
        calls["n"] += 1
        if calls["n"] <= 2:          # 502 twice, then ok
            raise _http_error(502)
        return [{"t": 1}]

    wrapped = retrying_post(post, attempts=5, sleep=sleeps.append)
    assert wrapped({"type": "candleSnapshot"}) == [{"t": 1}]
    assert calls["n"] == 3           # 2 failed + 1 success
    assert sleeps == [1.0, 2.0]      # capped exponential backoff between retries


def test_no_retry_on_4xx_client_error():
    calls = {"n": 0}
    sleeps: list[float] = []

    def post(body):
        calls["n"] += 1
        raise _http_error(400)

    wrapped = retrying_post(post, attempts=5, sleep=sleeps.append)
    with pytest.raises(httpx.HTTPStatusError):
        wrapped({})
    assert calls["n"] == 1            # failed fast, no retry
    assert sleeps == []


def test_retries_rate_limit_then_succeeds():
    calls = {"n": 0}
    sleeps: list[float] = []

    def post(body):
        calls["n"] += 1
        if calls["n"] == 1:
            raise _http_error(429)
        return []

    wrapped = retrying_post(post, attempts=3, sleep=sleeps.append)
    assert wrapped({}) == []
    assert calls["n"] == 2
    assert sleeps == [1.0]


def test_retries_transport_error_then_succeeds():
    calls = {"n": 0}

    def post(body):
        calls["n"] += 1
        if calls["n"] == 1:
            raise httpx.ConnectError("conn refused")
        return []

    wrapped = retrying_post(post, attempts=5, sleep=lambda _s: None)
    assert wrapped({}) == []
    assert calls["n"] == 2


def test_gives_up_after_max_attempts_reraising_last():
    calls = {"n": 0}
    sleeps: list[float] = []

    def post(body):
        calls["n"] += 1
        raise _http_error(503)

    wrapped = retrying_post(post, attempts=3, sleep=sleeps.append)
    with pytest.raises(httpx.HTTPStatusError):
        wrapped({})
    assert calls["n"] == 3            # attempts total
    assert len(sleeps) == 2          # slept between each retry, not after the last
