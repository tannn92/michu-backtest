# New-listing drift/decay — VERDICT: KILL as a strategy, PASS as a phenomenon

*Opus5 subagent 2026-08-26 (PM saved the report — subagent file-write guardrail).
Pre-reg: `PREREG.md` (frozen before any return computed). Evidence: fetch/build/event/
placebo/strategy scripts + `out/*.json`, `out/*.png`, `scratch/` (684 symbol kline files).
Sample: **677 survivorship-free Binance USD-M perp listings 2019-09→2026-08** (S3 archive
enumeration incl. 146 delisted-in-sample events kept and force-closed).*

## Split verdict

| Layer | Verdict | Why |
|---|---|---|
| Event study (post-listing decay exists?) | **PASS** | Listing-SPECIFIC excess −14.9% [−19.3,−11.4] vs calendar-matched controls, p=0.0002, sign-stable across all 4 cohorts incl. held-out 2026 |
| Pre-registered strategy (shortable?) | **KILL** | Book: TRAIN −83.7% (SR +0.04), TEST −28.4% (SR −0.50), maxDD −97.5%; criteria 3+4 failed |

**The owner-style intuition "new listings decay" is TRUE — and still not tradeable.**

## The load-bearing numbers

- Median abnormal return vs BTC, d7→d45 short window: **−24.5%** (p<0.001, 76.9% of
  events negative); decay starts day 1 (no momentum continuation, W4 d1→d7 = −8.5%).
- **Decisive placebo control** (25,401 matched draws of seasoned coins over identical
  calendar windows): ~43% of the headline decay is generic alt bleed; **−14.9% is
  genuinely listing-specific**, similar in all four cohorts (2026 OOS: −14.6%).
- **Age profile** (reusable): relative bleed −173 bps/day at age 1-7 → −24 bps/day
  permanent mature-alt floor; listing excess decays out by ~day 120. Effect STRONGEST in
  the most liquid names (>$250M/day: −35.9%) — not an illiquidity artifact.
- **Funding is NOT the killer** (the brief's expected killer): median listing PAID the
  short +0.9–2.7%/window 2019-2025. Warning: 2026 mean flipped to −6.35% (crowding).
- **The killer is the right tail**: COAIUSDT (listed 2025-09-25) squeezed **60x** from
  the day-7 entry on $3.3B/day real volume; one +521% day = −52% of book equity at 1/10
  weight; unmanaged variant is ruined outright 2025-10-14. 77% win rate with unbounded
  loss tail = pennies before a steamroller, and the steamroller arrived in-sample.
- Post-hoc −50% stop turns the book positive (train +246%, test +8.7%) — **flagged
  post-hoc, not counted**: new forking path, still −70.6% maxDD, stop assumes fills on
  assets that gap 80% overnight, test n=44.

## Process quality notes

- Survivorship handled properly (delisted kept); truncation-vs-censoring bug caught and
  fixed; day-0 validated vs Binance onboardDate (96.9% within ±1d); ~90 disclosed looks,
  event-study conclusion needed no search (43/43 grid cells significant).

## Caveats the agent flagged (QA)

- 100% Binance USD-M; untested on HL (only 9 HL symbols stored). Fresh-TGE vs re-listing
  cut incomplete (fetch interrupted 326/501); re-listing detection blind (fapi serves
  only current era); alt-hedge funding proxied by BTC funding. `matplotlib` was
  pip-installed into the shared .venv (additive only).

## Recommendation

**Do not build the short.** The reusable asset is **coin age as a LONG-side filter/tilt**
(avoid/underweight coins younger than ~120 days — bounded tail, monotone, survivorship-
free). Relevant only if michu ever runs an alt long basket; noted for the ensemble
pre-reg as a potential filter component, not a standalone signal.
