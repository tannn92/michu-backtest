# NOTES — frontier-survey-2026-08 (nguyên liệu + phát hiện phụ)

*Ghi chú làm việc cho `AGENDA-v2-PROPOSAL.md`. Không có phép tính nào. Mục đích: PM kiểm chứng
được mọi khẳng định trong đề xuất, và ghi lại 5 mâu thuẫn/quan sát hạ tầng phát hiện khi đọc —
những thứ này là việc của S1/PM, không phải kết luận nghiên cứu.*

## 1. Đã đọc (nguyên liệu)

`alpha-lab/ARCHITECTURE.md` · `alpha-lab/DATA.md` · `alpha-lab/AGENDA.md` ·
`alpha-lab/PREREG-CHECKLIST.md` · `registry/GRAVEYARD.md` (toàn bộ 38 dòng corpse) ·
`registry/ALPHA-INDEX.md` · `registry/FORWARD-MONITORS.md` ·
`alpha-factory-2026-08/CAMPAIGN-SUMMARY.md` · `alpha-factory-2026-08/ohlc-geometry/FINDINGS.md` ·
`alpha-factory-2026-08/interactions/FINDINGS.md` · `crash-event-2026-08/FINDINGS.md` ·
`h08-funding-spread-2026-08/FINDINGS.md` · `opus5-sweep-2026-08/hl-forward-collectors/README.md` ·
(qua subagent, đọc đầy đủ) `weekly-horizon-2026-08/FINDINGS.md` · `alpha-lab/phase-lens/FINDINGS.md` ·
`h22-mom-structure-2026-08/FINDINGS.md` · `alpha-lab/alpha_lib.py` ·
`hl-native-panel-2026-08/*` · `hl-xsmom-2026-08/*` · `hl-universe-factors-2026-08/PREREG.txt`.

## 2. Sự kiện dữ liệu dùng làm căn cứ (kiểm chứng được)

| Khẳng định trong đề xuất | Nguồn |
|---|---|
| Panel Binance 684 file / 678 sym thực nhận, 2019-09→2026-08-26, survivorship-free | `listing-drift/scratch/klines_1d/` (684 file), docstring `alpha_lib.py` |
| TRAIN 2021-01-01..2023-12-31 / TEST 2024-01-01..hết panel; cost 6.5bps/side; PIT top-50 ADV30 shift-1; tercile L/S EW gross 1.0 | hằng số `alpha_lib.py` |
| `alpha_lib.load_panel` **chỉ** đọc daily klines (o/h/l/c/vol/qvol/trades) — không funding/OI/book | `alpha_lib.py` |
| **232/684 perp KHÔNG có cặp spot Binance; 452 có, kèm ngày spot-list** | `listing-drift/scratch/spot_first.json` (đếm key, không tính toán gì khác) |
| HL panel 175 coin dùng được, 2023-02-26→2026-08-30; chỉ ATOM/BTC/ETH về tới ngày đầu | `hl-native-panel-2026-08/FINDINGS.md` + `coverage.csv` |
| T2: mom7 HL top-30 = +0.59 full / +0.81 từ 2024, Binance đối chứng ~0 | `hl-native-panel-2026-08/FINDINGS.md` |
| hl-xsmom: bỏ 9 coin HL-only → +1.202 (vs +1.205); bỏ coin <120d → +1.031; DSR 0.001 @n=283; crash-strip +0.068 | `hl-xsmom-2026-08/FINDINGS.md` |
| Listing drift HL: n=163, median CAR[0,120] −25.8% (Binance −14.9%) | `hl-native-panel-2026-08/FINDINGS.md` T3 |
| Cost drag 7-19%/yr @turnover 100-300%/yr; F1_H1 turnover ~482x/yr ⇒ drag ~−0.63 Sharpe/yr | `CAMPAIGN-SUMMARY.md`, `h22-mom-structure-2026-08/FINDINGS.md` |
| crash-strip ≤ 0 ở 23/24 look H28 | `weekly-horizon-2026-08/FINDINGS.md` |
| Nhóm turnover-cao 130-250x/yr (weekly = cost relief, Δgross âm 4/5) vs nhóm structural 34-49x/yr (Δgross +0.15..+0.67) | `weekly-horizon-2026-08/FINDINGS.md` |
| REF_mom7 / REF_lowvol20 dao động ±1.5 Sharpe qua band halving | `alpha-lab/phase-lens/FINDINGS.md` §3 |
| H08: short coin HL-funding-cao thu funding nhưng mất ~2× bên giá | `h08-funding-spread-2026-08/FINDINGS.md` §4 |
| Cost model Tier-2 = taker 4.5 / maker 1.5 / slip 2.0 bps | `ARCHITECTURE.md` §D |
| Sweep-wide multiplicity hiện ~312 | `hl-universe-factors-2026-08/PREREG.txt` |
| `ctx` có `funding, open_interest, premium, oracle_px, mark_px, mid_px, day_ntl_vlm, impact_bid, impact_ask, max_leverage` cho 176 coin/5 phút | schema file `data_store/hl_forward/ctx/all/20260826.parquet` + `hl-forward-collectors/README.md` |
| `effort/` = BTCUSDT CVD+OI+funding 4h/1d, 2020-05→2026-09 | `DATA.md` §2 |
| HL không có liquidation feed công khai; heuristic zero-hash ≈20% print ⇒ không dùng được | `hl-forward-collectors/README.md` |

## 3. Năm quan sát hạ tầng — việc của S1/PM, không phải kết luận nghiên cứu

1. **`hl_forward` local chỉ có 1 ngày (2026-08-26), toàn bộ là artifact smoke-test** (`--once` /
   `--seconds 45`): ctx 352 dòng = 176 coin × 2 poll; l2 = 1 snapshot/coin cho 13 coin; trades =
   432 print trong ~52 giây cho BTC/ETH/SOL. Việc thu thật chạy **trên box** (data_store không rsync).
   ⇒ **Không ai xác nhận được từ máy local rằng collector trên box đang chạy và đang lớn dần.**
   Đề nghị: một health-check định kỳ báo số dòng/ngày về, nếu không thì rủi ro "tưởng đang thu,
   3 tháng sau mới biết là không" là rất thật — và không backfill được.
2. **Mâu thuẫn danh sách coin của `trades`:** `DATA.md` §3 ghi "BTC ETH SOL"; `hl-forward-collectors/README.md`
   ghi 13 coin (~0.8M trade/ngày). Chênh lệch này quyết định F14/F16/F17 có làm được cross-section
   hay không. **Cần S1 xác minh cấu hình thật trên box và sửa tài liệu.**
3. **`hl_forward` không có entry nào trong `data_store/_manifest.jsonl`** (manifest lần cuối
   2026-07-01) ⇒ store forward đứng ngoài hệ provenance.
4. **`impact_bid`/`impact_ask` trong ctx chưa ai dùng.** Đây là "chi phí để giao dịch một notional"
   do chính HL báo, cho **176 coin mỗi 5 phút**, và nó **không phụ thuộc collector L2 đang tắt**.
   Là nguyên liệu trực tiếp cho mô hình cost per-coin (M1), cho H33 capacity, và là một đại lượng
   thanh khoản **không dẫn xuất từ price/volume** (khác Amihud). Xem F13.
5. **Chênh nhỏ giữa tài liệu (không phải lỗi, chỉ nên thống nhất):** ngày bắt đầu monitor M7 ghi
   "2026-09" ở `FORWARD-MONITORS.md` nhưng "2026-08-30" trong `hl-xsmom/FINDINGS.md`; docstring
   `alpha_lib` nói panel 684 sym còn thực nhận 678. Cả hai đều vô hại nhưng nên chốt một số.

## 4. Một quan sát về T2 mà PM nên biết trước khi dựa vào nó (đã có trong FINDINGS, nhắc lại vì F1 dựa vào)

Con số đối chứng Binance của T2 (**+0.22 full / +0.03 từ 2024**) **chỉ xuất hiện trong văn bản
FINDINGS**; `transfer_check.py` chỉ tính phía HL và in chuỗi hardcode `(Binance ref ~+0.1)`;
`results.csv`/`out_run.txt` không có dòng mom7 Binance. ⇒ **Counterfactual không tái lập được từ
artifact đã commit.** F1 vì vậy **phải tự tính lại số đối chứng Binance trong harness của mình**
như bước đầu tiên, chứ không được trích lại con số đó. Đây không phải cáo buộc sai sót — chỉ là
lý do kỹ thuật để F1 không xây trên một số chưa có artifact.

## 5. Ranh giới tôi tự đặt cho tài liệu này

- Không chạy backtest, không đọc/ghi dữ liệu giá, không chạy git.
- Chỉ viết trong `research/frontier-survey-2026-08/`.
- Không trích số liệu từ paper học thuật; chỉ tên/tác giả/năm + kết luận định tính, kèm mức
  chắc chắn ở §10 của đề xuất.
- Mọi đề xuất đều phải qua G0→G5 như thường; tài liệu này **không** cấp verdict nào và không
  đề nghị đổi bất kỳ config live nào (F20 đề xuất **shadow-mode rủi ro-0** trước, và nói rõ việc
  đổi execution path thật cần S3 Risk + user duyệt).
