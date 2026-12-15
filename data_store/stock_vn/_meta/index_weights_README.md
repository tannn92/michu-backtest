# index_weights — trọng số free-float có cap của chỉ số HOSE tại từng kỳ review (VN30 / VNDIAMOND / VNFINLEAD)

Build 2026-09-05 (Data). Bổ sung cho `index_membership_*` (rổ thành phần): cùng PDF HOSE nhưng lấy thêm **KLLH tính chỉ số, tỷ lệ free-float làm tròn, hệ số giới hạn tỷ trọng (cap)** của từng mã và dựng lại trọng số. Script: `hlbot/data/vn_index_weights.py` (`--build [--offline] [--indices VN30,VNDIAMOND,VNFINLEAD]`, `--parse <pdf>`); test offline `tests/test_vn_index_weights.py`.

## File
| file | nội dung |
|---|---|
| `index_weights.csv` | 1 dòng / (index, kỳ, mã): `index, review_period, effective_date, announce_date, symbol, name, kllh_index, free_float_pct, cap_factor_pct, fol_cap_pct, liq_cap_pct, status_cap_pct` (3 cột sau chỉ VNDIAMOND), `price_date, close, price_kind, adj_cap, weight, close_announce, weight_announce, kind, source_url, source_file, note`. 367 dòng, 14 index-kỳ. |
| `index_weights_reserve.csv` | danh sách dự phòng in kèm (VN30 5 mã/kỳ): `stt, symbol, name, kllh_index, free_float_pct`. |
| `index_weights_src/` | PDF gốc đã tải (13 file), `manifest.json` (file → index chính, kỳ, ngày công bố, ngày hiệu lực, kind, source_url, ghi chú), `raw_close_cache.parquet` (giá đóng cửa **chưa điều chỉnh** đã dùng; rebuild `--offline` không cần mạng), `build_report.csv` (kiểm tổng/cap từng index-kỳ). |

## Phương pháp
* **Trích PDF**: `pdftotext -layout` (poppler) → regex dòng `stt mã tên KLLH ff% [cap%...]`; nhận diện section theo tiêu đề ("Danh mục/Công bố/Cập nhật … Chỉ số VN30 / VNMidcap / VN100 / VNSmallcap / VNAllshare / VNSI / VN DIAMOND / VNFIN LEAD"; "dự phòng" = reserve; "chỉ số ngành" bỏ vì trùng VNAllshare). Số kiểu 2015 (`1.454.555.098`, `83,33%`) và kiểu 2017→ (`1,454,555,098`, `43.42%`) đều parse; text được chuẩn hoá NFC (pdftotext xuất dấu tiếng Việt dạng tách). PDF định kỳ tháng 1/7 chứa VN30 + VNMidcap + VN100 + VNSmallcap + VNAllshare + VNSI (**không** chứa VNDIAMOND/VNFINLEAD — HOSE công bố PDF riêng); build mặc định chỉ giữ 3 chỉ số mục tiêu (`--indices`), bỏ cờ này sẽ dựng cả VN100/VNMIDCAP/VNALLSHARE nhưng cần giá thô cho ~330 mã.
* **Công thức**: `adj_cap_i = P_i × KLLH_i × ff_i × cap_i`, `weight_i = adj_cap_i / Σ_j adj_cap_j`. VN30/VNFINLEAD: `cap_i` = "Giới hạn tỷ trọng vốn hóa (%)" (v4.0 từ 4/2025: cap ngành GICS 40 % ⇒ mọi ngân hàng cùng một hệ số 42–45 %; nhóm Vin 15 % ⇒ VIC/VHM/VPL cùng hệ số). **VNDIAMOND**: `cap_i` = **tích** hệ số theo FOL × hệ số theo thanh khoản × hệ số trạng thái (v3, từ kỳ 10/2024: "cổ phiếu duy trì/lần đầu/chờ loại") × "Giới hạn tỷ trọng vốn hóa" (`dia_mode="product"`). Bằng chứng: chỉ biến thể này giữ cap 15 %/mã và 40 %/ngành đúng ngày công bố (kỳ 10/2023 FPT 15,5 % tại ngày công bố, ngân hàng 40,6 %; kỳ 4/2025 FPT 15,1 %, ngân hàng 39,9 %); nếu chỉ dùng cột cuối FPT lên 21–22 % (vô lý).
* **Giá**: kho `stock_vn/<SYM>/1d` là giá **đã điều chỉnh** (chia/cổ tức) → không dùng được cho trọng số (hệ số điều chỉnh khác nhau giữa các mã). Dùng giá đóng cửa **chưa điều chỉnh**: SSI iboard `statistics/company/stock-price` trường `closePrice` (VND; 361/367 dòng), CafeF `du-lieu/Ajax/PageNew/DataHistory/PriceHistory.ashx` `GiaDongCua` (tham số ngày **mm/dd/yyyy**) cho mã SSI không còn phục vụ (đã huỷ niêm yết: FLC, HNG, ITA, ROS — 4 dòng); 2 dòng còn lại (ITA, HVG kỳ 1/2015) không có nguồn giá thô nào → dùng giá điều chỉnh kho ×1000, cờ `price_kind=store_adjusted` (tổng trọng số hai mã 2,5 %, sai lệch nhỏ). Kiểm đối chiếu: `close × KLLH × ff` của TCB/VPB/VHM/STB/MBB ngày 30/01/2026 **trùng đến hàng tỷ đồng** với "Giá trị vốn hóa" trong factsheet HOSE-Index tháng 02/2026 (VIC 378.944 tỷ, TCB 139.918, VPB 133.290, VHM 130.616, STB 112.830, MBB 109.548) → KLLH/ff/giá đúng cơ sở của HOSE.
* **Ngày giá** (`price_date`) = **phiên cuối trước ngày hiệu lực** (E−1, lịch VNINDEX trong kho) — trọng số đúng lúc rổ mới bắt đầu tính, là trọng số ETF tái cơ cấu tại ATC E−1. `weight_announce` = cùng công thức với giá đóng cửa **ngày công bố** (PIT: biết được ngay tối ngày công bố). Cap được HOSE tính tại ngày chốt dữ liệu (cuối tháng 3/6/9/12), nên tại ngày công bố trọng số ≈ cap (VN30 10,0–10,1 %, VNDIAMOND 15,0–15,5 %), tại E−1 có thể lệch (FPT 11,9 % kỳ 10/2025; VIC 12,5 % kỳ 4/2026 do giá chạy 4–5 tuần).

## Coverage (14 index-kỳ; announce = ngày PDF)
| index | kỳ | loại | công bố | hiệu lực | price_date | n | Σw | max w % (E−1) | max w % (công bố) | top-5 (E−1, %) | file |
|---|---|---|---|---|---|---|---|---|---|---|---|
| VN30 | 2015-01 | review | 2015-01-20 | 2015-01-26 | 2015-01-23 | 30 | 1.000 | 10.21 (VIC) | 10.12 | VIC 10.2 VNM 10.1 MSN 9.9 STB 8.6 HPG 7.5 | hose_index_2015-01.pdf |
| VN30 | 2017-01 | review | 2017-01-16 | 2017-01-23 | 2017-01-20 | 30 | 1.000 | 10.07 (VNM) | 10.08 | VNM 10.1 VIC 9.8 HPG 8.2 MSN 7.8 FPT 6.8 | hose_index_2017-01.pdf |
| VN30 | 2020-01 | review | 2020-01-20 | 2020-02-03 | 2020-01-31 | 30 | 1.000 | 9.64 (VNM) | 10.00 | VNM 9.6 VIC 8.5 TCB 7.9 HPG 6.4 VPB 6.2 | hose_index_2020-01_kbsv_reprint.pdf |
| VNFINLEAD | 2020-01 | review | 2020-01-20 | 2020-02-03 | 2020-01-31 | 12 | 1.000 | 16.02 (VPB) | 15.36 | VPB 16.0 MBB 14.8 VCB 14.7 TCB 14.4 HDB 10.1 | hose_index_2020-01_kbsv_reprint.pdf |
| VN30 | 2022-01 | review | 2022-01-17 | 2022-02-07 | 2022-01-28 | 30 | 1.000 | 8.51 (TCB) | 8.12 | TCB 8.5 VPB 8.1 HPG 7.3 VIC 7.1 VHM 5.8 | hose_index_2022-01.pdf |
| VN30 | 2022-07 | review | 2022-07-18 | 2022-08-01 | 2022-07-29 | 30 | 1.000 | 7.50 (VPB) | 7.49 | VPB 7.5 TCB 7.3 VHM 6.6 FPT 6.5 ACB 5.9 | hose_index_2022-07.pdf |
| VN30 | 2024-01 | review | 2024-01-15 | 2024-02-05 | 2024-02-02 | 30 | 1.000 | 9.13 (FPT) | 8.65 | FPT 9.1 ACB 7.6 VPB 7.4 HPG 7.4 TCB 6.5 | hose_index_2024-01.pdf |
| VN30 | 2025-04 | quarterly_update | 2025-04-16 | 2025-04-28 | 2025-04-25 | 30 | 1.000 | 9.84 (HPG) | 10.03 | HPG 9.8 FPT 9.6 VIC 8.2 MWG 7.3 VHM 6.8 | hose_index_2025-04_update.pdf |
| VN30 | 2025-10 | quarterly_update | 2025-10-15 | 2025-11-03 | 2025-10-31 | 30 | 1.000 | 11.89 (FPT) | 9.72 | FPT 11.9 VIC 9.2 HPG 9.0 MWG 7.3 MSN 5.5 | hose_index_2025-10_update.pdf |
| VN30 | 2026-01 | review | 2026-01-21 | 2026-02-02 | 2026-01-30 | 30 | 1.000 | 10.25 (FPT) | 10.11 | FPT 10.3 VIC 8.9 HPG 8.7 MWG 7.9 MSN 5.6 | hose_index_2026-01.pdf |
| VN30 | 2026-04 | quarterly_update | 2026-04-15 | 2026-05-04 | 2026-04-29 | 30 | 1.000 | 12.48 (VIC) | 10.62 | VIC 12.5 HPG 9.3 FPT 8.7 MWG 7.3 MSN 5.3 | hose_index_2026-04_update.pdf |
| VNDIAMOND | 2023-10 | review | 2023-10-16 | 2023-11-06 | 2023-11-03 | 17 | 1.000 | 15.11 (FPT) | 15.47 | FPT 15.1 MWG 13.1 GMD 10.5 TCB 9.5 PNJ 9.1 | vndiamond_2023-10.pdf |
| VNDIAMOND | 2025-01 | quarterly_update | 2025-01-20 | 2025-02-03 | 2025-01-24 | 19 | 1.000 | 15.04 (FPT) | 15.03 | FPT 15.0 MWG 13.0 PNJ 10.4 TCB 8.6 GMD 8.3 | vndiamond_2025-01_update.pdf |
| VNDIAMOND | 2025-04 | review | 2025-04-21 | 2025-04-28 | 2025-04-25 | 19 | 1.000 | 15.86 (MWG) | 15.14 | MWG 15.9 FPT 14.8 TCB 10.5 PNJ 8.0 GMD 7.7 | vndiamond_2025-04.pdf |

Σw = 1,000 ở mọi kỳ; không mã nào vượt cap tại ngày công bố quá 0,6 pt (VN30 10 %, VNDIAMOND 15 %); ngành ngân hàng VN30 sau v4.0: 37–38 % (< 40 %), VNDIAMOND 39–41 %.

**Mục tiêu vs tìm được**: VN30 review 2019-01→2026-07 (16 kỳ): tìm được **5** (2020-01 qua KBSV, 2022-01, 2022-07, 2024-01, 2026-01) + 3 cập nhật quý (2025-04, 2025-10, 2026-04) + 2 kỳ cũ (2015-01, 2017-01). **Thiếu**: 2019-01, 2019-07, 2020-07, 2021-01, 2021-07, 2023-01, 2023-07, 2024-07, 2025-01, 2025-07, 2026-07 và mọi cập nhật quý 2020-04→2024-10. VNDIAMOND review 2020-04→2026-04 (13 kỳ): tìm được **2** (2023-10, 2025-04) + cập nhật 2025-01; thiếu 11 kỳ. VNFINLEAD: chỉ 2020-01 (bảng KBSV); các kỳ khác thiếu.

## Đã tìm ở đâu (và vì sao không thấy thêm)
* Mirror biết trước: static2.vietstock.vn, cmsv5.fiingroup.vn (URL crawler có id không đoán được), staticfile.hsx.vn (GUID). Bài vietstock ngày công bố (19 bài "đảo danh mục VN30/VNDiamond…" 2019→2026 từ sitemap 36 MB) **không** nhúng link PDF. DuckDuckGo html: trả 202 (bot challenge) sau 3 truy vấn; Bing: hoạt động (giải mã `bing.com/ck/a?u=a1<base64>`) nhưng 34 truy vấn `site:` chỉ trả về factsheet tháng + quy tắc HOSE-Index 4.0, không có CBTT danh mục nào ngoài các file đã có. hsx.vn SPA: `api.hsx.vn/n/api/v1/news/...` mọi biến thể (indicies/{id}, newstype, relatedType, mediafiles) → 404; RSS `News/NewsFeed` rỗng. Wayback 429. KBSV: chỉ note 1/2020 có bảng HOSE (note 1/2021 là dự báo).
* Factsheet HOSE-Index tháng (`static2.vietstock.vn/.../form_factsheet_mcindices_vn_tMM_YYYY.pdf`, tìm được 02/2024, 06/2024, 08/2024, 01/2025, 12/2025, 02/2026) chỉ in **top-10 theo vốn hoá free-float chưa cap** (không phải trọng số chỉ số) — dùng để đối chiếu KLLH×ff×P như trên, không dùng làm trọng số.

## Caveat
* **Trôi trọng số trong kỳ**: trọng số ở đây là trọng số tại E−1 (và tại ngày công bố); giữa hai kỳ trọng số trôi theo giá (VIC 9,2 % ngày 31/10/2025 → 16,3 % ff-share ngày 28/11/2025 theo factsheet). Muốn trọng số ngày t bất kỳ: giữ `KLLH×ff×cap` của kỳ đang hiệu lực, nhân giá thô ngày t rồi chuẩn hoá (sai số: HOSE thay đổi KLLH giữa kỳ khi phát hành thêm ≥5 %, không có trong file).
* Free-float/KLLH/cap chỉ đổi tại kỳ review (1/7) và cập nhật quý (4/10, từ 2020); các cập nhật quý 2020–2024 chưa tìm được PDF → trọng số kỳ 2022-01 dùng tới 2022-07 là xấp xỉ.
* KBSV 1/2020 là bản chép lại bảng HOSE ("Nguồn: HOSE"), không có tên công ty; đã khớp 30/30 mã với rổ replay.
* Ngày hiệu lực VN30 kỳ 4/2025 lấy **28/04/2025** (cùng đợt VNDIAMOND 28/04 do KRX go-live 05/05; `index_membership_official_snapshots.json` ghi 2025-05-05).
* `announce_date` = ngày ghi trên PDF/tin HOSE; `close_announce` là giá đóng cửa hôm đó (PDF thường ra sau giờ giao dịch → dùng từ phiên kế tiếp là an toàn).
* Không có VNFINLEAD ngoài 1/2020; VN100/VNMIDCAP/VNALLSHARE/VNSI có trong PDF nhưng chưa dựng trọng số (cần giá thô ~330 mã; chạy `--build` không `--indices`).

## Tái tạo
`.venv/bin/python -m hlbot.data.vn_index_weights --build --indices VN30,VNDIAMOND,VNFINLEAD` (online: SSI ~1 s/mã-cửa sổ, hay timeout 20 s → chạy lại là đủ; `--offline` dùng cache). Thêm kỳ mới: tải PDF vào `index_weights_src/`, thêm entry vào `manifest.json`, build lại.
