"""Offline tests for hlbot.data.vn_index_weights: HOSE-Index PDF row parser on a saved
``pdftotext -layout`` sample (4 layouts) and the weight reconstruction on synthetic input."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from hlbot.data import vn_index_weights as w

FIX = Path(__file__).parent / "fixtures" / "vn_index_weights"


@pytest.fixture(scope="module")
def parsed():
    return w.parse_hose_index_text((FIX / "hose_index_layout_sample.txt").read_text())


def test_sections_and_counts(parsed):
    rows, meta = parsed
    counts = rows.groupby(["index", "section"]).size().to_dict()
    # VNDIAMOND: 3 rows (2023-10) + 3 rows (2025-01) of which ACB/CTG repeat -> deduped on (index, section, symbol)
    assert counts == {("VN30", "constituent"): 8, ("VN30", "reserve"): 5, ("VNDIAMOND", "constituent"): 4}
    assert meta["period"] == "2015-01"                     # first period printed
    assert "2026-04" in meta["periods"] and "2023-10" in meta["periods"] and "2025-01" in meta["periods"]
    # the sector-index duplicate row (Bộ chỉ số ngành) is skipped
    assert not ((rows["symbol"] == "ACB") & (rows["kllh_index"] == 2_701_948_224)).any()


def test_2015_layout_dots_and_comma_decimals(parsed):
    rows, _ = parsed
    vic = rows[(rows["symbol"] == "VIC") & (rows["section"] == "constituent")].iloc[0]
    assert vic["kllh_index"] == 1_454_555_098
    assert vic["free_float_pct"] == 35.0 and vic["cap_factor_pct"] == pytest.approx(83.33)
    res = rows[rows["section"] == "reserve"]
    assert list(res["symbol"]) == ["SJS", "DIG", "HT1", "EIB", "VHC"]
    assert res.iloc[3]["kllh_index"] == 1_229_432_904


def test_2026_v4_layout_bank_sector_cap(parsed):
    rows, _ = parsed
    acb = rows[(rows["symbol"] == "ACB") & (rows["index"] == "VN30")].iloc[0]
    assert acb["kllh_index"] == 5_136_656_599 and acb["free_float_pct"] == 85.0
    assert acb["cap_factor_pct"] == pytest.approx(43.42)     # GICS 40 % sector cap spread over banks
    dgc = rows[rows["symbol"] == "DGC"].iloc[0]
    assert dgc["cap_factor_pct"] == 100.0 and dgc["name"] == "CTCP Tập đoàn Hóa chất Đức Giang"


def test_vndiamond_four_and_five_pct_columns(parsed):
    rows, _ = parsed
    d = rows[rows["index"] == "VNDIAMOND"].set_index("symbol")
    # 2023-10 (4 columns): ff, FOL cap, liquidity cap, final cap
    assert d.loc["ACB", ["free_float_pct", "fol_cap_pct", "liq_cap_pct", "cap_factor_pct"]].tolist() == [90.0, 100.0, 50.0, 22.80]
    assert pd.isna(d.loc["ACB", "status_cap_pct"])
    # 2025-01 (5 columns): ff, FOL, liquidity, status, final  (BMP appears only in 2025)
    assert d.loc["BMP", ["free_float_pct", "fol_cap_pct", "liq_cap_pct", "status_cap_pct", "cap_factor_pct"]].tolist() == [45.0, 75.0, 100.0, 100.0, 100.0]


def test_num_parsing():
    assert w._num("1.454.555.098") == 1_454_555_098
    assert w._num("1,454,555,098") == 1_454_555_098
    assert w._num("83,33") == pytest.approx(83.33)
    assert w._num("43.42") == pytest.approx(43.42)
    assert w._num("100") == 100.0


def _synthetic():
    return pd.DataFrame({
        "symbol": ["AAA", "BBB", "CCC", "DDD"],
        "kllh_index": [1_000_000, 2_000_000, 500_000, 4_000_000],
        "free_float_pct": [50.0, 100.0, 80.0, 25.0],
        "cap_factor_pct": [100.0, 40.0, 100.0, 100.0],
        "fol_cap_pct": [None, None, None, None], "liq_cap_pct": [None, None, None, None],
    })


def test_reconstruct_weights_sums_to_one_and_respects_cap():
    rows = _synthetic()
    closes = {"AAA": 20_000.0, "BBB": 50_000.0, "CCC": 10_000.0, "DDD": 30_000.0}
    out = w.reconstruct_weights(rows, closes)
    assert out["weight"].sum() == pytest.approx(1.0)
    # BBB uncapped would be 100e9 / (10e9+100e9+4e9+30e9) = 69 %; the 40 % cap factor brings it down
    adj = {"AAA": 20_000 * 1e6 * .5, "BBB": 50_000 * 2e6 * 1.0 * .4, "CCC": 10_000 * 5e5 * .8, "DDD": 30_000 * 4e6 * .25}
    tot = sum(adj.values())
    for s, v in adj.items():
        assert out.set_index("symbol").loc[s, "weight"] == pytest.approx(v / tot)
    assert out["weight"].max() < 0.5
    s = w.sanity(out.assign(index="VN30"), "VN30")
    assert s["sum"] == pytest.approx(1.0) and s["n_priced"] == 4 and s["max_symbol"] == "BBB"


def test_reconstruct_weights_missing_price_is_nan_and_renormalised():
    rows = _synthetic()
    out = w.reconstruct_weights(rows, {"AAA": 20_000.0, "BBB": 50_000.0, "CCC": 10_000.0})
    assert pd.isna(out.set_index("symbol").loc["DDD", "weight"])
    assert out["weight"].dropna().sum() == pytest.approx(1.0)


def test_reconstruct_weights_dia_product_mode():
    rows = _synthetic()
    rows.loc[0, ["fol_cap_pct", "liq_cap_pct"]] = [50.0, 50.0]
    closes = {"AAA": 20_000.0, "BBB": 50_000.0, "CCC": 10_000.0, "DDD": 30_000.0}
    final = w.reconstruct_weights(rows, closes, dia_mode="final").set_index("symbol")["adj_cap"]
    prod = w.reconstruct_weights(rows, closes, dia_mode="product").set_index("symbol")["adj_cap"]
    assert prod["AAA"] == pytest.approx(final["AAA"] * 0.25) and prod["BBB"] == final["BBB"]


def test_prev_session_weekday_rule():
    import datetime as dt
    sessions = [dt.date(2025, 4, 24), dt.date(2025, 4, 25), dt.date(2025, 4, 28)]
    assert w.prev_session(dt.date(2025, 4, 28), sessions) == dt.date(2025, 4, 25)
    assert w.prev_session(dt.date(2025, 4, 26), sessions) == dt.date(2025, 4, 25)
    assert w.prev_session(dt.date(2025, 4, 21), sessions) == dt.date(2025, 4, 18)    # before the calendar: weekday rule


def test_parse_ssi_prices_raw_vs_adjusted():
    js = {"data": [{"symbol": "ACB", "tradingDate": "11/06/2021 00:00:00", "closePrice": "34650.0",
                    "closePriceAdjusted": "14001.2605643138"}]}
    df = w.parse_ssi_prices(js)
    assert df.loc[0, "close_raw"] == 34650.0 and df.loc[0, "close_adj"] == pytest.approx(14001.26, abs=0.01)
    assert df.loc[0, "date"] == pd.Timestamp("2021-06-11")
