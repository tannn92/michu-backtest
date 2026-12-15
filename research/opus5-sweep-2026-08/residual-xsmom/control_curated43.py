"""Positive control: same harness, CURATED michu-43 universe (data_store symbols).
If the 2026 raw-momentum crash reappears here but not on the PIT panel, the 'crash'
is a universe-curation artifact, mirroring the funding-carry campaign's finding."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from resid_xsmom import PERIODS, load_panel, run, stats  # noqa: E402

C, V = load_panel()
cur = sorted(os.listdir(os.path.join(os.path.dirname(__file__),
                                     "..", "..", "..", "data_store", "binance")))
cur = [c for c in cur if not c.startswith(".")]
cols = [c + "USDT" for c in cur if c + "USDT" in C.columns]
print(f"curated matched {len(cols)}/43 symbols")
Cc, Vc = C[cols], V[cols]
for m in ("raw", "res_ew"):
    for f, fn in ((1/3, "terc"), (1/5, "quin")):
        df = run(Cc, Vc, mode=m, top_n=len(cols), frac=f)
        line = f"curated43|{m}|{fn}".ljust(26)
        for pname, (a, b) in PERIODS.items():
            s = stats(df.loc[a:b, "r_net"])
            line += (f" | {pname}: SR {s['sr']:+5.2f} t {s['t']:+5.2f} "
                     f"ann {s['ann']*100:+6.1f}%")
        print(line)
        if m == "raw" and fn == "terc":
            d26 = df.loc["2026-01-01":"2026-08-25"]
            print(f"   2026 decomp: gross {d26['r_gross'].sum()*100:+.1f}% = "
                  f"factor {d26['fac_pnl'].sum()*100:+.1f}% + idio {d26['idio_pnl'].sum()*100:+.1f}%")
