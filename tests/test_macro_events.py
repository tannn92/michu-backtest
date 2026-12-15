"""hlbot.signals.macro_events — release calendar (incl. DST + irregular dates), the frozen
resting-level rule, and the INFO-only ``macro_sweep`` model.

No network: the calendar is a table + a business-day rule, the model reads pandas frames only.
"""
from __future__ import annotations

import datetime as dt

import pandas as pd
import pytest

from hlbot.signals import macro_events as me

MIN = 60_000
D1 = 86_400_000


def _utc(ts_ms: int) -> str:
    return dt.datetime.fromtimestamp(ts_ms / 1000, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def _ts(kind: str, date: str) -> int:
    hits = [e for e in me.all_events(kinds=(kind,)) if e.date == date]
    assert len(hits) == 1, f"{kind} {date} not in calendar"
    return hits[0].ts


# ------------------------------------------------------------------ DST / conversion

@pytest.mark.parametrize(("d", "off"), [
    (dt.date(2022, 3, 12), -5),   # day before DST starts
    (dt.date(2022, 3, 13), -4),   # 2nd Sunday of March
    (dt.date(2022, 11, 5), -4),   # day before DST ends
    (dt.date(2022, 11, 6), -5),   # 1st Sunday of November
    (dt.date(2026, 9, 11), -4),
    (dt.date(2026, 12, 10), -5),
])
def test_us_eastern_offset(d, off):
    assert me.us_eastern_utc_offset(d) == off


@pytest.mark.parametrize(("kind", "date", "utc"), [
    (me.CPI, "2026-09-11", "2026-09-11T12:30Z"),    # EDT — the owner's observation
    (me.CPI, "2025-12-18", "2025-12-18T13:30Z"),    # EST (shutdown-delayed November CPI)
    (me.CPI, "2021-03-10", "2021-03-10T13:30Z"),    # 4 days before DST starts
    (me.CPI, "2021-04-13", "2021-04-13T12:30Z"),    # EDT
    (me.NFP, "2021-04-02", "2021-04-02T12:30Z"),    # Good Friday jobs report
    (me.FOMC, "2021-06-16", "2021-06-16T18:00Z"),   # 14:00 EDT
    (me.FOMC, "2024-11-07", "2024-11-07T19:00Z"),   # 14:00 EST, election-shifted meeting
])
def test_release_instants(kind, date, utc):
    assert _utc(_ts(kind, date)) == utc


# ------------------------------------------------------------------ calendar content

def test_irregular_dates_present():
    """Dates a naive rule would get wrong."""
    for date in ("2021-10-08",     # 2nd Friday (BLS third-Friday-after-reference-week rule)
                 "2025-07-03",     # Thursday — July 4 fell on the Friday
                 "2025-11-20",     # shutdown-delayed September jobs report
                 "2026-02-11"):    # Wednesday — post-shutdown revised schedule
        assert _ts(me.NFP, date) > 0
    assert _ts(me.CPI, "2025-10-24") > 0        # shutdown-delayed September CPI


def test_october_2025_cpi_absent():
    """October-2025 CPI was never published — it must not be invented."""
    assert not [e for e in me.all_events(kinds=(me.CPI,)) if e.date.startswith("2025-11")]


def test_no_unscheduled_fomc():
    """2020 emergency meetings / notation votes have irregular times and are excluded."""
    dates = {e.date for e in me.all_events(kinds=(me.FOMC,))}
    for bad in ("2020-03-03", "2020-03-15", "2020-03-23", "2020-03-31", "2020-08-27",
                "2020-03-18"):
        assert bad not in dates
    assert "2020-03-15" not in dates and "2020-01-29" in dates


def test_calendar_is_sorted_and_unique():
    evs = me.all_events()
    assert [e.ts for e in evs] == sorted(e.ts for e in evs)
    assert len({(e.kind, e.ts) for e in evs}) == len(evs)
    kinds = {e.kind for e in evs}
    assert kinds == set(me.PRIMARY_KINDS) | set(me.SECONDARY_KINDS)
    assert not kinds & set(me.BLOCKED_KINDS)     # PCE / retail sales are BLOCKED-DATA


@pytest.mark.parametrize(("y", "m", "n", "want"), [
    (2021, 4, 3, "2021-04-05"),   # Good Friday (Apr 2) IS a business day for ISM
    (2021, 4, 1, "2021-04-01"),
    (2025, 9, 1, "2025-09-02"),   # Labor Day is not
    (2022, 1, 1, "2022-01-03"),   # Jan 1 Sat → federal holiday observed Dec 31
    (2024, 8, 1, "2024-08-01"),
])
def test_nth_business_day(y, m, n, want):
    assert me.nth_business_day(y, m, n).isoformat() == want


@pytest.mark.parametrize(("y", "want"), [(2021, "2021-04-04"), (2024, "2024-03-31"),
                                         (2026, "2026-04-05")])
def test_easter(y, want):
    assert me.easter(y).isoformat() == want


def test_upcoming_events_window_and_horizon():
    now = dt.datetime(2026, 9, 11, 0, 0, tzinfo=dt.timezone.utc)
    got = me.upcoming_events(now, days=7)
    kinds = {(e.kind, e.date) for e in got}
    assert (me.CPI, "2026-09-11") in kinds
    assert (me.FOMC, "2026-09-16") in kinds
    assert all(now.timestamp() * 1000 < e.ts <= now.timestamp() * 1000 + 7 * D1 for e in got)
    with pytest.raises(LookupError):
        me.upcoming_events(dt.datetime(2027, 6, 1, tzinfo=dt.timezone.utc), days=7)


# ------------------------------------------------------------------ the level rule

T_EVENT = _ts(me.CPI, "2026-09-11")        # 2026-09-11 12:30 UTC
DECIDE = T_EVENT - 5 * MIN                  # the model's decision instant


def _frame_5m() -> pd.DataFrame:
    """12 h of 5m bars: flat low 1019 / high 1027, with ONE dip low 1015 and ONE spike
    high 1030 — so the 5-bar fractal has exactly one swing low and one swing high."""
    n = 144
    start = DECIDE - n * 5 * MIN
    rows = []
    for i in range(n):
        low, high = 1019.0, 1027.0
        if i == 40:
            low = 1015.0
        if i == 90:
            high = 1030.0
        rows.append({"ts": start + i * 5 * MIN, "open": 1023.0, "high": high, "low": low,
                     "close": 1023.0, "volume": 1.0})
    return pd.DataFrame(rows)


def _frame_1d() -> pd.DataFrame:
    d0 = (DECIDE // D1) * D1
    return pd.DataFrame([
        {"ts": d0 - D1, "open": 1000.0, "high": 1100.0, "low": 990.0, "close": 1023.0,
         "volume": 1.0},
        {"ts": d0, "open": 1023.0, "high": 1030.0, "low": 1015.0, "close": 1023.0,
         "volume": 1.0},
    ])


def _frame_1m(last_open: int, n: int = 60) -> pd.DataFrame:
    rows = [{"ts": last_open - (n - 1 - i) * MIN, "open": 1023.0, "high": 1023.5,
             "low": 1022.5, "close": 1023.0, "volume": 1.0} for i in range(n)]
    return pd.DataFrame(rows)


def test_resting_plan_picks_nearest_level_each_side():
    plan = me.resting_plan(1023.0, _frame_5m(), now_ms=DECIDE, frame_1d=_frame_1d())
    assert plan is not None
    # swing low 1015 beats round-below 1000 and previous-day low 990
    assert plan.level_below == pytest.approx(1015.0)
    # swing high 1030 beats round-above 1050 and previous-day high 1100
    assert plan.level_above == pytest.approx(1030.0)
    assert plan.buy_limit == pytest.approx(1015.0 * (1 - me.BUFFER))
    assert plan.sell_limit == pytest.approx(1030.0 * (1 + me.BUFFER))
    assert plan.buy_stop == pytest.approx(1015.0 * (1 - me.SL_PCT))
    assert plan.sell_stop == pytest.approx(1030.0 * (1 + me.SL_PCT))
    assert plan.tp1 == pytest.approx(1023.0)
    assert plan.tp2 == pytest.approx((1030.0 + 1015.0) / 2)


def test_resting_plan_uses_only_pre_window_data():
    f5 = _frame_5m()
    future = f5.copy()
    future.loc[len(future)] = {"ts": DECIDE + 5 * MIN, "open": 1023.0, "high": 9999.0,
                               "low": 1.0, "close": 1023.0, "volume": 1.0}
    a = me.resting_plan(1023.0, f5, now_ms=DECIDE, frame_1d=_frame_1d())
    b = me.resting_plan(1023.0, future, now_ms=DECIDE, frame_1d=_frame_1d())
    assert (a.level_below, a.level_above) == (b.level_below, b.level_above)


def test_resting_plan_needs_both_sides():
    f5 = _frame_5m()
    assert me.resting_plan(1023.0, f5.head(3), now_ms=DECIDE) is None


# ------------------------------------------------------------------ the model

def _frames(last_open: int) -> dict[str, pd.DataFrame]:
    return {"1m": _frame_1m(last_open), "5m": _frame_5m(), "1d": _frame_1d()}


def test_model_fires_exactly_once_five_minutes_before():
    m = me.MacroSweepModel(lead_min=5)
    early = m.evaluate("BTCUSDT", "1m", _frames(T_EVENT - 7 * MIN), now_ms=T_EVENT - 6 * MIN)
    on_time = m.evaluate("BTCUSDT", "1m", _frames(T_EVENT - 6 * MIN), now_ms=T_EVENT - 5 * MIN)
    late = m.evaluate("BTCUSDT", "1m", _frames(T_EVENT - 5 * MIN), now_ms=T_EVENT - 4 * MIN)
    after = m.evaluate("BTCUSDT", "1m", _frames(T_EVENT + 3 * MIN), now_ms=T_EVENT + 4 * MIN)
    assert early is None and late is None and after is None
    assert on_time is not None


def test_model_signal_is_info_only_and_carries_both_legs():
    m = me.MacroSweepModel(lead_min=5)
    sig = m.evaluate("BTCUSDT", "1m", _frames(T_EVENT - 6 * MIN), now_ms=T_EVENT - 5 * MIN)
    assert sig.side == "INFO" and sig.side not in ("LONG", "SHORT")
    assert sig.model_status_tag == me.MACRO_SWEEP_TAG
    assert "macro-sweep-2026-09" in sig.model_status_tag
    assert sig.extra["event"]["kind"] == me.CPI
    assert sig.extra["event"]["utc"] == "2026-09-11T12:30Z"
    plan = sig.extra["plan"]
    assert plan["buy_limit"] == pytest.approx(1015.0 * (1 - me.BUFFER))
    assert plan["sell_limit"] == pytest.approx(1030.0 * (1 + me.BUFFER))
    assert sig.stop == pytest.approx(plan["buy_stop"])
    assert sig.tp1 == pytest.approx(1023.0)
    assert "GHI CHÚ" in sig.reason and me.MACRO_SWEEP_TAG in sig.reason


def test_model_ignores_secondary_events_and_missing_5m():
    m = me.MacroSweepModel(lead_min=5)
    frames = _frames(T_EVENT - 6 * MIN)
    frames.pop("5m")
    assert m.evaluate("BTCUSDT", "1m", frames, now_ms=T_EVENT - 5 * MIN) is None
    ism = [e for e in me.all_events(kinds=(me.ISM_MFG,)) if e.date.startswith("2026-09")]
    assert ism and m.pending_event(ism[0].ts - 3 * MIN) is None   # primary-only by default
