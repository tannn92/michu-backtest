"""DESCRIPTIVE PRE-CHECK (chạy TRƯỚC khi đóng băng PREREG — F1 bắt buộc).

KHÔNG có look nào ở đây: không tính pnl, không Sharpe, không alpha. Chỉ mô tả universe:
 D1. 30 coin top-ADV của HL nằm ở rank ADV Binance nào? (quyết định tên giả thuyết: TIER vs CLIENTELE)
 D2. Kích thước/độ phủ các tier Binance (top-30 / top-50 / mid 31-150) theo thời gian.
 D3. no_spot × tier (Binance SPOT exchangeInfo, 1 request, cache scratch/).

Run: PYTHONPATH=. .venv/bin/python research/moderator-prereg-2026-08/descriptive.py
"""
from __future__ import annotations

import glob
import json
import os
import sys
import urllib.request

import numpy as np
import pandas as pd

sys.path.insert(0, "research/alpha-lab")
import alpha_lib as al  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SCR = os.path.join(HERE, "scratch")
HL_SCR = "research/hl-native-panel-2026-08/scratch/hl_klines_1d"
SPOT_FIRST = "research/opus5-sweep-2026-08/listing-drift/scratch/spot_first.json"
SPOT_CACHE = os.path.join(SCR, "binance_spot_exchangeinfo.json")


def load_hl_panel():
    fields = {f: {} for f in ("close", "qvol")}
    col = {"close": 4, "qvol": 6}
    for p in sorted(glob.glob(os.path.join(HL_SCR, "*.json"))):
        coin = os.path.basename(p)[:-5]
        rows = json.load(open(p))
        if len(rows) < 60:
            continue
        a = np.array(rows, dtype=float)
        idx = pd.to_datetime(a[:, 0], unit="ms")
        for f, c in col.items():
            fields[f][coin] = pd.Series(a[:, c], index=idx)
    return {f: pd.DataFrame(s).sort_index().asfreq("D") for f, s in fields.items()}


def adv_rank(close: pd.DataFrame, qvol: pd.DataFrame) -> pd.DataFrame:
    """Rank ADV30 PIT (shift-1) trong nhóm đủ 60d lịch sử return — y hệt alpha_lib."""
    ret = close.pct_change(fill_method=None)
    adv = qvol.rolling(30, min_periods=30).mean().shift(1)
    hist_ok = ret.notna().rolling(60).sum() >= 60
    return adv.where(hist_ok).rank(axis=1, ascending=False), ret


def fetch_spot_symbols() -> set[str]:
    if os.path.exists(SPOT_CACHE):
        d = json.load(open(SPOT_CACHE))
        print(f"  spot exchangeInfo: cache hit ({len(d['symbols'])} symbols)")
    else:
        url = "https://api.binance.com/api/v3/exchangeInfo?permissions=SPOT"
        req = urllib.request.Request(url, headers={"User-Agent": "michu-alpha-lab/1"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read().decode())
        d = {"symbols": [{"symbol": s["symbol"], "status": s["status"]}
                         for s in d["symbols"]]}
        json.dump(d, open(SPOT_CACHE, "w"))
        print(f"  spot exchangeInfo: FETCHED ({len(d['symbols'])} symbols) -> cache")
    return {s["symbol"] for s in d["symbols"]}


def main():
    print("=" * 78)
    print("D0. Panels")
    bn = al.load_panel(fields=("close", "qvol"))
    bclose, bqvol = bn["close"], bn["qvol"]
    brank, bret = adv_rank(bclose, bqvol)
    print(f"  Binance panel: {bclose.shape[1]} syms x {bclose.shape[0]} days "
          f"({bclose.index[0].date()} -> {bclose.index[-1].date()})")
    hl = load_hl_panel()
    hclose, hqvol = hl["close"], hl["qvol"]
    hrank, hret = adv_rank(hclose, hqvol)
    print(f"  HL panel:      {hclose.shape[1]} coins x {hclose.shape[0]} days "
          f"({hclose.index[0].date()} -> {hclose.index[-1].date()})")

    # ---------------------------------------------------------------- D1
    print("=" * 78)
    print("D1. HL top-30 ADV -> rank ADV Binance nao? (TIER vs CLIENTELE)")
    bsyms = set(bclose.columns)

    def to_bn(coin: str) -> str | None:
        for cand in (coin + "USDT",
                     ("1000" + coin[1:] + "USDT") if coin.startswith("k") else None,
                     ("1000000" + coin[1:] + "USDT") if coin.startswith("k") else None):
            if cand and cand in bsyms:
                return cand
        return None

    hmember = (hrank <= 30) & hret.notna()
    for lo, hi, tag in (("2023-05-01", "2099-01-01", "HL-full 2023-05+"),
                        ("2024-01-01", "2099-01-01", "2024+"),
                        ("2025-01-01", "2099-01-01", "2025+")):
        sub = hmember.loc[lo:hi]
        idx = sub.index.intersection(brank.index)
        sub = sub.loc[idx]
        ranks, n_nobn, n_tot = [], 0, 0
        for d, row in sub.iterrows():
            for coin in row.index[row.to_numpy()]:
                n_tot += 1
                b = to_bn(coin)
                r = brank.at[d, b] if (b is not None and d in brank.index) else np.nan
                if b is None or not np.isfinite(r):
                    n_nobn += 1
                else:
                    ranks.append(r)
        r = np.array(ranks)
        if len(r) == 0:
            print(f"  [{tag}] EMPTY")
            continue
        buckets = {"<=30": (r <= 30).mean(), "31-50": ((r > 30) & (r <= 50)).mean(),
                   "51-150": ((r > 50) & (r <= 150)).mean(), ">150": (r > 150).mean()}
        print(f"  [{tag}] n_member_days={n_tot}  no-Binance-rank={n_nobn} "
              f"({n_nobn / n_tot:.1%})")
        print(f"      rank Binance: p25={np.percentile(r, 25):.0f} "
              f"median={np.median(r):.0f} p75={np.percentile(r, 75):.0f} "
              f"p95={np.percentile(r, 95):.0f}")
        print("      buckets: " + "  ".join(f"{k}={v:.1%}" for k, v in buckets.items()))

    # ---------------------------------------------------------------- D2
    print("=" * 78)
    print("D2. Tier Binance: members/day + turnover cua thanh vien")
    tiers = {"top30": (brank <= 30), "top50": (brank <= 50),
             "mid31_150": (brank > 30) & (brank <= 150)}
    for name, m in tiers.items():
        mm = m & bret.notna()
        for lo, hi, tag in (("2021-01-01", "2023-12-31", "TRAIN"),
                            ("2024-01-01", "2099-01-01", "TEST")):
            s = mm.loc[lo:hi].sum(axis=1)
            s = s[s > 0]
            print(f"  {name:10s} {tag}: members/day mean={s.mean():.1f} "
                  f"min={s.min():.0f}  days={len(s)}")
        # ADV level of the tier (median across member-days), 2024+
        advv = (bqvol.rolling(30, min_periods=30).mean().shift(1)).where(mm)
        v = advv.loc["2024-01-01":].stack()
        print(f"  {name:10s} ADV30 (USDT, 2024+): p10={v.quantile(.1):,.0f} "
              f"median={v.median():,.0f} p90={v.quantile(.9):,.0f}")

    # ---------------------------------------------------------------- D3
    print("=" * 78)
    print("D3. no_spot x tier")
    spot = fetch_spot_symbols()
    first = json.load(open(SPOT_FIRST))
    no_spot_live = {s for s in bclose.columns if s not in spot}
    no_spot_file = {s for s, v in first.items() if v is None and s in bclose.columns}
    inter = no_spot_live & no_spot_file
    print(f"  exchangeInfo: {len(bclose.columns)} perp -> no_spot={len(no_spot_live)} "
          f"({len(no_spot_live) / len(bclose.columns):.1%})")
    print(f"  spot_first.json: no_spot={len(no_spot_file)}  | agreement "
          f"|A^B|/|AuB| = {len(inter)}/{len(no_spot_live | no_spot_file)} = "
          f"{len(inter) / max(len(no_spot_live | no_spot_file), 1):.1%}")
    only_live = sorted(no_spot_live - no_spot_file)[:12]
    only_file = sorted(no_spot_file - no_spot_live)[:12]
    print(f"  chi exchangeInfo coi la no_spot (spot delisted?): n={len(no_spot_live - no_spot_file)} {only_live}")
    print(f"  chi spot_first coi la no_spot (spot listed sau?): n={len(no_spot_file - no_spot_live)} {only_file}")
    ns = pd.Series({s: (s in no_spot_live) for s in bclose.columns})
    for name, m in tiers.items():
        mm = (m & bret.notna()).loc["2021-01-01":]
        tot = mm.sum().sum()
        nsd = mm.loc[:, ns[mm.columns].to_numpy()].sum().sum()
        uniq = int((mm.sum() > 0).sum())
        uniq_ns = int(((mm.sum() > 0) & ns[mm.columns]).sum())
        print(f"  {name:10s}: member-days no_spot = {nsd}/{tot} ({nsd / tot:.1%}) | "
              f"coin duy nhat tung la member = {uniq} (no_spot {uniq_ns})")

    print("=" * 78)
    print("DONE descriptive.")


if __name__ == "__main__":
    main()
