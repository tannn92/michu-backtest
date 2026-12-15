"""Offline tests for hlbot.data.vn_etf_flow (parsers on saved samples, units consistency, PIT helper).

Fixtures in tests/fixtures/vn_etf_flow/ are trimmed copies of the 2026-09-04 probe samples
(research/vn-etf-flow-probe-2026-09/scratch). No network, no async.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import pytest

from hlbot.data import vn_etf_flow as m

FIX = Path(__file__).parent / "fixtures" / "vn_etf_flow"


def _read(name: str) -> str:
    return (FIX / name).read_text()


# --------------------------------------------------------------------------- VSDC notice parser
def test_parse_vsdc_notice_2015_style():
    d = m.parse_vsdc_notice(_read("vsdc_notice_2015_E1VFVN30_18.html"), url="u")
    assert d["seq"] == 18
    assert d["published"] == "28/09/2015 - 17:00:41"
    assert (d["units_created"], d["units_redeemed"], d["units_outstanding"]) == (1_300_000, 0, 37_700_000)
    assert d["effective_date"] == ""          # blank before ~2016
    assert d["kind"] == "swap" and d["parse_ok"]


def test_parse_vsdc_notice_2024_style():
    d = m.parse_vsdc_notice(_read("vsdc_notice_2024_E1VFVN30_1350.html"))
    assert d["seq"] == 1350
    assert d["published"] == "24/07/2024 - 08:25:38"
    assert (d["units_created"], d["units_redeemed"], d["units_outstanding"]) == (100_000, 200_000, 329_100_000)
    assert d["effective_date"] == "23/07/2024"   # swap date T, posted T+1 morning


def test_parse_vsdc_notice_2026_style():
    d = m.parse_vsdc_notice(_read("vsdc_notice_2026_E1VFVN30_1665.html"))
    assert d["seq"] == 1665
    assert d["published"] == "03/09/2026 - 16:48:57"
    assert (d["units_created"], d["units_redeemed"], d["units_outstanding"]) == (100_000, 200_000, 172_400_000)
    assert d["effective_date"] == "03/09/2026"
    assert d["kind"] == "swap" and d["parse_ok"]


def test_parse_vsdc_notice_garbage_is_not_ok():
    d = m.parse_vsdc_notice("<html><body><p>nothing here</p></body></html>")
    assert d["parse_ok"] is False and d["seq"] is None and d["units_outstanding"] is None


def test_notice_to_row_and_frame_types():
    d = m.parse_vsdc_notice(_read("vsdc_notice_2026_E1VFVN30_1665.html"), url="https://vsdc.vn/vi/ad/199816")
    row = m.notice_to_row(d, symbol="E1VFVN30", notice_id=199816)
    assert row["published_ts"] == pd.Timestamp("2026-09-03 09:48:57", tz="UTC")   # 16:48:57 VN = 09:48:57 UTC
    assert row["effective_date"] == pd.Timestamp("2026-09-03")
    df = m.vsdc_frame([row, row])                                                  # dedupe by notice_id
    assert len(df) == 1 and list(df.columns) == m.VSDC_COLUMNS
    assert str(df["published_ts"].dtype) == "datetime64[ns, UTC]"
    assert df["units_outstanding"].dtype.name == "Int64"


# --------------------------------------------------------------------------- VSDC search parser
def test_parse_vsdc_search_page():
    rows = m.parse_vsdc_search(_read("vsdc_search_E1VFVN30_p2.html"))
    assert len(rows) == 20
    assert rows[0]["notice_id"] == 198445 and rows[0]["url"].endswith("/vi/ad/198445")
    assert rows[0]["published"] == "22/07/2026 - 10:00:48"
    assert rows[0]["title"].startswith("E1VFVN30:") and "lần thứ 1645" in rows[0]["title"]
    assert all(m._title_is_ours(r["title"], "E1VFVN30") for r in rows)
    assert not m._title_is_ours(rows[0]["title"], "FUEVFVND")
    ids = [r["notice_id"] for r in rows]
    assert ids == sorted(ids, reverse=True)      # newest first


# --------------------------------------------------------------------------- VanEck / Premia / Fubon
def test_parse_vaneck_xlsx_small():
    df = m.parse_vaneck_xlsx((FIX / "vaneck_vnm_small.xlsx").read_bytes())
    assert list(df.columns)[:3] == ["date", "nav", "nav_change"] and "shares_outstanding" in df
    assert df["date"].is_monotonic_increasing and df["date"].iloc[0] == pd.Timestamp("2009-08-11")
    last = df.iloc[-1]
    assert last["date"] == pd.Timestamp("2026-09-03") and last["nav"] == pytest.approx(18.0107)
    assert last["aum"] == pytest.approx(520_508_691.91)
    assert last["shares_outstanding"] == pytest.approx(520_508_691.91 / 18.0107)
    assert last["volume"] == 1_053_984


def test_parse_premia_xlsx_small():
    df = m.parse_premia_xlsx((FIX / "premia_2804_small.xlsx").read_bytes())
    assert list(df.columns) == ["date", "nav_hkd", "nav_usd", "units_outstanding"]
    assert df["date"].iloc[0] == pd.Timestamp("2019-07-17") and df["nav_usd"].iloc[0] == pytest.approx(9.9898)
    assert df["units_outstanding"].isna().all()


def test_parse_twse_etf_json_00885():
    row = m.parse_twse_etf_json(_read("twse_all_etf_sample.json"), "00885")
    assert row is not None
    assert row["date"] == pd.Timestamp("2026-09-04") and row["time_tw"] == "17:05:00"
    assert row["units_outstanding"] == 599_238_000 and row["units_diff"] == -3_000_000
    assert (row["price"], row["nav_est"], row["nav_prev"]) == (18.83, 18.98, 18.71)
    assert m.parse_twse_etf_json(_read("twse_all_etf_sample.json"), "99999") is None
    other = m.parse_twse_etf_json(_read("twse_all_etf_sample.json"), "00693U")   # numeric (non-string) form
    assert other["units_outstanding"] == 71_166_000


def test_parse_fubon_nav_page_and_months():
    html = _read("fubon_nav_table.html")
    df = m.parse_fubon_nav_page(html)
    assert len(df) >= 9 and df["date"].iloc[0] == pd.Timestamp("2026-09-04") and df["nav"].iloc[0] == 19.05
    assert m.parse_fubon_months(html)[:2] == ["202609", "202608"]


# --------------------------------------------------------------------------- units consistency
def _vsdc(rows):
    out = []
    for i, (seq, c, r, o) in enumerate(rows):
        out.append({"notice_id": 1000 + i, "symbol": "X", "seq": seq,
                    "published_ts": pd.Timestamp("2026-01-01", tz="UTC") + pd.Timedelta(days=i),
                    "effective_date": pd.NaT, "units_created": c, "units_redeemed": r,
                    "units_outstanding": o, "kind": "swap", "parse_ok": True, "url": "", "raw_title": ""})
    return m.vsdc_frame(out)


def test_units_consistency_all_consistent():
    df = _vsdc([(1, 100, 0, 100), (2, 50, 0, 150), (3, 0, 30, 120), (4, 10, 10, 120)])
    c = m.units_consistency(df)
    assert c == {"steps": 3, "consistent": 3, "share": 1.0, "worst": []}


def test_units_consistency_reports_worst_breaks():
    # step 3 breaks by +5 (VSDC typo / missed notice), step 4 by -1000
    df = _vsdc([(1, 100, 0, 100), (2, 50, 0, 150), (3, 0, 30, 125), (4, 0, 0, -875)])
    c = m.units_consistency(df)
    assert c["steps"] == 3 and c["consistent"] == 1 and c["share"] == pytest.approx(1 / 3, abs=1e-4)
    assert [w["diff"] for w in c["worst"]] == [-1000, 5]      # largest |diff| first
    assert c["worst"][0]["seq"] == 4 and c["worst"][1]["prev_outstanding"] == 150
    assert m.units_consistency(df, tol=5)["consistent"] == 2


def test_units_consistency_ignores_unparsed_and_short():
    df = _vsdc([(1, 100, 0, 100)])
    assert m.units_consistency(df)["share"] is None
    df = _vsdc([(1, 100, 0, 100), (2, 50, 0, 150)])
    df.loc[1, "parse_ok"] = False
    assert m.units_consistency(df)["steps"] == 0


# --------------------------------------------------------------------------- PIT helper
def test_usable_from_evening_post_is_next_session():
    ts = m.parse_vn_timestamp("03/09/2026 - 16:48:57")     # Thu 16:48 VN
    assert m.usable_from(ts) == dt.date(2026, 9, 4)          # Fri close


def test_usable_from_morning_post_is_same_day():
    ts = m.parse_vn_timestamp("24/07/2024 - 08:25:38")     # Wed 08:25 VN (swap was 23/07)
    assert m.usable_from(ts) == dt.date(2024, 7, 24)


def test_usable_from_cutoff_and_weekend():
    assert m.usable_from(m.parse_vn_timestamp("04/09/2026 - 14:29:59")) == dt.date(2026, 9, 4)   # before ATC
    assert m.usable_from(m.parse_vn_timestamp("04/09/2026 - 14:30:00")) == dt.date(2026, 9, 7)   # Fri >= cutoff -> Mon
    assert m.usable_from(m.parse_vn_timestamp("05/09/2026 - 10:00:00")) == dt.date(2026, 9, 7)   # Sat -> Mon
    # explicit 15:00 cutoff as in the brief
    assert m.usable_from(m.parse_vn_timestamp("04/09/2026 - 14:45:00"), cutoff=dt.time(15, 0)) == dt.date(2026, 9, 4)


def test_usable_from_with_session_calendar_and_naive_utc():
    sessions = [dt.date(2026, 9, 3), dt.date(2026, 9, 8)]   # 4..7 Sep = holiday in this calendar
    ts = m.parse_vn_timestamp("03/09/2026 - 16:48:57")
    assert m.usable_from(ts, sessions) == dt.date(2026, 9, 8)
    # naive timestamps are treated as UTC (the stored form): 09:48 UTC = 16:48 VN
    assert m.usable_from(pd.Timestamp("2026-09-03 09:48:57"), sessions) == dt.date(2026, 9, 8)
    # beyond the calendar -> weekday rule
    assert m.usable_from(m.parse_vn_timestamp("11/09/2026 - 17:00:00"), sessions) == dt.date(2026, 9, 14)
    assert m.usable_from(pd.NaT) is None


def test_usable_from_series():
    s = pd.Series([m.parse_vn_timestamp("03/09/2026 - 16:48:57"), m.parse_vn_timestamp("04/09/2026 - 09:00:00")])
    assert m.usable_from_series(s).tolist() == [dt.date(2026, 9, 4), dt.date(2026, 9, 4)]


def test_parse_vsdc_notice_2014_same_line_layout():
    d = m.parse_vsdc_notice(_read("vsdc_notice_2014_E1VFVN30_2.html"))
    assert d["seq"] == 2 and d["published"] == "17/10/2014 - 00:00:00"
    assert (d["units_created"], d["units_redeemed"], d["units_outstanding"]) == (0, 100_000, 21_700_000)
    assert d["effective_date"] == "16/10/2014"     # "Ngày hiệu lực hủy đăng ký: dd/mm/yyyy" same line
    assert d["parse_ok"]


def test_usable_from_midnight_stamp_is_next_session():
    # legacy 00:00:00 stamps: post time unknown -> next session (Fri 17/10/2014 -> Mon 20/10)
    assert m.usable_from(m.parse_vn_timestamp("17/10/2014 - 00:00:00")) == dt.date(2014, 10, 20)


def test_suspect_notice_ids():
    df = _vsdc([(1, 0, 1_000_000_000, 217_000_000_000), (2, 100, 0, 200), (None, 0, 0, 200)])
    assert m.suspect_notice_ids(df) == [1000, 1002]


def test_parse_vsdc_notice_2026_title_without_seq():
    # since ~03/2026 the title drops 'lần thứ'; seq is in the body paragraph
    d = m.parse_vsdc_notice(_read("vsdc_notice_2026_E1VFVN30_notitle_seq.html"))
    assert d["title"].startswith("E1VFVN30:") and "lần thứ" not in d["title"]
    assert d["seq"] == 1602 and d["published"] == "12/05/2026 - 08:07:04"
    assert d["parse_ok"] and d["kind"] == "swap" and d["units_outstanding"] > 0
    assert m._title_is_ours(d["title"], "E1VFVN30")
    assert not m._title_is_ours("E1VFVN30: Tổ chức Đại hội Nhà đầu tư thường niên", "E1VFVN30")


# --------------------------------------------------------------------------- Fubon 00885 PCF history
def test_parse_fubon_pcf_fixture():
    d = m.parse_fubon_pcf(_read("fubon_pcf_00885_20260904.html"))   # query 2026/09/04 -> list dated next session
    assert d["pcf_date"] == "2026/09/07" and d["ref_date"] == "2026/09/04"
    assert d["units_outstanding"] == 597_738_000 and d["units_change"] == -1_500_000
    assert d["nav_total_twd"] == 11_388_361_828 and d["nav_per_unit_twd"] == 19.05
    assert d["creation_unit_size"] == 500_000 and d["cu_market_value_twd"] == 9_526_215
    assert d["cash_diff_per_cu_twd"] == -765_443 and d["actual_cash_per_cu_twd"] == 9_564_557
    assert d["prepaid_cash_per_cu_twd"] == 10_520_000
    assert d["creation_allowed"] is True and d["redemption_allowed"] is True
    assert d["holders_month"] == "2026/08" and d["holders_prev_month"] == 50_771


def test_parse_fubon_pcf_empty():
    d = m.parse_fubon_pcf("<html><body>nothing here</body></html>")
    assert d["pcf_date"] is None and d["units_outstanding"] is None


def test_parse_aspnet_form_has_postback_fields():
    form = m.parse_aspnet_form(_read("fubon_pcf_00885_20260904.html"))
    assert "__VIEWSTATE" in form and "__EVENTVALIDATION" in form
    assert m.FUBON_PCF_FORM_PREFIX + "hidStkId" in form and m.FUBON_PCF_FORM_PREFIX + "sDate" in form


def test_fubon_pcf_frame_dedupes_by_pcf_date_keeping_earliest_query():
    base = {"nav_total_twd": 1.0, "units_outstanding": 100, "units_change": 0, "nav_per_unit_twd": 1.0,
            "prepaid_cash_per_cu_twd": None, "creation_unit_size": 500000, "cu_market_value_twd": None,
            "cash_diff_per_cu_twd": None, "actual_cash_per_cu_twd": None, "ref_date": "2026/09/04",
            "creation_allowed": True, "redemption_allowed": True, "holders_prev_month": None, "holders_month": None,
            "fetched_ts": pd.Timestamp("2026-09-05", tz="UTC"), "provider": "fubon_pcf"}
    rows = [dict(base, pcf_date="2026/09/07", query_date="2026-09-05"),      # Saturday query -> same list
            dict(base, pcf_date="2026/09/07", query_date="2026-09-04"),
            dict(base, pcf_date="2026/09/04", query_date="2026-09-03", units_outstanding=101, units_change=1)]
    df = m.fubon_pcf_frame(rows)
    assert list(df["pcf_date"].dt.strftime("%Y-%m-%d")) == ["2026-09-04", "2026-09-07"]
    assert str(df.loc[1, "query_date"].date()) == "2026-09-04"
    assert str(df["units_outstanding"].dtype) == "Int64"


def test_pcf_consistency_flags_break():
    df = pd.DataFrame({"pcf_date": pd.to_datetime(["2026-09-01", "2026-09-02", "2026-09-03"]),
                       "units_outstanding": pd.array([100, 110, 130], dtype="Int64"),
                       "units_change": pd.array([0, 10, 15], dtype="Int64")})
    c = m.pcf_consistency(df)
    assert c["steps"] == 2 and c["consistent"] == 1 and c["worst"][0]["pcf_date"] == "2026-09-03" and c["worst"][0]["diff"] == 5


def test_attach_fx_asof_and_aum_vnd():
    pcf = pd.DataFrame({"pcf_date": pd.to_datetime(["2026-09-03", "2026-09-04"]), "nav_total_twd": [1e9, 2e9]})
    twd = pd.DataFrame({"date": pd.to_datetime(["2026-09-01", "2026-09-04"]), "usd_twd": [30.0, 32.0]})
    vnd = pd.DataFrame({"date": pd.to_datetime(["2026-08-31"]), "usd_vnd": [26_000.0]})
    out = m.attach_fx(pcf, twd, vnd)
    assert out["usd_twd"].tolist() == [30.0, 32.0] and out["usd_vnd"].tolist() == [26_000.0, 26_000.0]
    assert out["aum_vnd"].tolist() == pytest.approx([1e9 / 30 * 26_000, 2e9 / 32 * 26_000])


def test_parse_taifex_fx_csv_big5():
    raw = ("日期,美元／新台幣,人民幣／新台幣\r\n2021/04/01,28.533,4.335818\r\n2021/04/06,28.486,4.346907\r\n").encode("big5")
    df = m.parse_taifex_fx_csv(raw)
    assert df["usd_twd"].tolist() == [28.533, 28.486] and str(df.loc[1, "date"].date()) == "2021-04-06"


def test_parse_vcb_rates():
    js = {"Date": "2024-01-02T00:00:00", "Data": [{"currencyCode": "EUR", "transfer": "26000"},
                                                   {"currencyCode": "USD", "transfer": "24155.00", "sell": "24495.00"}]}
    r = m.parse_vcb_rates(js)
    assert r["usd_vnd"] == 24155.0 and r["usd_vnd_sell"] == 24495.0 and str(r["date"].date()) == "2024-01-02"
