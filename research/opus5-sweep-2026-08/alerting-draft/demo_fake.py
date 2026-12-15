"""Runnable demo of the alert flow on a FAKE transport (no real Telegram calls).

    PYTHONPATH=. .venv/bin/python research/opus5-sweep-2026-08/alerting-draft/demo_fake.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from alerts import AlertPolicy, TelegramAlerter  # noqa: E402


def main() -> None:
    sent: list[str] = []
    alerter = TelegramAlerter(
        "FAKE", "42", transport=lambda url, p: sent.append(p["text"]) or True)
    policy = AlertPolicy(alerter, session_id="live-overlay-eth")

    policy.process_start("universe=['BTC','ETH'] tf=1d")
    policy.fill("ETH", "long", 0.0082, 2464.0, fee=0.009092)
    policy.order_rejected("ETH", "minTradeNtlRejected")
    policy.order_rejected("ETH", "minTradeNtlRejected")   # deduped — silent
    policy.ws_reconnect(14.0)
    policy.heartbeat(99.63, 1, -0.06)
    policy.treasury_deposit(89.83, "0x8598d52b3a02")
    policy.guardian_halt(25.0)
    policy.guardian_halt(30.0)                            # latched — silent
    policy.process_stop("operator interrupt")

    print(f"--- {len(sent)} alerts delivered (2 correctly suppressed) ---")
    for msg in sent:
        print(msg)


if __name__ == "__main__":
    main()
