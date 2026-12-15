"""Offline tests for hlbot.data.vn_foreign_index (calendar rules, ticker/verb parser, official-notice parsers).

Fixtures in tests/fixtures/vn_foreign_index/ are trimmed copies of the 2026-09-05 probe samples
(research/vn-foreign-index-probe-2026-09/scratch). No network.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from hlbot.data import vn_foreign_index as m

FIX = Path(__file__).parent / "fixtures" / "vn_foreign_index"

# a small fixed universe so the tests do not depend on data_store/
UNI = {"POW", "HNG", "FLC", "HBC", "VJC", "CII", "ROS", "PDR", "GEX", "DXG", "HHS", "PLX", "PHR", "SHB", "PVD",
       "GTN", "VIX", "EVF", "DGC", "SHS", "VHC", "SBT", "NVL", "FRT", "SSI", "KBC", "VNM", "VIC", "VND", "BSC", "HDB"}


# --------------------------------------------------------------------------- calendar rules
def test_ftse_calendar_matches_notice_2618968():
    # probe: notice id 2618968 dated 06 Mar 2026, applied after close Fri 20 Mar 2026, effective Mon 23 Mar 2026
    f = m.ftse_review(2026, 3)
    assert f["announce_date"] == dt.date(2026, 3, 6)
    assert f["rebalance_session"] == dt.date(2026, 3, 20)
    assert f["effective_date"] == dt.date(2026, 3, 23)
    assert f["cutoff_date"] == dt.date(2026, 2, 23) and f["cutoff_date"].weekday() == 0  # Monday, 4 weeks before


def test_ftse_calendar_matches_other_known_notices():
    assert m.ftse_review(2024, 3)["announce_date"] == dt.date(2024, 3, 1)   # notice 2611738
    assert m.ftse_review(2024, 6)["announce_date"] == dt.date(2024, 6, 7)   # 06 Jun 2024 (id 2612620) was a Thursday gilt notice
    assert m.ftse_review(2025, 3)["announce_date"] == dt.date(2025, 3, 7)   # notice 2615264
    # press mirrors: cafef 2017-09-01 17:12 (+PLX), 2016-03-04 16:33 (+HNG), 2019-03-01 17:05 (no change)
    assert m.ftse_review(2017, 9)["announce_date"] == dt.date(2017, 9, 1)
    assert m.ftse_review(2016, 3)["announce_date"] == dt.date(2016, 3, 4)
    assert m.ftse_review(2019, 3)["announce_date"] == dt.date(2019, 3, 1)


def test_mv_third_friday_logic():
    v = m.mv_review(2017, 9)
    assert v["announce_date"] == dt.date(2017, 9, 8)          # 2nd Friday (23:00 CET)
    assert v["announce_date_vn"] == dt.date(2017, 9, 9)       # Saturday morning VN (cafef 2017-09-09 06:20)
    assert v["rebalance_session"] == dt.date(2017, 9, 15)     # 3rd Friday close
    assert v["effective_date"] == dt.date(2017, 9, 18)        # next Monday
    assert v["cutoff_date"] == dt.date(2017, 8, 31)           # last business day of Aug
    # month starting on a Friday: 1st Fri = day 1, 2nd = 8, 3rd = 15
    v2 = m.mv_review(2023, 12)
    assert (v2["announce_date"].day, v2["rebalance_session"].day) == (8, 15)
    # month starting on a Saturday: Fridays 7/14/21
    v3 = m.mv_review(2024, 6)
    assert (v3["announce_date"].day, v3["rebalance_session"].day) == (14, 21)
    assert v3["cutoff_date"] == dt.date(2024, 5, 31)


def test_msci_calendar_and_business_days():
    s = m.msci_review(2026, 8, dt.date(2026, 8, 12))
    assert s["rebalance_session"] == dt.date(2026, 8, 31)
    assert s["effective_date"] == dt.date(2026, 9, 1)
    assert s["announce_date_vn"] == dt.date(2026, 8, 13)
    assert m.last_business_day(2024, 11) == dt.date(2024, 11, 29)   # 30 Nov 2024 is a Saturday
    assert m.next_business_day(dt.date(2026, 3, 20)) == dt.date(2026, 3, 23)


def test_review_calendar_shape():
    cal = m.review_calendar(2016, last=dt.date(2016, 12, 31))
    # 4 FTSE quarters x 2 indices (V30 not before 2021) + 4 MV + 4 MSCI
    assert len(cal) == 4 * 2 + 4 + 4
    assert set(cal["index"]) == {"FTSE_VIETNAM", "FTSE_VIETNAM_ALLSHARE", "MV_VIETNAM", "MSCI_FRONTIER"}
    assert (cal["announce_date"] < cal["effective_date"]).all()
    assert (cal["rebalance_session"] < cal["effective_date"]).all()


def test_review_calendar_v30_semiannual_and_future_cutoff():
    cal = m.review_calendar(2021, last=dt.date(2021, 12, 31))
    v30 = cal[cal["index"] == "FTSE_VIETNAM_30"]["review_period"].tolist()
    assert v30 == ["2021-09"]                       # Fubon era starts 2021; V30 reviewed Mar/Sep only
    cal = m.review_calendar(2026, last=dt.date(2026, 9, 5))
    per = cal.groupby("index")["review_period"].max().to_dict()
    assert per["FTSE_VIETNAM"] == "2026-09"          # notice Fri 2026-09-04 already out
    assert per["MV_VIETNAM"] == "2026-06"            # 2nd Friday 2026-09-11 not yet
    assert per["MSCI_FRONTIER"] == "2026-08"


@pytest.mark.parametrize("name,exp", [("Ho Chi Minh City Dev Bk", "HDB"), ("Asia Commercial Joint Stock Bank", "ACB"),
                                      ("Southeast Asia Commercial Joint Stock Bank", "SSB"), ("Petrovietnam Power", "POW"),
                                      ("VietNam Prosperity Joint Stock Commercial Bank", "VPB"), ("Unknown Co", "")])
def test_msci_name_to_symbol(name, exp):
    assert m.msci_name_to_symbol(name) == exp


# --------------------------------------------------------------------------- symbol mapping
@pytest.mark.parametrize("raw,exp", [("VIC VN", "VIC"), ("vic vn", "VIC"), ("HPG VN Equity", "HPG"), ("VNM", "VNM"),
                                     ("  SSI VN ", "SSI")])
def test_map_symbol(raw, exp):
    assert m.map_symbol(raw) == exp


# --------------------------------------------------------------------------- headline parser
@pytest.mark.parametrize("title,exp", [
    ("FTSE ETF thêm POW loại HNG", [("POW", "ADD"), ("HNG", "DROP")]),
    ("VNM ETF loại FLC thêm HBC trong đợt review quý 3/2017", [("FLC", "DROP"), ("HBC", "ADD")]),
    ("VJC thế chân CII trong danh mục FTSE Vietnam Index", [("VJC", "ADD"), ("CII", "DROP")]),
    ("ROS bị loại khỏi FTSE Vietnam Index", [("ROS", "DROP")]),
    ("PDR rời FTSE Vietnam Index", [("PDR", "DROP")]),
    ("GEX lọt vào rổ danh mục FTSE ETF", [("GEX", "ADD")]),
    ("FTSE Vietnam Index thêm mới PDR và DXG vào danh mục trong kỳ review quý 1/2021", [("PDR", "ADD"), ("DXG", "ADD")]),
    ("HNG của HAGL Agrico lọt rổ FTSE Vietnam Index, HHS đã không còn vô duyên", [("HNG", "ADD")]),
    ("Đảo danh mục FTSE ETF quý 4: Loại GEX và không thêm thêm cổ phiếu nào", [("GEX", "DROP")]),
    ("VNM ETF thêm mới VIX, EVF và loại DGC, SHS", [("VIX", "ADD"), ("EVF", "ADD"), ("DGC", "DROP"), ("SHS", "DROP")]),
    ("GTN lọt rổ FTSE Vietnam ETF trong đợt cơ cấu thứ 2 năm 2016", [("GTN", "ADD")]),
    ("FTSE Vietnam Index không thêm mới hay loại bớt cổ phiếu nào khỏi danh mục", []),
    # "VNM ETF" is the fund, not Vinamilk; brokers as sources are not tickers
    ("Theo SSI Research, VNM ETF không thay đổi danh mục", []),
])
def test_extract_changes(title, exp):
    assert m.extract_changes(title, UNI) == exp


def test_multi_index_headline_split():
    rows = m.extract_article({"title": "GEX vào FTSE ETF, SHB vào VNM ETF", "sapo": "", "body": ""}, UNI)
    assert {(r["index"], r["symbol"], r["action"]) for r in rows} == {("FTSE_VIETNAM", "GEX", "ADD"), ("MV_VIETNAM", "SHB", "ADD")}
    rows = m.extract_article({"title": "POW vào rổ MSCI Frontier Market, ROS PHR vào rổ MSCI Frontier Markets Small Cap",
                              "sapo": "", "body": ""}, UNI)
    assert {(r["index"], r["symbol"]) for r in rows} == {("MSCI_FRONTIER", "POW"), ("MSCI_FRONTIER_SMALL", "ROS"),
                                                          ("MSCI_FRONTIER_SMALL", "PHR")}


def test_classify_indices():
    assert m.classify_indices("Review ETF quý 1/2024: Fubon và FTSE ETF sẽ thêm bớt cổ phiếu nào?") == ["FTSE_VIETNAM_30", "FTSE_VIETNAM"]
    assert m.classify_indices("Sau FTSE ETF, POW tiếp tục được thêm vào VNM ETF") == ["FTSE_VIETNAM", "MV_VIETNAM"]
    assert m._pick_indices(["FTSE_VIETNAM_30", "FTSE_VIETNAM"]) == ["FTSE_VIETNAM_30"]


def test_forecast_rule_is_date_first():
    ann = dt.date(2019, 3, 1)  # FTSE Friday
    assert m.is_forecast("SSI: FTSE có thể thêm POW", dt.datetime(2019, 2, 20, 9, 0), ann) is True
    assert m.is_forecast("x", dt.datetime(2019, 3, 1, 10, 0), ann) is True      # Friday morning, before the notice
    assert m.is_forecast("Không ngoài dự báo, FTSE thêm PLX", dt.datetime(2019, 3, 1, 17, 5), ann) is False
    assert m.is_forecast("FTSE có thể thêm POW", None, None) is True            # wording only when no dates


# --------------------------------------------------------------------------- article fixtures
def test_cafef_article_no_change_and_pit_date():
    url = "https://cafef.vn/ftse-vietnam-index-khong-them-moi-hay-loai-bot-co-phieu-nao-khoi-danh-muc-trong-dot-review-quy-1-2019-20190301170534947.chn"
    d = m.parse_article((FIX / "cafef_ftse_2019q1_nochange.html").read_text(), url)
    assert d["title"].startswith("Review FTSE Vietnam Index quý 1/2019")
    assert d["published"].startswith("2019-03-01T17:05")            # slug stamp = publication (Fri after the notice)
    assert m.cafef_slug_datetime(url) == dt.datetime(2019, 3, 1, 17, 5, 34)
    assert m.says_no_change(d["title"] + " " + d["sapo"])
    # the sapo recaps forecasts ("dự báo cho rằng VHC hoặc POW có thể lọt rổ") -> not a change in result mode
    assert m.extract_article(d, UNI) == []
    assert {r["symbol"] for r in m.extract_article(d, UNI, hypothetical_ok=True)} == {"VHC", "POW"}


def test_vietstock_forecast_article():
    d = m.parse_article((FIX / "vietstock_forecast_2024q1.html").read_text(), "https://vietstock.vn/2024/02/x-3358-1.htm")
    assert d["published"].startswith("2024-02-26T15:48")
    assert m.classify_indices(d["title"]) == ["FTSE_VIETNAM_30", "FTSE_VIETNAM"]
    ann_vn = m.ftse_review(2024, 3)["announce_date"]
    assert m.is_forecast(d["title"], dt.datetime.fromisoformat(d["published"]).replace(tzinfo=None), ann_vn)
    rows = m.extract_article(d, UNI, hypothetical_ok=True)
    assert ("FTSE_VIETNAM_30", "SBT", "DROP") in {(r["index"], r["symbol"], r["action"]) for r in rows}
    assert ("FTSE_VIETNAM_30", "NVL", "ADD") in {(r["index"], r["symbol"], r["action"]) for r in rows}
    assert m.extract_article(d, UNI) == []   # nothing survives in result mode (all clauses are forecasts)


# --------------------------------------------------------------------------- official notices
def test_ftse_notice_parser():
    d = m.parse_ftse_notice_text((FIX / "ftse_notice_2618968.txt").read_text())
    assert d["is_vietnam"] and d["title"] == "Quarterly Review"
    assert d["date"] == dt.date(2026, 3, 6)
    assert d["applied_after_close"] == dt.date(2026, 3, 20)
    assert d["effective"] == dt.date(2026, 3, 23)
    assert d["attachment"] == "Vietnam_Index_Review_Mar_2026_TN.xlsx"
    f = m.ftse_review(2026, 3)
    assert (f["announce_date"], f["rebalance_session"], f["effective_date"]) == (d["date"], d["applied_after_close"], d["effective"])


def test_msci_press_release_parser():
    d = m.parse_msci_pr_text((FIX / "msci_Nov19_QIRPR.txt").read_text())
    assert d["announce"] == dt.date(2019, 11, 7)
    assert d["effective_close"] == dt.date(2019, 11, 26)     # NOT the last business day (US Thanksgiving week)
    assert (d["fm_adds"], d["fm_dels"]) == (4, 8)
    assert d["vietnam_top3_adds"] == ["Ho Chi Minh City Dev Bk"]


# --------------------------------------------------------------------------- verify
def test_verify_flags_bad_dates():
    import pandas as pd
    rv = pd.DataFrame([{
        "index": "FTSE_VIETNAM", "review_period": "2026-03", "announce_date": "2026-03-23", "effective_date": "2026-03-23",
        "rebalance_session": "2026-03-20", "n_sources": 1, "n_add": 0, "n_drop": 0, "no_change_reported": True,
        "n_forecast_articles": 0, "official_url": ""}])
    ev = pd.DataFrame(columns=m.EVENT_COLS)
    res = m.verify(ev, rv)
    assert any("not before effective" in p for p in res["problems"])
    assert any("1st Fri" in p for p in res["problems"])
