"""US high-impact macro releases — deterministic calendar + the ``macro_sweep`` INFO model.

WHY THIS EXISTS
---------------
Owner observation 2026-09-11 12:30 UTC (August CPI): BTC sat ~77 000 between two Coinglass
liquidation bands; on the print the 1m candle swept ~76 000 *through* the lower band and
closed back ~77 200.  Question: "tin ra là cái cớ săn thanh khoản?".  The campaign
``research/macro-sweep-2026-09/`` tested it.  ``MacroSweepModel.status_tag`` carries the
verdict verbatim — read it before you trade anything this module prints.

CALENDAR SOURCES (deterministic, public, no scraping of paid sites)
------------------------------------------------------------------
* CPI + Employment Situation (NFP), 08:30 America/New_York:
  ``https://www.bls.gov/schedule/<YYYY>/home.htm`` (archived BLS release schedules,
  2020-2025) and ``https://www.bls.gov/schedule/news_release/{cpi,empsit}.htm`` (2026).
  The archived pages carry the ACTUAL dates, including the 2025 federal-shutdown
  reschedules (Sep-2025 CPI → 2025-10-24, Oct-2025 CPI never published, Sep-2025 jobs →
  2025-11-20, Oct+Nov-2025 jobs → 2025-12-16).
* FOMC statement, 14:00 America/New_York on the final day of a SCHEDULED meeting:
  ``https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm`` (2021-2027, statement
  date read off the ``monetaryYYYYMMDDa`` press-release link) and
  ``.../fomchistorical2020.htm`` (2020).  Unscheduled meetings, notation votes and the
  cancelled 2020-03-17/18 meeting are EXCLUDED — irregular release times.
* ISM Manufacturing (1st US business day) and ISM Services (3rd US business day),
  10:00 America/New_York — RULE-DERIVED (ISM's published convention), not a scraped table.
* PCE (BEA "Personal Income and Outlays") and Advance Retail Sales (Census MARTS) are
  **BLOCKED-DATA**: census.gov answers 403 and the BEA news archive is a JS facet page from
  this host.  Lab rule 6 = no fabricated dates, so they are simply absent from the calendar.

The tables end at 2026-12 (BLS) / 2027-12 (FOMC); ``upcoming_events`` raises past that.
No network, no state — pure functions on dates.
"""
from __future__ import annotations

import datetime as _dt
import math
from dataclasses import dataclass, field

import pandas as pd

from hlbot.strategies.indicators import atr

from .levels import (
    KIND_PDH,
    KIND_PDL,
    KIND_ROUND,
    KIND_SWING_HIGH,
    KIND_SWING_LOW,
    LONG,
    Level,
    fractal_pivots,
    round_step,
)
from .models import REGIME_INTERVAL, Signal, SignalModel, regime_state, signal_id

__all__ = [
    "CPI", "NFP", "FOMC", "ISM_MFG", "ISM_SVC", "PRIMARY_KINDS", "SECONDARY_KINDS",
    "MacroEvent", "MacroSweepModel", "all_events", "calendar_horizon_ms", "easter",
    "et_to_utc_ms", "nth_business_day", "resting_plan", "upcoming_events",
    "us_eastern_utc_offset", "us_federal_holidays",
]

CPI, NFP, FOMC, ISM_MFG, ISM_SVC = "CPI", "NFP", "FOMC", "ISM_MFG", "ISM_SVC"
PRIMARY_KINDS = (CPI, NFP, FOMC)
SECONDARY_KINDS = (ISM_MFG, ISM_SVC)
BLOCKED_KINDS = ("PCE", "RETAIL_SALES")   # see module docstring — no source, no dates

MINUTE_MS = 60_000
DAY_MS = 86_400_000

# release clock in America/New_York (hour, minute)
ET_CLOCK: dict[str, tuple[int, int]] = {
    CPI: (8, 30), NFP: (8, 30), FOMC: (14, 0), ISM_MFG: (10, 0), ISM_SVC: (10, 0),
}

# ---------------------------------------------------------------------------- raw tables

#: CPI news-release dates, 08:30 ET (BLS archived schedules; see module docstring).
CPI_DATES: tuple[str, ...] = (
    "2020-01-14", "2020-02-13", "2020-03-11", "2020-04-10", "2020-05-12", "2020-06-10",
    "2020-07-14", "2020-08-12", "2020-09-11", "2020-10-13", "2020-11-12", "2020-12-10",
    "2021-01-13", "2021-02-10", "2021-03-10", "2021-04-13", "2021-05-12", "2021-06-10",
    "2021-07-13", "2021-08-11", "2021-09-14", "2021-10-13", "2021-11-10", "2021-12-10",
    "2022-01-12", "2022-02-10", "2022-03-10", "2022-04-12", "2022-05-11", "2022-06-10",
    "2022-07-13", "2022-08-10", "2022-09-13", "2022-10-13", "2022-11-10", "2022-12-13",
    "2023-01-12", "2023-02-14", "2023-03-14", "2023-04-12", "2023-05-10", "2023-06-13",
    "2023-07-12", "2023-08-10", "2023-09-13", "2023-10-12", "2023-11-14", "2023-12-12",
    "2024-01-11", "2024-02-13", "2024-03-12", "2024-04-10", "2024-05-15", "2024-06-12",
    "2024-07-11", "2024-08-14", "2024-09-11", "2024-10-10", "2024-11-13", "2024-12-11",
    "2025-01-15", "2025-02-12", "2025-03-12", "2025-04-10", "2025-05-13", "2025-06-11",
    "2025-07-15", "2025-08-12", "2025-09-11", "2025-10-24", "2025-12-18",
    "2026-01-13", "2026-02-13", "2026-03-11", "2026-04-10", "2026-05-12", "2026-06-10",
    "2026-07-14", "2026-08-12", "2026-09-11", "2026-10-14", "2026-11-10", "2026-12-10",
)

#: Employment Situation ("NFP") release dates, 08:30 ET.
NFP_DATES: tuple[str, ...] = (
    "2020-01-10", "2020-02-07", "2020-03-06", "2020-04-03", "2020-05-08", "2020-06-05",
    "2020-07-02", "2020-08-07", "2020-09-04", "2020-10-02", "2020-11-06", "2020-12-04",
    "2021-01-08", "2021-02-05", "2021-03-05", "2021-04-02", "2021-05-07", "2021-06-04",
    "2021-07-02", "2021-08-06", "2021-09-03", "2021-10-08", "2021-11-05", "2021-12-03",
    "2022-01-07", "2022-02-04", "2022-03-04", "2022-04-01", "2022-05-06", "2022-06-03",
    "2022-07-08", "2022-08-05", "2022-09-02", "2022-10-07", "2022-11-04", "2022-12-02",
    "2023-01-06", "2023-02-03", "2023-03-10", "2023-04-07", "2023-05-05", "2023-06-02",
    "2023-07-07", "2023-08-04", "2023-09-01", "2023-10-06", "2023-11-03", "2023-12-08",
    "2024-01-05", "2024-02-02", "2024-03-08", "2024-04-05", "2024-05-03", "2024-06-07",
    "2024-07-05", "2024-08-02", "2024-09-06", "2024-10-04", "2024-11-01", "2024-12-06",
    "2025-01-10", "2025-02-07", "2025-03-07", "2025-04-04", "2025-05-02", "2025-06-06",
    "2025-07-03", "2025-08-01", "2025-09-05", "2025-11-20", "2025-12-16",
    "2026-01-09", "2026-02-11", "2026-03-06", "2026-04-03", "2026-05-08", "2026-06-05",
    "2026-07-02", "2026-08-07", "2026-09-04", "2026-10-02", "2026-11-06", "2026-12-04",
)

#: FOMC statement dates (final day of a SCHEDULED meeting), 14:00 ET.
FOMC_DATES: tuple[str, ...] = (
    "2020-01-29", "2020-04-29", "2020-06-10", "2020-07-29", "2020-09-16", "2020-11-05",
    "2020-12-16",
    "2021-01-27", "2021-03-17", "2021-04-28", "2021-06-16", "2021-07-28", "2021-09-22",
    "2021-11-03", "2021-12-15",
    "2022-01-26", "2022-03-16", "2022-05-04", "2022-06-15", "2022-07-27", "2022-09-21",
    "2022-11-02", "2022-12-14",
    "2023-02-01", "2023-03-22", "2023-05-03", "2023-06-14", "2023-07-26", "2023-09-20",
    "2023-11-01", "2023-12-13",
    "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18",
    "2024-11-07", "2024-12-18",
    "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30", "2025-09-17",
    "2025-10-29", "2025-12-10",
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17", "2026-07-29", "2026-09-16",
    "2026-10-28", "2026-12-09",
    "2027-01-27", "2027-03-17", "2027-04-28", "2027-06-09", "2027-07-28", "2027-09-15",
    "2027-10-27", "2027-12-08",
)

_TABLE_LAST_MS_HINT = "2026-12-31"   # BLS tables end here; FOMC runs to 2027-12


# ---------------------------------------------------------------------------- time helpers

def us_eastern_utc_offset(d: _dt.date) -> int:
    """UTC offset in hours for America/New_York on ``d`` (−4 EDT, −5 EST).

    US DST: second Sunday of March 02:00 local → first Sunday of November 02:00 local.
    Every release in this module is at 08:30/10:00/14:00 local, i.e. after the 02:00
    switch, so a date-level rule is exact."""
    start = _nth_weekday(d.year, 3, 6, 2)     # 2nd Sunday of March
    end = _nth_weekday(d.year, 11, 6, 1)      # 1st Sunday of November
    return -4 if start <= d < end else -5


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> _dt.date:
    """``n``-th ``weekday`` (Mon=0 … Sun=6) of ``month``."""
    first = _dt.date(year, month, 1)
    delta = (weekday - first.weekday()) % 7
    return first + _dt.timedelta(days=delta + 7 * (n - 1))


def _last_weekday(year: int, month: int, weekday: int) -> _dt.date:
    nxt = _dt.date(year + (month == 12), month % 12 + 1, 1)
    last = nxt - _dt.timedelta(days=1)
    return last - _dt.timedelta(days=(last.weekday() - weekday) % 7)


def et_to_utc_ms(d: _dt.date, hour: int, minute: int) -> int:
    """Epoch-ms of ``hour:minute`` America/New_York on ``d``."""
    naive = _dt.datetime(d.year, d.month, d.day, hour, minute, tzinfo=_dt.timezone.utc)
    return int(naive.timestamp() * 1000) - us_eastern_utc_offset(d) * 3_600_000


def easter(year: int) -> _dt.date:
    """Gregorian Easter Sunday (anonymous algorithm) — needed for Good Friday."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (b - (b + 8) // 25 + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    ll = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ll) // 451
    month = (h + ll - 7 * m + 114) // 31
    day = ((h + ll - 7 * m + 114) % 31) + 1
    return _dt.date(year, month, day)


def us_federal_holidays(year: int) -> set[_dt.date]:
    """US FEDERAL holiday set (weekday observance).  Used only to walk ISM's
    "1st / 3rd business day of the month" rule.

    Federal, not NYSE: Good Friday is a market holiday but NOT a federal one, and ISM
    treats it as a business day — the 2021-04-05 ISM Services release (Apr 1 = BD1,
    Good Friday Apr 2 = BD2, Apr 5 = BD3) is the calibration case."""
    out: set[_dt.date] = set()

    def observed(d: _dt.date) -> _dt.date:
        if d.weekday() == 5:
            return d - _dt.timedelta(days=1)
        if d.weekday() == 6:
            return d + _dt.timedelta(days=1)
        return d

    out.add(observed(_dt.date(year, 1, 1)))
    out.add(_nth_weekday(year, 1, 0, 3))                       # MLK
    out.add(_nth_weekday(year, 2, 0, 3))                       # Washington's Birthday
    out.add(_last_weekday(year, 5, 0))                         # Memorial Day
    if year >= 2021:
        out.add(observed(_dt.date(year, 6, 19)))               # Juneteenth
    out.add(observed(_dt.date(year, 7, 4)))
    out.add(_nth_weekday(year, 9, 0, 1))                       # Labor Day
    out.add(_nth_weekday(year, 10, 0, 2))                      # Columbus Day
    out.add(observed(_dt.date(year, 11, 11)))                  # Veterans Day
    out.add(_nth_weekday(year, 11, 3, 4))                      # Thanksgiving
    out.add(observed(_dt.date(year, 12, 25)))
    return out


def nth_business_day(year: int, month: int, n: int) -> _dt.date:
    """``n``-th US business day of the month (Mon-Fri minus ``us_federal_holidays``)."""
    if n < 1:
        raise ValueError("n must be >= 1")
    hol = us_federal_holidays(year)
    d = _dt.date(year, month, 1)
    count = 0
    while True:
        if d.weekday() < 5 and d not in hol:
            count += 1
            if count == n:
                return d
        d += _dt.timedelta(days=1)


# ---------------------------------------------------------------------------- the calendar

@dataclass(frozen=True)
class MacroEvent:
    kind: str
    ts: int                      # release instant, epoch-ms UTC
    date: str                    # YYYY-MM-DD (US Eastern date)
    et_hour: int
    et_minute: int
    tier: str                    # primary | secondary
    source: str                  # official | rule

    @property
    def iso(self) -> str:
        return _dt.datetime.fromtimestamp(self.ts / 1000,
                                          tz=_dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")

    def to_dict(self) -> dict:
        return {"kind": self.kind, "ts": self.ts, "date": self.date, "utc": self.iso,
                "et": f"{self.et_hour:02d}:{self.et_minute:02d}", "tier": self.tier,
                "source": self.source}


def _from_table(kind: str, dates: tuple[str, ...], tier: str) -> list[MacroEvent]:
    h, m = ET_CLOCK[kind]
    out = []
    for s in dates:
        d = _dt.date.fromisoformat(s)
        out.append(MacroEvent(kind, et_to_utc_ms(d, h, m), s, h, m, tier, "official"))
    return out


def _ism_events(y0: int, y1: int) -> list[MacroEvent]:
    out = []
    for y in range(y0, y1 + 1):
        for mo in range(1, 13):
            for kind, nth in ((ISM_MFG, 1), (ISM_SVC, 3)):
                d = nth_business_day(y, mo, nth)
                h, mi = ET_CLOCK[kind]
                out.append(MacroEvent(kind, et_to_utc_ms(d, h, mi), d.isoformat(), h, mi,
                                      "secondary", "rule"))
    return out


def calendar_horizon_ms() -> int:
    """Last instant the OFFICIAL tables cover (BLS schedules end 2026-12)."""
    return et_to_utc_ms(_dt.date.fromisoformat(_TABLE_LAST_MS_HINT), 23, 59)


def all_events(start_ms: int | None = None, end_ms: int | None = None,
               kinds: tuple[str, ...] | None = None) -> list[MacroEvent]:
    """Every known release in ``[start_ms, end_ms]``, sorted by time.

    ``kinds`` defaults to primary + secondary.  ISM rows are rule-derived (``source='rule'``)
    and are generated for 2019-2028 only."""
    kinds = tuple(kinds) if kinds else PRIMARY_KINDS + SECONDARY_KINDS
    out: list[MacroEvent] = []
    if CPI in kinds:
        out += _from_table(CPI, CPI_DATES, "primary")
    if NFP in kinds:
        out += _from_table(NFP, NFP_DATES, "primary")
    if FOMC in kinds:
        out += _from_table(FOMC, FOMC_DATES, "primary")
    if ISM_MFG in kinds or ISM_SVC in kinds:
        out += [e for e in _ism_events(2019, 2028) if e.kind in kinds]
    if start_ms is not None:
        out = [e for e in out if e.ts >= start_ms]
    if end_ms is not None:
        out = [e for e in out if e.ts <= end_ms]
    return sorted(out, key=lambda e: (e.ts, e.kind))


def upcoming_events(now: int | float | _dt.datetime, days: int = 7,
                    kinds: tuple[str, ...] | None = None) -> list[MacroEvent]:
    """Releases in ``(now, now + days]``.  ``now`` = epoch-ms, epoch-s or aware datetime.

    Raises ``LookupError`` when the window runs past the official tables (2026-12) — better
    a loud failure than a silently empty calendar.  PCE / retail sales are BLOCKED-DATA
    (see module docstring) and are never returned."""
    now_ms = _as_ms(now)
    end = now_ms + days * DAY_MS
    if end > calendar_horizon_ms():
        raise LookupError(
            f"macro calendar ends {_TABLE_LAST_MS_HINT}; refresh CPI_DATES/NFP_DATES from "
            "https://www.bls.gov/schedule/news_release/ and FOMC_DATES from "
            "https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm")
    return [e for e in all_events(now_ms + 1, end, kinds)]


def _as_ms(now: int | float | _dt.datetime) -> int:
    if isinstance(now, _dt.datetime):
        d = now if now.tzinfo else now.replace(tzinfo=_dt.timezone.utc)
        return int(d.timestamp() * 1000)
    v = float(now)
    return int(v if v > 1e11 else v * 1000)


# ---------------------------------------------------------------------------- the rule

@dataclass(frozen=True)
class RestingPlan:
    """The campaign's frozen book rule, evaluated on pre-release data only."""

    ref: float                    # last close known at decision time
    level_below: float
    level_above: float
    below_origin: str
    above_origin: str
    buy_limit: float
    sell_limit: float
    buy_stop: float
    sell_stop: float
    tp1: float                    # pre-release reference (P0 proxy)
    tp2: float                    # mid of the pre-release 12 h range
    range_high: float
    range_low: float
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        d = {k: v for k, v in self.__dict__.items() if k != "extra"}
        d["extra"] = dict(self.extra)
        return d


BUFFER = 0.0010        # resting order sits this far BEYOND the level (10 bps)
SL_PCT = 0.0060        # stop sits this far beyond the level (60 bps)
LOOKBACK_MS = 12 * 3_600_000
PIVOT_K = 2            # 5-bar fractal on 5m


def _nearest(levels: list[Level], ref: float, below: bool) -> Level | None:
    cand = [x for x in levels if (x.price < ref if below else x.price > ref)]
    if not cand:
        return None
    return max(cand, key=lambda x: x.price) if below else min(cand, key=lambda x: x.price)


def resting_plan(ref: float, frame_5m: pd.DataFrame, *, now_ms: int,
                 frame_1d: pd.DataFrame | None = None,
                 buffer: float = BUFFER, sl_pct: float = SL_PCT) -> RestingPlan | None:
    """Levels + the two resting orders from data strictly BEFORE ``now_ms``.

    Level pool = 5-bar fractal pivots on the prior 12 h of 5m bars, the previous UTC day's
    high/low (``frame_1d``, optional) and the nearest minor round numbers.  Returns ``None``
    when no level exists on one of the two sides."""
    pre = frame_5m[frame_5m["ts"] < now_ms]
    pre = pre[pre["ts"] >= now_ms - LOOKBACK_MS]
    if len(pre) < 2 * PIVOT_K + 1 or not (ref > 0) or not math.isfinite(ref):
        return None
    pool = fractal_pivots(pre, PIVOT_K, interval="5m")
    if frame_1d is not None and not frame_1d.empty:
        d0 = (now_ms // DAY_MS) * DAY_MS
        prev = frame_1d[(frame_1d["ts"] >= d0 - DAY_MS) & (frame_1d["ts"] < d0)]
        if not prev.empty:
            pool += [Level(float(prev["high"].iloc[-1]), KIND_PDH, ts=int(prev["ts"].iloc[-1])),
                     Level(float(prev["low"].iloc[-1]), KIND_PDL, ts=int(prev["ts"].iloc[-1]))]
    minor, _major = round_step(ref)
    pool += [Level(float(math.floor(ref / minor) * minor), KIND_ROUND),
             Level(float(math.ceil(ref / minor) * minor), KIND_ROUND)]
    lo = _nearest([x for x in pool if x.kind in (KIND_SWING_LOW, KIND_PDL, KIND_ROUND)],
                  ref, below=True)
    hi = _nearest([x for x in pool if x.kind in (KIND_SWING_HIGH, KIND_PDH, KIND_ROUND)],
                  ref, below=False)
    if lo is None or hi is None:
        return None
    rng_h, rng_l = float(pre["high"].max()), float(pre["low"].min())
    return RestingPlan(
        ref=ref, level_below=lo.price, level_above=hi.price,
        below_origin=lo.label(), above_origin=hi.label(),
        buy_limit=lo.price * (1 - buffer), sell_limit=hi.price * (1 + buffer),
        buy_stop=lo.price * (1 - sl_pct), sell_stop=hi.price * (1 + sl_pct),
        tp1=ref, tp2=(rng_h + rng_l) / 2.0, range_high=rng_h, range_low=rng_l,
        extra={"n_pivots": len(pool), "lookback_h": LOOKBACK_MS / 3_600_000},
    )


# ---------------------------------------------------------------------------- the model

INFO = "INFO"
#: campaign verdict — kept verbatim in every signal this model emits
MACRO_SWEEP_TAG = (
    "lab: KILLED type 1 (zero-info-gross) — macro-sweep-2026-09. The release minute IS "
    "2.8-3.0x more volatile than the same clock minute on non-event days, and the nearest "
    "level IS swept more often (95-97% vs 82-88%) — but AFTER the sweep price reverts LESS "
    "than on control days (-4 to -14 pp), and the resting-limit book loses in 32/32 "
    "symbol x half x variant cells on BOTH ends of the fill bracket (event -10 to -24 "
    "bps/window vs control -6 to +0.5). INFO only — never an entry.")


class MacroSweepModel(SignalModel):
    """5 minutes before a PRIMARY US macro release, print the two resting levels.

    ``side`` is ``"INFO"`` on purpose — no execution path treats it as LONG/SHORT, because
    the campaign KILLED the rule.  The flat ``stop``/``tp1``/``tp2`` fields carry the BUY
    leg (the only leg the flat schema can hold); ``extra['plan']`` carries both legs plus
    the event.  Needs ``frames['5m']`` (≥ 12 h) and optionally ``frames['1d']``.
    """

    name = "macro_sweep"
    intervals = ("1m", "5m")
    warmup = 30
    with_trend = False

    def __init__(self, *, lead_min: int = 5, kinds: tuple[str, ...] = PRIMARY_KINDS,
                 **kw) -> None:
        super().__init__(**kw)
        self.lead_ms = int(lead_min) * MINUTE_MS
        self.kinds = tuple(kinds)

    @property
    def status_tag(self) -> str:
        return MACRO_SWEEP_TAG

    def _raw(self, symbol, interval, df):
        return None

    def pending_event(self, bar_close_ms: int) -> MacroEvent | None:
        """The primary release this bar-close is the LAST one before, within ``lead_ms``."""
        for e in all_events(bar_close_ms, bar_close_ms + self.lead_ms, self.kinds):
            return e
        return None

    def evaluate_ex(self, symbol, interval, frames, *, now_ms=None):
        self.last_rejection = None
        if interval not in self.intervals:
            return None
        df = frames.get(interval)
        f5 = frames.get("5m")
        if df is None or len(df) < self.warmup or f5 is None or f5.empty:
            return None
        step = MINUTE_MS if interval == "1m" else 5 * MINUTE_MS
        bar_ts = int(df["ts"].iloc[-1])
        close_ms = bar_ts + step
        ev = self.pending_event(close_ms)
        if ev is None or (ev.ts - close_ms) <= self.lead_ms - step:
            return None                      # exactly one bar per event fires
        ref = float(df["close"].iloc[-1])
        plan = resting_plan(ref, f5, now_ms=close_ms, frame_1d=frames.get("1d"))
        if plan is None:
            return None
        a = float(atr(df["high"], df["low"], df["close"], self.atr_len).iloc[-1])
        if not (a > 0) or not math.isfinite(a):
            a = 0.0
        r_price = abs(plan.buy_limit - plan.buy_stop)
        reason = (f"{ev.kind} {ev.iso} còn {int((ev.ts - close_ms) / MINUTE_MS)} phút — "
                  f"GHI CHÚ (không phải lệnh): mức chờ mua {plan.buy_limit:.2f} "
                  f"(dưới {plan.below_origin}), mức chờ bán {plan.sell_limit:.2f} "
                  f"(trên {plan.above_origin}); TP {plan.tp1:.2f}/{plan.tp2:.2f}. "
                  f"Trạng thái lab: {self.status_tag}")
        return Signal(
            id=signal_id(self.name, symbol, interval, bar_ts), model=self.name,
            model_status_tag=self.status_tag, symbol=symbol, interval=interval, side=INFO,
            entry=plan.ref, stop=plan.buy_stop, tp1=plan.tp1, tp2=plan.tp2,
            r_price=r_price, r_pct=r_price / plan.ref * 100 if plan.ref else 0.0,
            stop_pct=(plan.buy_stop - plan.ref) / plan.ref * 100 if plan.ref else 0.0,
            atr=a, regime=regime_state(frames.get(REGIME_INTERVAL)), reason=reason,
            bar_ts=bar_ts, timestamp=_iso_ms(now_ms if now_ms is not None else close_ms),
            sl_origin=plan.below_origin, tp1_origin="giá tham chiếu trước tin",
            tp2_origin="giữa biên độ 12h trước tin", level_mode="macro_sweep",
            params={**dict(self.params), "lead_min": self.lead_ms // MINUTE_MS,
                    "buffer": BUFFER, "sl_pct": SL_PCT},
            config_version=self.config_version,
            extra={"event": ev.to_dict(), "plan": plan.to_dict(), "side_hint": LONG,
                   "verdict": MACRO_SWEEP_TAG},
        )


def _iso_ms(ms: int) -> str:
    return _dt.datetime.fromtimestamp(ms / 1000, tz=_dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
