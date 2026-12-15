"""Tests for ingestion helpers (offline — injected fetch/post)."""
from __future__ import annotations

from hlbot.data.ingest import ingest_binance, ingest_hyperliquid
from hlbot.data.store import ParquetStore

MIN = 60_000
T0 = 1_704_067_200_000


def _kline(open_ms: int, c: float) -> list:
    return [open_ms, "1", "2", "0", str(c), "10", open_ms + MIN - 1, "0", 0, "0", "0", "0"]


def _hl(t: int) -> dict:
    return {"t": t, "T": t + MIN, "s": "BTC", "i": "1m",
            "o": "1", "c": "1", "h": "1", "l": "1", "v": "1", "n": 1}


def test_ingest_binance_persists_per_symbol(tmp_path):
    store = ParquetStore(tmp_path)
    pages = {"BTCUSDT": [[_kline(T0 + i * MIN, i) for i in range(3)]],
             "ETHUSDT": [[_kline(T0 + i * MIN, i) for i in range(2)]]}
    calls = {"BTCUSDT": 0, "ETHUSDT": 0}

    def fake_fetch(params):
        sym = params["symbol"]
        i = calls[sym]
        calls[sym] += 1
        ps = pages[sym]
        return ps[i] if i < len(ps) else []

    counts = ingest_binance(store, {"BTC": "BTCUSDT", "ETH": "ETHUSDT"}, "1m", T0,
                            fetch=fake_fetch, now_ms=None)
    assert counts == {"BTC": 3, "ETH": 2}
    assert len(store.read("binance", "BTC", "1m")) == 3
    assert len(store.read("binance", "ETH", "1m")) == 2


def test_ingest_hyperliquid_uses_distinct_source(tmp_path):
    store = ParquetStore(tmp_path)
    counts = ingest_hyperliquid(store, ["BTC"], "1m", T0, T0 + 3 * MIN,
                                post=lambda body: [_hl(T0), _hl(T0 + MIN)])
    assert counts == {"BTC": 2}
    # distinct source dir — does not clash with binance/BTC
    assert len(store.read("hyperliquid", "BTC", "1m")) == 2
    assert store.read("binance", "BTC", "1m").empty
