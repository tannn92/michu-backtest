"""HL trades collector — WS ``trades`` channel → per-coin daily parquet.

Fields stored verbatim from WsTrade: tid, ts (time), coin, side (B=buy A=sell as
served), px, sz, hash, user_buyer, user_seller.

LIQUIDATIONS (investigated honestly, 2026-08-26): the HL docs and the live WsTrade
schema have NO liquidation flag, and there is NO public liquidation subscription —
liquidation events exist only in the per-user ``userEvents`` stream. The community
heuristic is that forced/backstop-liquidation prints carry the zero hash
(0x0000…0); we store ``hash`` and both ``users`` addresses verbatim so that this
(or a better) classification can be applied later, but this collector makes no
liquidation claim itself.

Reconnect: exponential backoff + jitter, resubscribe on connect, HL server pings
are answered by the websockets lib automatically; we also send the app-level
{"method":"ping"} every 45s as the docs advise.

Run:  python hl_trades_ws.py --seconds 45     # test mode: collect, flush, exit
      python hl_trades_ws.py                  # daemon: flush every 60s
"""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import time
from pathlib import Path

import pandas as pd
import websockets

from hlfwd_common import WS_URL, append_day_parquet, setup_logging, top_liquidity_coins

log = setup_logging("hl_trades_ws")


class TradesCollector:
    def __init__(self, coins: list[str], root: Path, flush_s: float = 60.0) -> None:
        self.coins = coins
        self.root = root
        self.flush_s = flush_s
        self.buf: list[dict] = []
        self.n_total = 0

    def flush(self) -> None:
        if not self.buf:
            return
        df = pd.DataFrame(self.buf)
        self.buf = []
        for coin, grp in df.groupby("coin"):
            n = append_day_parquet(self.root, str(coin), grp, dedup_col="tid")
            log.info("flush %s: +%d (day file %d)", coin, len(grp), n)
        self.n_total += len(df)

    def on_trades(self, trades: list[dict]) -> None:
        for t in trades:
            users = t.get("users") or [None, None]
            self.buf.append({
                "tid": int(t["tid"]), "ts": int(t["time"]), "coin": t["coin"],
                "side": t["side"], "px": float(t["px"]), "sz": float(t["sz"]),
                "hash": t.get("hash"),
                "user_buyer": users[0], "user_seller": users[1] if len(users) > 1 else None,
            })

    async def run(self, *, seconds: float | None = None) -> None:
        deadline = time.time() + seconds if seconds else None
        delay = 1.0
        while True:
            try:
                async with websockets.connect(WS_URL, max_queue=4096) as ws:
                    for c in self.coins:
                        await ws.send(json.dumps({
                            "method": "subscribe",
                            "subscription": {"type": "trades", "coin": c}}))
                    log.info("subscribed trades: %s", self.coins)
                    delay = 1.0
                    last_flush = last_ping = time.time()
                    while True:
                        timeout = 5.0
                        try:
                            msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
                            if msg.get("channel") == "trades":
                                self.on_trades(msg.get("data") or [])
                        except asyncio.TimeoutError:
                            pass
                        now = time.time()
                        if now - last_ping > 45:
                            await ws.send(json.dumps({"method": "ping"}))
                            last_ping = now
                        if now - last_flush > self.flush_s:
                            self.flush()
                            last_flush = now
                        if deadline and now > deadline:
                            self.flush()
                            return
            except Exception as exc:
                if deadline and time.time() > deadline:
                    self.flush()
                    return
                log.warning("ws dropped (%s) — reconnect in %.1fs", exc, delay)
                await asyncio.sleep(delay + random.random())
                delay = min(delay * 2, 60.0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default="data_store/hl_forward/trades")
    ap.add_argument("--coins", default="", help="comma list; default BTC,ETH,SOL + top-10")
    ap.add_argument("--flush", type=float, default=60.0)
    ap.add_argument("--seconds", type=float, default=None, help="test mode: run N seconds then exit")
    args = ap.parse_args()
    coins = [c for c in args.coins.split(",") if c] or top_liquidity_coins(extra=10)
    col = TradesCollector(coins, Path(args.root), flush_s=args.flush)
    asyncio.run(col.run(seconds=args.seconds))
    log.info("done — %d trades total", col.n_total)


if __name__ == "__main__":
    main()
