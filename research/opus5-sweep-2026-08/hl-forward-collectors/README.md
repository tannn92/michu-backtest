# HL forward-collectors — PIT data infrastructure (built 2026-08-26)

Standalone collectors for the Hyperliquid data that no one serves historically.
Motivation: the h21-UTC quoting-skew lane needs live L2; the liquidity-heatmap idea
needs PIT depth snapshots; HL-native funding/microstructure studies need history that
only forward collection can accumulate. hlbot/ is NOT modified (funding backfill
imports hlbot's FundingStore read-only to match the existing store layout).

## Components

| script | what | cadence | storage |
|---|---|---|---|
| `hl_l2_snap.py` | top-20 L2 levels/side (px,sz,n), 13 coins (BTC,ETH,SOL + top-10 by volume, auto) | 45s poll, 5-min flush | `data_store/hl_forward/l2/<COIN>/YYYYMMDD.parquet` (~1,920 rows × 122 cols/coin/day ≈ 1-2 MB/coin/day ≈ **15-25 MB/day total**) |
| `hl_trades_ws.py` | WS trades verbatim: tid, ts, side, px, sz, hash, buyer, seller | stream, 60s flush | `data_store/hl_forward/trades/<COIN>/YYYYMMDD.parquet` (measured 432 trades/45s for 3 majors ⇒ ~0.8M trades/day for 13 coins ≈ **40-80 MB/day**) |
| `hl_ctx_poll.py` | funding/OI/premium/mark/mid/impactPxs/dayNtlVlm, FULL universe (176 live coins) | 5 min, 1 request | `data_store/hl_forward/ctx/all/YYYYMMDD.parquet` (~50k rows/day ≈ **2-3 MB/day**) |
| `hl_funding_backfill.py` | historical fundingHistory, all perps, as far back as served (BTC: 2023-05) | one-shot, resumable | extends `data_store/funding/hyperliquid/<COIN>/YYYYMM.parquet` (hlbot FundingStore layout — readers pick it up with zero glue) |

Total forward volume ≈ **60-110 MB/day** (parquet). Trim the trades coin list if the box
disk matters; L2+ctx alone ≈ 20-30 MB/day.

## Verified working (2026-08-26 local runs)

- l2 `--once`: 13 coins × 1 snapshot flushed; row = ts + 120 level fields.
- ctx `--once`: 176 live coins/poll (isDelisted filtered), one info request.
- trades `--seconds 45`: 432 trades (BTC 178 / ETH 145 / SOL 109), tid-deduped.
- funding backfill: full-universe run in progress at ~4 req/s (resumable; BTC series
  verified continuous with the pre-existing store months).

## The liquidations question (investigated honestly)

- HL WsTrade has **NO liquidation flag** and there is **NO public liquidation
  subscription**; liquidation events exist only in per-user `userEvents`.
- The community "zero-hash trade = liquidation" heuristic is **NOT usable**: measured
  ~20% of ALL prints (85/432 in 45s of majors) carry the zero hash — far too many to be
  liquidations. Zero hash appears to mark fills not attributed to an L1 block tx
  (TWAP/scheduled matches etc.), not forced closes.
- What we CAN do later: store hash + both user addresses verbatim (done), and if a
  liquidation classification is ever needed, cross-reference candidate addresses'
  public userFills (liquidated accounts are identifiable retroactively). Documented as
  a limitation, not promised.

## Idempotency / crash-safety

Atomic writes (tmp + `os.replace`); appends dedup on tid (trades), ts (l2), ts:coin
(ctx); restarts resume cleanly; WS reconnects with backoff+jitter and app-level pings.

## Deploy (PM does this — collectors are read-only public data, no keys, no signing)

1. rsync the repo delta to the box (this dir rides along; `data_store/` is NOT synced).
2. `sudo cp deploy-drafts/michu-hlfwd-{l2,trades,ctx}.service /etc/systemd/system/`
3. `sudo systemctl daemon-reload && sudo systemctl enable --now michu-hlfwd-l2 michu-hlfwd-trades michu-hlfwd-ctx`
4. One-shot on the box (or rely on local copy): `PYTHONPATH=/home/ec2-user/michu:.../hl-forward-collectors .venv/bin/python .../hl_funding_backfill.py`
5. Disk watch: ~60-110 MB/day on the 20 GB volume ⇒ revisit retention/compression in ~2-3 months (zstd parquet or S3 offload).

Run modes for testing: every poller has `--once`; trades has `--seconds N`.
