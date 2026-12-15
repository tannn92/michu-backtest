# Real-data parity fixture (TASK-009)

- source: Binance klines | symbols: BTC, ETH
- UTC day: 2026-06-27 (fully closed → immutable/reproducible)
- layout: store/<source>/<symbol>/<tf>/<YYYYMM>.parquet (canonical OHLCV)
- two timeframes (pick per test): 5m full day, 1m first 5h

| symbol | tf | pair | bars | window UTC | sha256(parquet) |
|---|---|---|---|---|---|
| BTC | 5m | BTCUSDT | 288 | 00:00–00:00 | `3ec3d5db8c6b0a0dcd58a75ec968677262b320f32efbdee76ca9d340e9cabe07` |
| ETH | 5m | ETHUSDT | 288 | 00:00–00:00 | `ad651fc09a053437a0ba7de78d963b44b55170f26373e561e36da55e43768002` |
| BTC | 1m | BTCUSDT | 300 | 00:00–05:00 | `faa2374a7f87d06e176a78893554c7426bc9433fb653b1a242646dc34ffca9e6` |
| ETH | 1m | ETHUSDT | 300 | 00:00–05:00 | `616d5299586b3e482dcce8467305d064dd229b1ec6390a6b9a5d1eab5ccc45f6` |
