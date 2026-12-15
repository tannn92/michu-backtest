"""Diagnose the extreme single-day portfolio losses."""
from __future__ import annotations

import datetime as dt
import json
import os

import numpy as np

from strategy import load_real, _date

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.path.join(HERE, "scratch")


def main() -> None:
    events = json.load(open(os.path.join(SCRATCH, "events.json")))
    worst = []
    for e in events:
        rows = [r for r in load_real(e["symbol"]) if int(r[0]) <= e["era_end_ms"]]
        if len(rows) <= 8:
            continue
        entry = float(rows[7][4])
        for k in range(8, min(46, len(rows))):
            r = (float(rows[k][4]) - float(rows[k - 1][4])) / entry
            worst.append((r, e["symbol"], _date(int(rows[k][0])), float(rows[k - 1][4]),
                          float(rows[k][4]), entry))
    worst.sort(key=lambda x: -x[0])
    print("Top 15 single-day (P_t - P_t-1)/P_entry moves inside the d7->d45 window:")
    for r, s, d, pp, pn, en in worst[:15]:
        print(f"  {s:<16} {d}  entry={en:<12.6g} prev={pp:<12.6g} now={pn:<12.6g}  r={r*100:>10.1f}%")

    print("\nCheck the top offender's raw series:")
    sym = worst[0][1]
    rows = [r for r in load_real(sym) if r[5] > 0]
    print(f"  {sym}: {len(rows)} real bars")
    for i in range(0, min(20, len(rows))):
        print(f"    d{i} {_date(int(rows[i][0]))} o={rows[i][1]:<12.6g} c={rows[i][4]:<12.6g} "
              f"vol={rows[i][5]:<14.4g} qvol={rows[i][6]:<14.4g} n={rows[i][7]}")


if __name__ == "__main__":
    main()
