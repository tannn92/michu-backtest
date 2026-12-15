"""hlbot.signals — Telegram signal bot for Binance USDⓈ-M perps quoted in USDC (SIGNALS ONLY).

Never places orders. Every signal carries its model's lab status tag and is written to a
forward ledger that is scored against later candles — the bot is a forward-test as much as a
signal feed. See ``README.md`` in this package.
"""
from __future__ import annotations

__all__ = ["__version__"]
__version__ = "0.1.0"
