# index_membership — lịch sử thành phần point-in-time chỉ số HOSE (VN30, VNDIAMOND, VNFINLEAD)

Build 2026-09-03 (Data). Phục vụ campaign **index-add/drop effect**. Chỉ dữ liệu công khai; không có API lịch sử nào (VCI/KBS/vnstock chỉ cho rổ HIỆN TẠI) → dựng bằng tay từ PDF công bố của HOSE (mirror static2.vietstock.vn / cmsv5.fiingroup.vn / staticfile.hsx.vn) + báo chí (cafef, vietstock, vneconomy, tinnhanhchungkhoan, vietnambiz, thitruongtaichinhtiente…), khớp chéo ≥2 nguồn khi có.

## File
| file | nội dung |
|---|---|
| `index_membership.csv` | 1 dòng / sự kiện: `index, symbol, action(ADD/DROP), announce_date, effective_date, review_period, source_url, notes`. `review_period` = `YYYY-MM` của kỳ xem xét (tháng 1/7 VN30+VNFINLEAD; tháng 4/10 VNDIAMOND); hậu tố `-adhoc` = thay thế giữa kỳ (huỷ niêm yết…). `announce_date` rỗng = không tìm được ngày HOSE công bố (chỉ biết tháng). |
| `index_membership_snapshots.csv` | rổ đầy đủ tại mỗi `effective_date` (1 dòng / mã), **replay** từ rổ gốc + chuỗi ADD/DROP; cột `snapshot_kind` ghi `initial` / `review` + cờ kiểm: `official_ok` (khớp PDF HOSE), `press_basket_ok` (khớp danh sách báo đăng), `PRESS_MISMATCH` / `OFFICIAL_MISMATCH` (lệch, xem README). |
| `index_membership_official_snapshots.json` | các rổ trích trực tiếp từ PDF HOSE (kèm danh sách dự phòng) dùng làm mốc kiểm. |

## Cách dùng point-in-time
Mã `s` thuộc chỉ số tại ngày `t` ⇔ tồn tại snapshot `effective_date ≤ t` gần nhất chứa `s`. Sự kiện add/drop: cửa sổ **[announce_date, effective_date]** là giai đoạn ETF bị ép mua/bán (ETF cơ cấu vào **thứ Sáu trước ngày hiệu lực**, tức T-1 phiên); giá thường chạy trước từ khi kết quả được giới CTCK dự báo (~2–3 tuần trước công bố, dữ liệu chốt cuối tháng 6/12) → khi test nên dùng cả mốc "data cut-off" (30/6, 31/12) làm t0 dự báo.

## Quy tắc review (tóm tắt, có nguồn)
### VN30 (ra đời 06/02/2012, cơ sở 02/01/2009 = 313.34)
* **Chu kỳ**: 2 kỳ/năm, xem xét tháng 1 (kỳ 1) và tháng 7 (kỳ 2); dữ liệu chốt phiên cuối tháng 6 / 12. Từ v3.0 (2020) thêm cập nhật quý (tháng 4/10: KLLH, free-float, capping — không đổi thành phần, trừ thay thế bất thường).
* **Ngày hiệu lực**: 2012–2017 = **thứ Hai tuần thứ 4 của tháng 1/7** (23/07/2012, 27/01/2014, 28/07/2014, 26/01/2015, 25/01/2016, 25/07/2016, 23/01/2017; rules v1.2 §10 "ngày giao dịch thứ Hai lần thứ tư của tháng Một và tháng Bảy"); kỳ 1/2018 và 2/2018 vẫn thứ Hai tuần 4 (22/01/2018, 23/07/2018); **từ kỳ 1/2019 → thứ Hai đầu tiên của tháng 2/8** (04/02/2019, 05/08/2019, 03/02/2020, 03/08/2020, 01/02/2021, 02/08/2021, 07/02/2022 … 03/02/2025, 04/08/2025, 02/02/2026, 03/08/2026). VNDIAMOND: thứ Hai đầu tiên tháng 5/11 (lệch khi trùng lễ 30/4–1/5: 04/05/2021 Thứ Ba, 04/05/2022 Thứ Tư, 04/05/2023 Thứ Năm; 28/04/2025 dời sớm vì KRX go-live 05/05/2025).
* **Ngày công bố**: v1.x = "ít nhất 5 ngày làm việc trước", thực tế thứ Hai tuần thứ 3 (lag 1 tuần); v2/v3 (2016–2024) = thứ Hai ~2–3 tuần trước hiệu lực (18/07/2022, 16/01/2023, 17/07/2023, 15/01/2024, 15/07/2024, 20/01/2025); v4.0 (từ 2025) = **thứ Tư tuần thứ 3 tháng 1/7** (16/07/2025, 21/01/2026, 15/07/2026). **Lag công bố→hiệu lực ≈ 14–21 ngày lịch (VN30 từ kỳ 1/2019)**, ≈7 ngày (2012–2018: 17/07→24/07/2017, 15/01→22/01/2018, 16/07→23/07/2018).
* **Tiêu chí** v1 (2012): niêm yết ≥6 tháng (3 tháng nếu top-5 vốn hoá); top-50 vốn hoá bình quân 6 tháng → loại free-float ≤5% → xếp theo GTGD bình quân: hạng 1–20 vào tự nhiên, ≥41 loại tự nhiên, 21–40 ưu tiên mã đang ở trong rổ; 5 mã dự phòng; cap 10%/mã. v2 (01/07/2016): free-float >10%, thanh khoản = trung vị tháng 12 tháng. v3.0 (QĐ 714/QĐ-SGDHCM 09/11/2020; v3.1 QĐ 788 25/10/2022): free-float ≥5% (≥10% nếu vốn hoá rất lớn), vốn hoá free-float ≥2.500 tỷ, KLGD trung vị 12 tháng ≥100.000 cp và GTGD ≥10 tỷ/phiên, cap 10%/mã, 15%/nhóm liên quan. **v4.0** (QĐ 747/QĐ-SGDHCM 30/12/2024, hiệu lực 03/2025; sàng lọc lần đầu kỳ 7/2025): KLGD trung vị ≥300.000 cp, GTGD ≥30 tỷ/phiên, **LNST không âm** (BCTC kiểm toán/soát xét gần nhất), cap 10% mã / 15% nhóm liên quan / **40% ngành (GICS)** — áp dụng từ cập nhật quý 4/2025 (hiệu lực 28/04/2025).
* Thay thế bất thường (huỷ niêm yết/hủy tư cách): mã dự phòng #1 vào ngay (PVF→PVT 24/09/2013; DGC→BSR 13/05/2026).
### VNDIAMOND (ra đời 18/11/2019, ETF FUEVFVND từ 05/2020)
* Rổ = cổ phiếu VNAllshare **hết room ngoại** (tỷ lệ lấp FOL ≥95%, mã cũ ≥80% (v2) → ≥65% (v3)), vốn hoá ≥2.000 tỷ, P/E ≤3x (v1) → ≤2x (v2) → trailing-12Q theo bank/non-bank (v3, QĐ 30/08/2024, áp từ kỳ 10/2024), cap 15%/mã, 40%/ngành, cap theo thanh khoản wS. **Xem xét thành phần tháng 4/10 (hiệu lực thứ Hai đầu tháng 5/11)**; tháng 1/7 chỉ cập nhật số liệu. Công bố thứ Hai tuần 3 của tháng xem xét (~2 tuần trước hiệu lực). Rổ 13–19 mã.
### VNFINLEAD (ra đời 18/11/2019, ETF FUESSVFL)
* Xem xét tháng 1/7 cùng lịch VN30 (hiệu lực thứ Hai đầu tháng 2/8); tài chính-ngân hàng-chứng khoán-bảo hiểm, 11–24 mã.

## Coverage & kiểm nhất quán (cập nhật 2026-09-03 chiều — GAP 2017–2021 đã lấp)
* **Tổng**: 174 dòng sự kiện (ADD 94 / DROP 80), 66 kỳ (VN30 30 + VNDIAMOND 21 + VNFINLEAD 15), 69 snapshot. Cột `announce_date_source`: `article` = ngày công bố lấy từ bài báo/PDF (142 dòng); `rule` = suy theo luật thời kỳ (31 dòng: VN30 2012-07, 2013-01, 2013-07, 2015-07, 2016-07 = thứ Hai 1 tuần trước hiệu lực; VNDIAMOND 2023-04 = thứ Hai tuần 3 tháng review); rỗng = VNFINLEAD 4/2021 VND (thay thế bất thường, không có ngày).
* **Replay = rổ chính thức tại MỌI mốc neo**: VN30 khớp PDF HOSE kỳ 1/2015, 1/2017, 1/2020 (qua KBSV, "Nguồn: HOSE"), 1/2022, 7/2022, 1/2024, 4/2025, 10/2025, 1/2026, 4/2026 và **30/30 rổ VCI hiện hành 2026-09-03**; VNDIAMOND khớp PDF 10/2023 (bản đính chính +VRE), 01/2025, 04/2025; VNFINLEAD khớp SSIAM 28/08/2026. Không có ADD-đã-là-thành-viên / DROP-không-phải-thành-viên nào.
* **VN30 (30 kỳ)**: rổ gốc 06/02/2012 + 29 kỳ định kỳ 2012-07→2026-07 (đủ, không thiếu kỳ nào) + 2 ad-hoc (PVF→PVT 24/09/2013; DGC→BSR 13/05/2026). Kỳ có ADD/DROP suy diễn (set-difference giữa mốc neo, không có bài riêng): **2013-07** (+PET +PPC −DIG −PNJ), **2015-07** (+CTG +EIB +HHS −DRC −IJC −OGC; HHS có nguồn), **2019-01** (+EIB +HDB +TCB +VHM −BMP −HSG −KDC −PLX; vietstock 7/2019 xác nhận EIB/HDB/TCB vào đầu 2019, KBSV xác nhận PLX vào lại 1/2020 vì free-float) — ba kỳ này ngày hiệu lực/công bố đúng luật nhưng danh sách chưa có bài HOSE trực tiếp. Kỳ 1 nguồn duy nhất: 2016-01 (cafef), 2018-01 (TNCK). Các kỳ còn lại ≥2 nguồn hoặc PDF HOSE.
* **VNDIAMOND**: 21 kỳ 2020-01→2026-07 (2020-04 suy "không đổi"). **VNFINLEAD**: 15 kỳ + 1 bất thường. VN100: không làm.
* Chuỗi 2017-07→2021-07 lấy từ sitemap tháng của tinnhanhchungkhoan (`/sitemaps/news-YYYY-M.xml`) + `vietstock.vn/sitemap.xml` (36 MB, grep slug) + vietnambiz/cafef/KBSV — mẹo này vượt được việc search engine/WebSearch bị chặn.

## Hạn chế / ghi chú
* Wayback Machine (web.archive.org CDX) trả 429 suốt phiên → không dùng được làm fallback; hsx.vn trang "Chỉ số" là JS-render, không đọc được bằng WebFetch.
* Vietstock/FiinGroup/KBSV mirror PDF HOSE chỉ tìm được rải rác (2015-01, 2017-01, 2020-01, 2022-01, 2022-07, 2024-01, 2025-04, 2025-10, 2026-01, 2026-04 cho VN30; 2023-10, 2025-01, 2025-04 cho VNDIAMOND) → các kỳ khác dựa vào báo chí (adds/drops), rổ đầy đủ là replay.
* Symbol đổi tên/hết niêm yết trong chuỗi: PVF (huỷ 2013), OGC, HNG, HVG, FLC… (giá cần lấy từ `stock_vn/DELISTED`). Danh sách dự phòng chỉ ghi trong JSON official.
* Dữ liệu này CHƯA có ngày các CTCK ra dự báo (SSI/BSC/MAS thường ~1–3 tuần trước công bố) — nếu campaign cần "pre-announcement drift" phải bổ sung.

## Tái tạo
Scratch: `/private/tmp/claude-501/-Users-tannguyen-Code-michu/8eaed820-673f-4e97-a8e1-b56e4852b54a/scratch/idxmem/` — `assemble.py` (ghép JSON agent + `manual_overrides.json` + `official_snapshots.json` → 2 CSV, in báo cáo kiểm), `extract_idx.py` (trích danh sách từ text PDF HOSE, `pdftotext -layout`), các PDF/txt nguồn, `assemble_report.txt`.
