"""Build the frozen event + control calendar for `macro-sweep-2026-09` (PREREG §4, §5).

Writes `events.csv`: one row per WINDOW (an event window or one of its K=5 matched-control
windows, or a random-minute null draw).  No market data is read here — this file only turns the
official release calendar in `hlbot.signals.macro_events` into the windows the harness will
measure.  Deterministic: same inputs → same CSV (random null is seeded).

    python events.py
"""
from __future__ import annotations

import datetime as _dt
import pathlib
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from hlbot.signals.macro_events import (  # noqa: E402
    FOMC,
    PRIMARY_KINDS,
    SECONDARY_KINDS,
    all_events,
)

HERE = pathlib.Path(__file__).resolve().parent

DAY_MS = 86_400_000
MIN_MS = 60_000

# --- frozen sample bounds (PREREG §4) --------------------------------------------------
SAMPLE_START = int(_dt.datetime(2020, 1, 1, tzinfo=_dt.timezone.utc).timestamp() * 1000)
CUTOFF = int(_dt.datetime(2026, 9, 11, 12, 0, tzinfo=_dt.timezone.utc).timestamp() * 1000)
HORIZON_MS = 240 * MIN_MS            # a window is usable only if t + 240m <= CUTOFF
H1_END = int(_dt.datetime(2023, 1, 1, tzinfo=_dt.timezone.utc).timestamp() * 1000)

CONTROL_OFFSETS_DAYS = (-7, 7, -14, 14, -21, 21, -28, 28)   # nearest-first
K_CONTROLS = 5
N_RANDOM = 200
SEED = 20260911

KINDS = PRIMARY_KINDS + SECONDARY_KINDS


def _day(ts: int) -> int:
    return (ts // DAY_MS) * DAY_MS


def build() -> pd.DataFrame:
    evs = [e for e in all_events(SAMPLE_START, CUTOFF - HORIZON_MS, KINDS)]
    all_cal = all_events(SAMPLE_START - 40 * DAY_MS, CUTOFF + 40 * DAY_MS, KINDS)

    # days that may never be used as a control: any event day, and FOMC meeting day-1
    blocked: set[int] = set()
    for e in all_cal:
        blocked.add(_day(e.ts))
        if e.kind == FOMC:
            blocked.add(_day(e.ts) - DAY_MS)

    rows = []
    n_dropped = 0
    for i, e in enumerate(evs):
        ctrls = []
        for off in CONTROL_OFFSETS_DAYS:
            ts = e.ts + off * DAY_MS
            if ts < SAMPLE_START or ts + HORIZON_MS > CUTOFF:
                continue
            if _day(ts) in blocked:
                continue
            ctrls.append((off, ts))
            if len(ctrls) == K_CONTROLS:
                break
        if len(ctrls) < K_CONTROLS:
            n_dropped += 1
            continue
        eid = f"{e.kind}_{e.date}"
        rows.append(dict(window_id=f"{eid}#E", event_id=eid, role="event", kind=e.kind,
                         tier=e.tier, source=e.source, ts=e.ts, offset_days=0,
                         half="H1" if e.ts < H1_END else "H2",
                         utc=_iso(e.ts), year=_year(e.ts)))
        for off, ts in ctrls:
            rows.append(dict(window_id=f"{eid}#C{off:+d}", event_id=eid, role="control",
                             kind=e.kind, tier=e.tier, source=e.source, ts=ts,
                             offset_days=off, half="H1" if e.ts < H1_END else "H2",
                             utc=_iso(ts), year=_year(e.ts)))
    # N2 random-minute null (shared across symbols; seeded)
    rng = np.random.default_rng(SEED)
    free_days = [d for d in range(_day(SAMPLE_START),
                                  _day(CUTOFF - HORIZON_MS) + DAY_MS, DAY_MS)
                 if d not in blocked]
    picks = rng.choice(len(free_days), size=N_RANDOM, replace=False)
    mins = rng.integers(0, 1440, size=N_RANDOM)
    for j, (pi, mi) in enumerate(zip(picks, mins, strict=True)):
        ts = free_days[int(pi)] + int(mi) * MIN_MS
        if ts + HORIZON_MS > CUTOFF:
            ts -= DAY_MS
        rows.append(dict(window_id=f"RND_{j:03d}", event_id=f"RND_{j:03d}", role="random",
                         kind="RANDOM", tier="null", source="seed", ts=ts, offset_days=0,
                         half="H1" if ts < H1_END else "H2", utc=_iso(ts), year=_year(ts)))

    df = pd.DataFrame(rows).sort_values(["ts", "window_id"]).reset_index(drop=True)
    df.attrs["n_dropped"] = n_dropped
    return df


def _iso(ts: int) -> str:
    return _dt.datetime.fromtimestamp(ts / 1000, tz=_dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def _year(ts: int) -> int:
    return _dt.datetime.fromtimestamp(ts / 1000, tz=_dt.timezone.utc).year


if __name__ == "__main__":
    df = build()
    out = HERE / "events.csv"
    df.to_csv(out, index=False)
    ev = df[df.role == "event"]
    print(f"windows      : {len(df)}")
    print(f"events       : {len(ev)}  (dropped for <5 controls: {df.attrs['n_dropped']})")
    print(ev.groupby(["tier", "kind"]).size().to_string())
    print(ev.groupby(["half", "tier"]).size().to_string())
    print(f"controls     : {(df.role == 'control').sum()}")
    print(f"random null  : {(df.role == 'random').sum()}")
    print(f"span         : {ev.utc.min()} .. {ev.utc.max()}")
    print(f"wrote {out}")
