"""DECISIVE TEST — survivorship-free, point-in-time-liquid universe.

The michu-43 universe was selected in 2026 (liquid survivors). This script rebuilds the
universe as it ACTUALLY was at each rebalance date, from every Binance USDT perp that ever
existed, and restricts to the top-N most liquid names by trailing-30d ADV at that date.

That removes universe-selection bias while keeping the liquidity profile tradeable — so it
separates "the factor works" from "the 2026-chosen coin list happens to exclude the blowups".

Two risk conventions are run:
  constant units (default)  - realistic buy-and-hold between rebalances, but a short that
                              rips 14x compounds its own notional (MYX 2025-09-08: +298% in
                              one day) and can bankrupt the book.
  daily_reset=True          - every position re-set to target weight daily; bounds per-name
                              risk. Extra turnover IS charged. This is the FAIREST version.

Prereq: run fetch_universe_par.py first, then build the broad panel (see build_broad()).

Usage: PYTHONPATH=. .venv/bin/python research/.../liquid_universe_test.py [UNICACHE_DIR]
"""
from __future__ import annotations

import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..")))

from diagnostics import build_panel_survivorship_free, concentration, crash_test  # noqa: E402
from xs_carry import ANN, TEST, TRAIN, Cfg, build_panel, fmt, run, stats  # noqa: E402

DEFAULT_UNI = ("<tmp>"
               "9a150e0d-312d-4b95-8147-c9e0aa329386/scratchpad/_unicache")


def build_broad(uni: str) -> dict[str, pd.DataFrame]:
    return build_panel_survivorship_free(build_panel(), cache=uni, replace=True)


def line(tag, r, extra=""):
    d = r.daily
    _, _, c = crash_test(d["r_net"])
    return ("   " + fmt(tag, stats(d["r_net"]))
            + f" | fund={d['r_fd'].mean()*ANN*100:+6.2f}% px={d['r_px'].mean()*ANN*100:+7.2f}%"
            f" turn={r.turnover:.0f}x spread={r.spread*1e4:5.1f}bps crashSR={c['sharpe']:+.2f}{extra}")


def main() -> None:
    uni = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_UNI
    broad = build_broad(uni)
    base = build_panel()
    print(f"broad panel: {broad['close'].shape[1]} symbols ever listed")

    for reset in (False, True):
        conv = "daily_reset (bounded per-name risk)" if reset else "constant units (buy-and-hold)"
        print(f"\n{'='*120}\nRISK CONVENTION: {conv}\n{'='*120}")
        for tag, per in (("TRAIN", TRAIN), ("TEST", TEST)):
            print(f"\n--- {tag} ---")
            print(line("michu-43 (curated/survivor-selected)",
                       run(base, Cfg(daily_reset=reset), per[0], per[1])))
            for N in (30, 50, 100, 200):
                print(line(f"surv-free PIT top-{N} liquid",
                           run(broad, Cfg(daily_reset=reset, top_liq=N), per[0], per[1])))
            print(line("surv-free ALL names",
                       run(broad, Cfg(daily_reset=reset), per[0], per[1])))


if __name__ == "__main__":
    main()
