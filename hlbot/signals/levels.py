"""Structure levels — swing pivots, previous day/week extremes, round numbers, session open.

The owner's rule: *TP should sit near resistance and SL near support; a fixed ATR ratio is
arbitrary.* So SL/TP are chosen from a ``LevelSet`` built on the signal interval AND the
higher intervals (1h → 4h → 1d); ATR is only a BUFFER (SL sits a bit beyond the zone) and a
FALLBACK (``--levels atr`` / ``--allow-atr-fallback``). Levels are clustered into zones
(``cluster_atr`` × ATR wide) so a swing low that coincides with a round number is one zone
with both tags — the message names the origin of every level.

Pure functions on pandas OHLCV frames; no network, no state.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import math
from dataclasses import asdict, dataclass, field

import pandas as pd

from hlbot.data.binance_loader import INTERVAL_MS

LONG, SHORT = "LONG", "SHORT"
DAY_MS = 86_400_000
WEEK_MS = 7 * DAY_MS
EPOCH_MONDAY_OFFSET = 3 * DAY_MS   # 1970-01-01 was a Thursday → Monday 00:00 = ts − 3 days

KIND_SWING_HIGH, KIND_SWING_LOW = "swing_high", "swing_low"
KIND_PDH, KIND_PDL, KIND_PDC, KIND_PWH, KIND_PWL = "pdh", "pdl", "pdc", "pwh", "pwl"
KIND_ROUND, KIND_SESSION_OPEN = "round", "session_open"
KIND_SETUP_HIGH, KIND_SETUP_LOW = "setup_high", "setup_low"

# rejection reasons (also the ledger ``reject`` record's ``reason``)
REJ_NO_SUPPORT, REJ_TOO_TIGHT, REJ_TOO_FAR, REJ_NO_TP, REJ_LOW_RR = (
    "no_support", "too_tight", "too_far", "no_tp", "low_rr")
REJECT_REASONS = (REJ_LOW_RR, REJ_TOO_TIGHT, REJ_TOO_FAR, REJ_NO_TP, REJ_NO_SUPPORT)
REJECT_VI = {REJ_LOW_RR: "R:R thấp", REJ_TOO_TIGHT: "SL quá sát", REJ_TOO_FAR: "SL quá xa",
             REJ_NO_TP: "không có TP", REJ_NO_SUPPORT: "không có hỗ trợ/kháng cự"}


class Rejected(Exception):
    """A setup that structure rules refuse. ``reason`` is one of ``REJECT_REASONS``."""

    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(f"{reason}: {detail}")
        self.reason = reason
        self.detail = detail


@dataclass(frozen=True)
class LevelConfig:
    """Everything that decides SL/TP. ``to_dict`` is what the ledger persists as ``params``."""

    mode: str = "structure"            # structure | atr
    sl_buffer_atr: float = 0.35        # SL sits this far beyond the support/resistance zone
    min_rr: float = 1.5                # reject when (TP1 − entry)/(entry − SL) < min_rr
    sl_min_atr: float = 1.0            # SL must sit ≥ this many ATR away: walk to the next support/resistance zone until it does (else too_tight)
    sl_max_atr: float = 4.0            # SL farther than this → structure too far (too_far)
    tp_min_atr: float = 0.5            # TP1 zone must be at least this far from entry
    tp_max_atr: float = 6.0            # no resistance within this → TP undefined (no_tp)
    cluster_atr: float = 0.25          # levels closer than this are one zone
    pivot_k_signal: int = 3            # fractal half-width on the signal interval
    pivot_k_higher: int = 2            # … on higher intervals
    n_pivots: int = 20                 # most recent pivots kept per interval
    session_open: bool = True          # 00:00 UTC open as a minor level
    allow_atr_fallback: bool = False   # too_far / no_support → ATR stop instead of reject
    sl_atr: float = 1.5                # atr mode (and fallback): stop = entry ∓ sl_atr×ATR
    tp_r: tuple[float, float] = (1.0, 2.0)   # atr mode: TP1/TP2 in R

    def to_dict(self) -> dict:
        d = asdict(self)
        d["tp_r"] = list(self.tp_r)
        return d

    @classmethod
    def from_dict(cls, d: dict) -> LevelConfig:
        known = {k: d[k] for k in cls.__dataclass_fields__ if k in d}
        if "tp_r" in known:
            known["tp_r"] = tuple(float(x) for x in known["tp_r"])
        return cls(**known)


def config_version(params: dict) -> str:
    """Stable id of a parameter regime: ``<mode>-<sha1[:8]>`` over the sorted param dict.
    Scorecards group by it — ATR-era rows and structure-era rows never share a table."""
    canon = json.dumps(params, sort_keys=True, default=str)
    return f"{params.get('mode', 'x')}-{hashlib.sha1(canon.encode()).hexdigest()[:8]}"


# ---------------------------------------------------------------------------- levels

@dataclass(frozen=True)
class Level:
    price: float
    kind: str
    interval: str | None = None     # origin interval for swings / setup extremes
    ts: int | None = None           # origin bar open (ms UTC) for swings / day / week start

    def label(self) -> str:
        """Vietnamese origin label, e.g. ``đáy 1h 07/09 02:00 UTC``."""
        if self.kind in (KIND_SWING_HIGH, KIND_SWING_LOW):
            word = "đỉnh" if self.kind == KIND_SWING_HIGH else "đáy"
            when = _when(self.ts, self.interval)
            return f"{word} {self.interval} {when}".rstrip()
        if self.kind in (KIND_SETUP_HIGH, KIND_SETUP_LOW):
            word = "đỉnh" if self.kind == KIND_SETUP_HIGH else "đáy"
            return f"{word} setup {self.interval} {_when(self.ts, self.interval)}".rstrip()
        return {KIND_PDH: "high ngày hôm trước", KIND_PDL: "low ngày hôm trước",
                KIND_PDC: "close ngày hôm trước", KIND_PWH: "high tuần trước",
                KIND_PWL: "low tuần trước", KIND_SESSION_OPEN: "mở phiên 00:00 UTC",
                KIND_ROUND: f"số tròn {fmt_level(self.price)}"}.get(self.kind, self.kind)


def _when(ts: int | None, interval: str | None) -> str:
    if ts is None:
        return ""
    d = _dt.datetime.fromtimestamp(ts / 1000, tz=_dt.timezone.utc)
    if interval and INTERVAL_MS.get(interval, 0) >= DAY_MS:
        return d.strftime("%d/%m")
    return d.strftime("%d/%m %H:%M UTC")


def fmt_level(x: float) -> str:
    """Round-number label without trailing zeros: 80000 / 79500 / 0.05 / 2.85."""
    s = f"{x:.10g}"
    return s if "e" not in s else f"{x:.8f}".rstrip("0").rstrip(".")


@dataclass
class Zone:
    lo: float
    hi: float
    levels: list[Level] = field(default_factory=list)

    @property
    def mid(self) -> float:
        return 0.5 * (self.lo + self.hi)

    @property
    def kinds(self) -> set[str]:
        return {lv.kind for lv in self.levels}

    def contains_kind(self, kind: str) -> bool:
        return kind in self.kinds

    def label(self, max_parts: int = 3) -> str:
        """Origins joined by ``+`` (most specific first: swings/setup, then day/week, round)."""
        order = {KIND_SETUP_LOW: 0, KIND_SETUP_HIGH: 0, KIND_SWING_LOW: 1, KIND_SWING_HIGH: 1,
                 KIND_PDH: 2, KIND_PDL: 2, KIND_PDC: 2, KIND_PWH: 2, KIND_PWL: 2,
                 KIND_SESSION_OPEN: 3, KIND_ROUND: 4}
        seen, parts = set(), []
        for lv in sorted(self.levels, key=lambda v: (order.get(v.kind, 9), -(v.ts or 0))):
            lab = lv.label()
            if lab not in seen:
                seen.add(lab)
                parts.append(lab)
        extra = len(parts) - max_parts
        return " + ".join(parts[:max_parts]) + (f" (+{extra})" if extra > 0 else "")


# ---------------------------------------------------------------------------- detectors

def fractal_pivots(df: pd.DataFrame, k: int, *, interval: str | None = None,
                   n_recent: int | None = None) -> list[Level]:
    """Confirmed fractal pivots: bar ``i`` is a swing high when ``high[i]`` is the strict max
    of ``high[i-k .. i+k]`` (ties resolved in favour of the earlier bar for the left side, the
    later bar must be strictly lower), mirrored for lows. Needs ``k`` closed bars after the
    pivot, so the last ``k`` bars can never be pivots (no look-ahead). Most recent
    ``n_recent`` of each kind."""
    n = len(df)
    if n < 2 * k + 1:
        return []
    highs = df["high"].to_numpy(dtype=float)
    lows = df["low"].to_numpy(dtype=float)
    tss = df["ts"].to_numpy(dtype="int64")
    ph: list[Level] = []
    pl: list[Level] = []
    for i in range(k, n - k):
        h, lo = highs[i], lows[i]
        if all(highs[j] < h for j in range(i + 1, i + k + 1)) and \
                all(highs[j] <= h for j in range(i - k, i)):
            ph.append(Level(float(h), KIND_SWING_HIGH, interval, int(tss[i])))
        if all(lows[j] > lo for j in range(i + 1, i + k + 1)) and \
                all(lows[j] >= lo for j in range(i - k, i)):
            pl.append(Level(float(lo), KIND_SWING_LOW, interval, int(tss[i])))
    if n_recent is not None:
        ph, pl = ph[-n_recent:], pl[-n_recent:]
    return ph + pl


def _range_extremes(frames: list[tuple[str, pd.DataFrame]], start_ms: int, end_ms: int
                    ) -> tuple[float, float, float] | None:
    """(high, low, last close) over ``[start_ms, end_ms)`` from the finest frame that covers
    the whole range (first bar ≤ start, bars up to end). None if nothing covers it."""
    for _iv, df in frames:
        if df is None or df.empty:
            continue
        ts = df["ts"]
        if int(ts.iloc[0]) > start_ms:
            continue
        sel = df[(ts >= start_ms) & (ts < end_ms)]
        if sel.empty:
            continue
        return float(sel["high"].max()), float(sel["low"].min()), float(sel["close"].iloc[-1])
    return None


def day_start(ts_ms: int) -> int:
    return (ts_ms // DAY_MS) * DAY_MS


def week_start(ts_ms: int) -> int:
    """Monday 00:00 UTC of the ISO week containing ``ts_ms``."""
    return ((ts_ms + EPOCH_MONDAY_OFFSET) // WEEK_MS) * WEEK_MS - EPOCH_MONDAY_OFFSET


def calendar_levels(frames: list[tuple[str, pd.DataFrame]], bar_ts: int, *,
                    session_open: bool = True) -> list[Level]:
    """Previous UTC day high/low/close, previous ISO week high/low, today's 00:00 open.
    ``frames`` = [(interval, df)] sorted finest first; ``bar_ts`` = signal bar open time."""
    out: list[Level] = []
    d0 = day_start(bar_ts)
    prev_day = _range_extremes(frames, d0 - DAY_MS, d0)
    if prev_day:
        h, lo, c = prev_day
        out += [Level(h, KIND_PDH, ts=d0 - DAY_MS), Level(lo, KIND_PDL, ts=d0 - DAY_MS),
                Level(c, KIND_PDC, ts=d0 - DAY_MS)]
    w0 = week_start(bar_ts)
    prev_week = _range_extremes(frames, w0 - WEEK_MS, w0)
    if prev_week:
        h, lo, _ = prev_week
        out += [Level(h, KIND_PWH, ts=w0 - WEEK_MS), Level(lo, KIND_PWL, ts=w0 - WEEK_MS)]
    if session_open:
        for _iv, df in frames:
            if df is None or df.empty:
                continue
            sel = df[(df["ts"] >= d0) & (df["ts"] <= bar_ts)]
            if not sel.empty and int(sel["ts"].iloc[0]) == d0:
                out.append(Level(float(sel["open"].iloc[0]), KIND_SESSION_OPEN, ts=d0))
                break
    return out


def round_step(price: float) -> tuple[float, float]:
    """(minor, major) round-number steps from price magnitude: BTC ~80 000 → 500/1000,
    ETH ~4 000 → 50/100, SOL ~200 → 5/10, XRP ~2.8 → 0.05/0.1."""
    if not (price > 0) or not math.isfinite(price):
        raise ValueError("price must be positive finite")
    major = 10.0 ** (math.floor(math.log10(price)) - 1)
    return major / 2.0, major


def round_levels(price: float, lo: float, hi: float) -> list[Level]:
    """Every minor-step round number inside ``[lo, hi]`` (major ones are a subset)."""
    minor, _major = round_step(price)
    if hi < lo:
        lo, hi = hi, lo
    k0 = math.ceil(lo / minor - 1e-9)
    k1 = math.floor(hi / minor + 1e-9)
    out = []
    for k in range(k0, k1 + 1):
        v = round(k * minor, 10)
        out.append(Level(float(v), KIND_ROUND))
    return out


def setup_extreme(df: pd.DataFrame, bars: int, side: str, interval: str | None = None
                  ) -> Level:
    """The extreme of the last ``bars`` bars that defines a mean-reversion setup: the low for a
    LONG (what the stop must sit below), the high for a SHORT."""
    tail = df.tail(max(1, bars))
    if side == LONG:
        i = int(tail["low"].to_numpy().argmin())
        return Level(float(tail["low"].iloc[i]), KIND_SETUP_LOW, interval, int(tail["ts"].iloc[i]))
    i = int(tail["high"].to_numpy().argmax())
    return Level(float(tail["high"].iloc[i]), KIND_SETUP_HIGH, interval, int(tail["ts"].iloc[i]))


# ---------------------------------------------------------------------------- clustering

def cluster(levels: list[Level], width: float) -> list[Zone]:
    """Greedy gap clustering on sorted prices: consecutive levels closer than ``width`` join
    one zone (tags kept). Returns zones sorted by price."""
    if not levels:
        return []
    ordered = sorted(levels, key=lambda lv: lv.price)
    zones: list[Zone] = []
    cur = Zone(ordered[0].price, ordered[0].price, [ordered[0]])
    for lv in ordered[1:]:
        if lv.price - cur.hi <= width:
            cur.hi = lv.price
            cur.levels.append(lv)
        else:
            zones.append(cur)
            cur = Zone(lv.price, lv.price, [lv])
    zones.append(cur)
    return zones


class LevelSet:
    """Zones sorted by price with support/resistance queries relative to a price."""

    def __init__(self, zones: list[Zone]) -> None:
        self.zones = sorted(zones, key=lambda z: z.lo)

    def __len__(self) -> int:
        return len(self.zones)

    def nearest_support(self, price: float) -> Zone | None:
        """Zone with the highest lower edge strictly below ``price`` (a zone the price sits in
        counts — its lower edge is the support)."""
        below = [z for z in self.zones if z.lo < price]
        return max(below, key=lambda z: z.lo) if below else None

    def nearest_resistance(self, price: float) -> Zone | None:
        above = [z for z in self.zones if z.hi > price]
        return min(above, key=lambda z: z.hi) if above else None

    def supports_below(self, price: float) -> list[Zone]:
        """Zones entirely below ``price``, nearest first."""
        return sorted((z for z in self.zones if z.hi < price), key=lambda z: -z.hi)

    def resistances_above(self, price: float) -> list[Zone]:
        """Zones entirely above ``price``, nearest first."""
        return sorted((z for z in self.zones if z.lo > price), key=lambda z: z.lo)

    def levels_between(self, a: float, b: float) -> list[Zone]:
        lo, hi = (a, b) if a <= b else (b, a)
        return [z for z in self.zones if z.hi > lo and z.lo < hi]

    def zone_of(self, level: Level) -> Zone | None:
        for z in self.zones:
            if level in z.levels:
                return z
        return None


def higher_intervals(signal_interval: str, available) -> list[str]:
    step = INTERVAL_MS[signal_interval]
    return sorted((i for i in available if i in INTERVAL_MS and INTERVAL_MS[i] > step),
                  key=lambda i: INTERVAL_MS[i])


def build_levels(frames: dict[str, pd.DataFrame], interval: str, atr_v: float, *,
                 cfg: LevelConfig, setup: Level | None = None) -> LevelSet:
    """Collect swings (signal TF k=3, higher TFs k=2, last N each), calendar levels, round
    numbers within ``tp_max_atr`` × ATR of the last close, the optional setup extreme; then
    cluster into zones ``cluster_atr`` × ATR wide."""
    df = frames[interval]
    price = float(df["close"].iloc[-1])
    bar_ts = int(df["ts"].iloc[-1])
    levels: list[Level] = fractal_pivots(df, cfg.pivot_k_signal, interval=interval,
                                         n_recent=cfg.n_pivots)
    ordered = [(interval, df)]
    for hi_iv in higher_intervals(interval, frames):
        hdf = frames.get(hi_iv)
        if hdf is None or hdf.empty:
            continue
        # only bars that had closed before this signal bar closed (replay ordering guard)
        hdf = hdf[hdf["ts"] + INTERVAL_MS[hi_iv] <= bar_ts + INTERVAL_MS[interval]]
        if hdf.empty:
            continue
        levels += fractal_pivots(hdf, cfg.pivot_k_higher, interval=hi_iv, n_recent=cfg.n_pivots)
        ordered.append((hi_iv, hdf))
    levels += calendar_levels(ordered, bar_ts, session_open=cfg.session_open)
    span = cfg.tp_max_atr * atr_v
    levels += round_levels(price, price - span, price + span)
    if setup is not None:
        levels.append(setup)
    return LevelSet(cluster(levels, cfg.cluster_atr * atr_v))


# ---------------------------------------------------------------------------- SL/TP choice

def atr_levels(entry: float, side: str, atr_v: float, *, sl_atr: float = 1.5,
               tp_r: tuple[float, float] = (1.0, 2.0)) -> dict:
    """ATR stop + R-multiple targets (the ``--levels atr`` baseline). Raises on bad input."""
    if not (entry > 0) or not (atr_v > 0) or not math.isfinite(atr_v):
        raise ValueError("entry and atr must be positive finite")
    r = sl_atr * atr_v
    sgn = 1.0 if side == LONG else -1.0
    stop = entry - sgn * r
    tp1 = entry + sgn * tp_r[0] * r
    tp2 = entry + sgn * tp_r[1] * r
    return {"stop": stop, "tp1": tp1, "tp2": tp2, "r_price": r,
            "r_pct": r / entry * 100.0, "stop_pct": (stop / entry - 1.0) * 100.0,
            "sl_origin": f"ATR: entry {'−' if side == LONG else '+'} {sl_atr:g}×ATR",
            "tp1_origin": f"{tp_r[0]:g}R", "tp2_origin": f"{tp_r[1]:g}R",
            "rr1": float(tp_r[0]), "rr2": float(tp_r[1]), "mode": "atr"}


def structure_levels(entry: float, side: str, atr_v: float, levels: LevelSet, *,
                     cfg: LevelConfig, setup: Level | None = None) -> dict:
    """SL/TP from structure (see module doc). Raises ``Rejected`` per the filters:

    LONG: SL = (setup-low zone for mean-reversion, else nearest support zone below entry).lo
    − ``sl_buffer_atr``×ATR; TP1 = lower edge of the nearest resistance zone at least
    ``tp_min_atr``×ATR above entry; TP2 = the next zone above (or entry + 2×(entry−SL) when
    none within ``tp_max_atr``×ATR). SHORT mirrored.
    """
    if not (entry > 0) or not (atr_v > 0) or not math.isfinite(atr_v):
        raise ValueError("entry and atr must be positive finite")
    is_long = side == LONG
    sgn = 1.0 if is_long else -1.0
    buf = cfg.sl_buffer_atr * atr_v

    # --- stop -------------------------------------------------------------------------
    anchor: Zone | None = None
    if setup is not None:
        anchor = levels.zone_of(setup)
    if anchor is None:
        anchor = levels.nearest_support(entry) if is_long else levels.nearest_resistance(entry)
    fallback = False
    if anchor is None:
        if not cfg.allow_atr_fallback:
            raise Rejected(REJ_NO_SUPPORT, "không có hỗ trợ dưới entry" if is_long
                           else "không có kháng cự trên entry")
        fallback = True
        stop = entry - sgn * cfg.sl_atr * atr_v
        r = cfg.sl_atr * atr_v
        sl_origin = f"ATR fallback (không có cấu trúc): entry ∓ {cfg.sl_atr:g}×ATR"
    else:
        # Walk outward from the setup anchor through the next support (long) / resistance
        # (short) zones until the stop sits at least ``sl_min_atr`` ATR away from entry —
        # a stop inside one candle's noise is not a structural stop, it is a coin flip.
        further = levels.supports_below(entry) if is_long else levels.resistances_above(entry)
        chain = [anchor] + [z for z in further if z is not anchor]
        chosen = None
        for z in chain:
            cand = (z.lo - buf) if is_long else (z.hi + buf)
            dist = sgn * (entry - cand)
            if dist >= cfg.sl_min_atr * atr_v:
                chosen = (z, cand, dist)
                break
        if chosen is None:
            z, cand, dist = chain[-1], None, 0.0
            last = (z.lo - buf) if is_long else (z.hi + buf)
            raise Rejected(REJ_TOO_TIGHT, f"mọi hỗ trợ/kháng cự đều < {cfg.sl_min_atr:g} ATR "
                                          f"(xa nhất {sgn * (entry - last) / atr_v:.2f} ATR: {z.label()})")
        z, stop, r = chosen
        skipped = chain.index(z)
        sl_origin = (f"{'dưới' if is_long else 'trên'} {z.label()} "
                     f"(đệm {cfg.sl_buffer_atr:g} ATR"
                     + (f"; bỏ qua {skipped} mức gần hơn < {cfg.sl_min_atr:g} ATR" if skipped else "") + ")")
        anchor = z
    if r > cfg.sl_max_atr * atr_v and not fallback:
        if not cfg.allow_atr_fallback:
            raise Rejected(REJ_TOO_FAR, f"SL cách {r / atr_v:.2f} ATR > {cfg.sl_max_atr:g} ATR "
                                        f"({sl_origin})")
        fallback = True
        stop = entry - sgn * cfg.sl_atr * atr_v
        r = cfg.sl_atr * atr_v
        sl_origin = (f"ATR fallback (cấu trúc quá xa: {anchor.label()}): "
                     f"entry ∓ {cfg.sl_atr:g}×ATR")

    # --- targets ----------------------------------------------------------------------
    min_tp = entry + sgn * cfg.tp_min_atr * atr_v
    max_tp = entry + sgn * cfg.tp_max_atr * atr_v
    cands = levels.resistances_above(entry) if is_long else levels.supports_below(entry)
    edge = (lambda z: z.lo) if is_long else (lambda z: z.hi)
    ok = [z for z in cands if sgn * (edge(z) - min_tp) >= 0 and sgn * (max_tp - edge(z)) >= 0]
    if not ok:
        raise Rejected(REJ_NO_TP, f"không có {'kháng cự' if is_long else 'hỗ trợ'} trong "
                                  f"{cfg.tp_max_atr:g} ATR")
    # TP1 = the FIRST opposing zone that pays at least ``min_rr`` (zones on majors sit ~0.5 ATR
    # apart, so the nearest one is usually inside the risk; skipping it is still "at resistance").
    i1 = next((i for i, z in enumerate(ok) if sgn * (edge(z) - entry) / r >= cfg.min_rr), None)
    if i1 is None:
        z0 = ok[-1]
        rr0 = sgn * (edge(z0) - entry) / r
        raise Rejected(REJ_LOW_RR, f"R:R TP1 {rr0:.2f} < {cfg.min_rr:g} ở mức xa nhất trong "
                                   f"{cfg.tp_max_atr:g} ATR ({z0.label()})")
    z1 = ok[i1]
    tp1 = edge(z1)
    tp1_origin = z1.label() + (f" (bỏ qua {i1} mức gần hơn < {cfg.min_rr:g}R)" if i1 else "")
    rr1 = sgn * (tp1 - entry) / r
    if len(ok) > i1 + 1:
        z2 = ok[i1 + 1]
        tp2 = edge(z2)
        tp2_origin = z2.label()
    else:
        tp2 = entry + sgn * 2.0 * r
        tp2_origin = f"2R (không có {'kháng cự' if is_long else 'hỗ trợ'} kế tiếp trong " \
                     f"{cfg.tp_max_atr:g} ATR)"
    rr2 = sgn * (tp2 - entry) / r
    return {"stop": float(stop), "tp1": float(tp1), "tp2": float(tp2), "r_price": float(r),
            "r_pct": r / entry * 100.0, "stop_pct": (stop / entry - 1.0) * 100.0,
            "sl_origin": sl_origin, "tp1_origin": tp1_origin, "tp2_origin": tp2_origin,
            "rr1": float(rr1), "rr2": float(rr2),
            "mode": "structure" + ("+atr_fallback" if fallback else "")}


def choose_levels(entry: float, side: str, atr_v: float, *, cfg: LevelConfig,
                  frames: dict[str, pd.DataFrame] | None = None, interval: str | None = None,
                  setup: Level | None = None, level_set: LevelSet | None = None) -> dict:
    """Dispatch on ``cfg.mode``: ``atr`` → ``atr_levels``; ``structure`` → build the level set
    (unless given) and run ``structure_levels``. Raises ``Rejected`` in structure mode."""
    if cfg.mode == "atr":
        return atr_levels(entry, side, atr_v, sl_atr=cfg.sl_atr, tp_r=cfg.tp_r)
    if level_set is None:
        if frames is None or interval is None:
            raise ValueError("structure mode needs frames + interval")
        level_set = build_levels(frames, interval, atr_v, cfg=cfg, setup=setup)
    return structure_levels(entry, side, atr_v, level_set, cfg=cfg, setup=setup)
