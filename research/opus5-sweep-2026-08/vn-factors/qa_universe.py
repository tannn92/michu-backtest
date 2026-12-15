"""Universe composition + data-quality evidence cited in the write-up.

(a) how many pooled names actually die (survivorship control),
(b) the venue mix of the point-in-time universe (is "HOSE" an honest label?),
(c) implausible daily returns INSIDE the traded universe, and whether any factor
    actually held the affected names.

(c) exists because VN price limits (HOSE +-7 %, +-5 % pre-2013; HNX +-10 %; UPCOM +-15 %)
make daily moves bounded, so any adjusted return past ~+-20 % is a data error, an
unadjusted corporate action, or a post-suspension reopen. That is a free error detector
most markets do not give you.

Run: .venv/bin/python research/opus5-sweep-2026-08/vn-factors/qa_universe.py <scratch>
"""
from __future__ import annotations

import sys

import pandas as pd

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import vn_factors as vf                              # noqa: E402
from run_factors import Study, factor_legs           # noqa: E402


def main() -> None:
    scratch = sys.argv[1]
    st = Study(scratch)
    c, cal = st.p["close"], st.cal

    dead = [s for s in c.columns
            if c[s].last_valid_index() < cal[-1] - pd.Timedelta(days=30)]
    print(f"(a) pool = {c.shape[1]} VN equities; series that END early "
          f"(delisted/suspended/demoted) = {len(dead)} ({len(dead) / c.shape[1]:.0%})")

    uni = st.universe("M", vf.HIST_MOM)
    dates = sorted(uni)
    lst = (pd.read_csv(f"{scratch}/vnuni/_listing.csv")
           .drop_duplicates("symbol").set_index("symbol")["exchange"])
    mix = pd.Series([lst.get(s, "?") for d in dates for s in uni[d]])
    print(f"(b) venue mix over all {len(dates)} rebalances: "
          f"{(mix.value_counts(normalize=True) * 100).round(1).to_dict()}")
    last = pd.Series([lst.get(s, "?") for s in uni[dates[-1]]]).value_counts().to_dict()
    print(f"    current universe: {last}")

    r = st.p["ret"]
    pos = {d: i for i, d in enumerate(cal)}
    held = pd.DataFrame(False, index=cal, columns=c.columns)
    for j, d in enumerate(dates):
        a = pos[d] + 1
        b = pos[dates[j + 1]] + 1 if j + 1 < len(dates) else len(cal) - 1
        held.iloc[a:b, held.columns.get_indexer(uni[d])] = True
    print("(c) implausible returns while the name is IN the universe:")
    for thr in (0.20, 0.35, 0.50):
        m = (r.abs() > thr) & held
        syms = sorted(m.columns[m.any()])
        print(f"    |ret| > {thr:.0%}: {int(m.sum().sum())} stock-days, "
              f"{len(syms)} symbols {syms}")
    flagged = sorted(((r.abs() > 0.20) & held).pipe(lambda x: x.columns[x.any()]))
    for name in ("MOM", "REV", "LOWVOL"):
        _, longs, _ = factor_legs(st, name)
        hits = [(d.date(), s) for d, names in longs.items()
                for s in flagged if s in names]
        print(f"    {name:<7} rebalances whose long leg held a flagged name: {len(hits)}")


if __name__ == "__main__":
    main()
