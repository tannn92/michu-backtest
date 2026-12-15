# FINDINGS — `vn-flow-fundamental-2026-09` (khối ngoại + BCTC quý trên cổ phiếu VN)

*TEST chạy MỘT LẦN 2026-09-03T13:16Z bởi researcher opus5 (PREREG đóng băng
`78fda809…059c115` lúc 13:03Z, trước mọi số signal→return). Agent bị đứt do lỗi API
500/529 SAU khi TEST + chẩn đoán hậu-TEST (`out_g2_extra.txt` E1-E8) đã chạy xong, TRƯỚC
khi viết file này. **FINDINGS do PM (Fable 5.1) viết từ `out_run.txt`, `results.csv`,
`out_g2_extra.txt`, `DISCLOSURES.md` — không chạy lại, không thêm look.** Panel: top-100
thanh khoản PIT, TRAIN 2009-10→2019-10, TEST 2019-10→2026-08; phí 35bps RT bracket
25/50/70; T+2; trần sàn; null random-quintile 50 seed; zero-line = EW pool cùng thời.*

## 0. HEADLINE

**Trục BCTC (fundamental) là trục dữ liệu KHÔNG-PHẢI-GIÁ đầu tiên của lab có thông tin
thật trên VN: 3/4 look qua BAR-A (value B/M, accruals, gross-profitability), độc lập
với momentum, vol, ngành, tên. Nhưng không look nào thành SỔ mua được: thua VN-Index suốt
TRAIN 2009-2019, maxDD −65…−67%, một nửa TEST đến từ regime 2020-21, DSR fail. Trục KHỐI
NGOẠI theo chiều (mua ròng) = KILL: momentum đội lốt (G2g 445%) và đảo dấu ở TEST.**

| Look | Cơ chế | TRAIN ex-pool / z | TEST ex-pool / z / t | vs Index TEST | BAR-A | BAR-B | Verdict |
|---|---|---|---|---|---|---|---|
| A1 net-flow 60d/ADV | ngoại = smart money | +7.9% / 3.9 | −1.5% / 0.9 / −0.5 | −2.5% | 1/4 | 1/4 | **KILL** type 4 (mom) + đảo dấu |
| A2 persistence 20d | dòng dai dẳng | +1.6% / 1.7 | −3.4% / 0.2 / −1.0 | −4.4% | 1/4 | 0/4 | **KILL** type 1 |
| A3 flow-surprise 5d | tin mới | +5.4% / 3.0 | +2.7% / 2.4 / 0.7 | +1.7% | 4/4 | 2/4 | signal-only, **chết phí** (15×/yr; 70bps → −0.05%) type 2 |
| B1 F-score | chất lượng 9 tín hiệu | +9.3% / 3.9 | +3.0% / 1.1 / 0.9 | +0.5% | 2/4 | 2/4 | **KILL** type 1 (TEST ≈ null) |
| B2 GP/Assets | profitability | +6.9% / 2.5 | +7.1% / 2.6 / 1.4 | +4.0% | 4/4 | 3/4 | **TRANSFERS-AS-SIGNAL** |
| B3 B/M value | giá trị | +9.4% / 3.3 | **+14.9% / 4.0 / 3.7** | +14.8% | 4/4 | 3/4 | **TRANSFERS-AS-SIGNAL** (mạnh nhất) |
| B4 accruals (thấp) | chất lượng lợi nhuận | +3.5% / 1.5 | +10.1% / 2.9 / 2.8 | +7.4% | 4/4 | 3/4 | **TRANSFERS-AS-SIGNAL** |
| C GP/A × flow | ngoại mua + chất lượng | +7.9% / 3.4 | −1.3% / 0.6 / −0.4 | −5.4% | 1/4 | 1/4 | **KILL** type 1 (flow kéo chết) |

BAR-B fail chung của B2/B3/B4: **B1 (vs VN-Index phải > 0 ở TRAIN)** — cả ba ÂM vs index
2009-2019 (−3.0 / −7.2 / −6.8%) — và **B4 DSR** (B3: 0.33 @ n=8, 0.08 @ n=16; 7j).
Mirror của B2/B3/B4 đều âm mạnh (B3 mirror TEST −16.6%, z −3.9) → hiệu ứng ĐỐI XỨNG, không
phải may mắn một phía.

## 1. B3 value — vì sao tin là THÔNG TIN, và vì sao vẫn không phải SỔ

**Sạch trên mọi trục giết quen thuộc của lab:**
- Không phải momentum: G2g price-control tái tạo **−44%** (dấu ngược), rank-corr mom252 −0.19;
  neutralize mom/size/attention TEST vẫn **+14.3%**.
- Không phải low-vol đội lốt: overlap low-vol quintile 18% = high-vol 18%; residualised vol126
  TEST **+15.6%** (E5). Không phải bet ngân hàng: tỷ trọng tài chính 21.7% vs pool 17.8%,
  non-financial-only TEST +11.5% (E3). Không phải 1-2 tên: bỏ 5 tên giữ nhiều nhất khỏi pool
  TEST **+15.2%** (E4).
- Robust phí/độ trễ/universe: 70bps +14.6%, delay+1 +16.4%, top-60 +11.0%, top-150 +17.0%,
  tercile +13.0%, lag pháp định cho mọi kỳ (V11) +15.6% (đổi phương pháp PIT 2018 KHÔNG tạo
  ra kết quả). Crash-strip vs null-strip z **+3.6** (7g).

**Nhưng như một cuốn sổ (E6, tiền thật 100 triệu, luật 7h):**

| | CAGR | Sharpe | maxDD | 100tr → | VN-Index |
|---|---|---|---|---|---|
| TRAIN 2009-2019 | **+2.7%** | 0.23 | **−66.4%** | 131tr | +8.1%, −46%, 222tr |
| TEST 2019-2026 | +24.3% | 0.87 | −66.9% | 445tr | +9.5%, −40%, 186tr |
| FULL 2009-2026 | +10.8% | 0.50 | −66.9% | 585tr | +8.6%, −46%, 414tr |

- **Thua index 10 năm liền** rồi mới thắng: không người nào giữ được kỷ luật đó.
- **Regime 2020-21 = một nửa TEST** (E1: full +14.0% → ex-2020&21 **+6.3%**); năm dương 5/8.
- maxDD −67%: rổ 20 mã EW top-100 thanh khoản mang toàn bộ beta nhỏ-vừa của VN (2018-2020 và
  2022). B4 giống hệt về hình (ex-2020&21 +3.0%, DD −64.5%). B2 ổn định nhất theo năm
  (ex-2020&21 +7.6%) nhưng yếu nhất (TRAIN CAGR −1.1%).

## 2. Trục khối ngoại — cái CHẾT và cái lộ ra

- **Chiều dòng tiền (mua ròng) không có thông tin OOS.** A1 TRAIN đẹp (z 3.9) nhưng G2g:
  control giá thuần tái tạo **445%** → khối ngoại mua ròng ≈ mã đang tăng. TEST đảo dấu:
  mirror (mã ngoại BÁN ròng) +6.8%, z 3.8 — ngoại bán ròng VN ròng rã 2020-2024 và mã bị bán
  lại chạy (retail mua). Đây là regime, không phải cơ chế.
- **E2 (quarantined, look mới sau khi thấy kết quả): ĐỘ LỚN tham gia của ngoại, không phải
  chiều.** |flow| cao: TRAIN +11.4% / TEST +7.3%; |flow| thấp (mã ngoại bỏ qua): −8.5% /
  −7.9%. Cùng dấu 2 nửa, không phải nội dung đã khai → cần PREREG riêng; confound đầu tiên
  phải loại: |flow|/ADV cao ≈ mã trong rổ ETF/room-eligible ≈ size lớn (R3 logmcap).
- Room (A4) chưa dùng được làm moderator có ý nghĩa (không trong bảng verdict).

## 3. Zero-line và null (7g)

Null random-quintile TEST sau crash-strip: −4.8…−7.6%/yr (rổ 20 mã ngẫu nhiên thua pool);
đọc B3 "+14.9% vs pool" tức là +20pp trên null. Zero-line VN từ graveyard-transfer
(−3.3…−3.8%) tái hiện ở đây.

## 4. Verdict tổng và adjudication PM

- **B3/B4/B2: TRANSFERS-AS-SIGNAL, PARKED-PROMISING** — thông tin thật, độc lập với mọi
  factor giá đã có, đối xứng; KHÔNG phải sổ vì (i) thua index 10 năm, (ii) DD −65%, (iii)
  DSR fail ở n=8. Đường lên duy nhất = **campaign mới có PREREG**: composite value+accrual+
  GP/A (E7 quarantined: TEST +12.7% vs pool, +9.8% vs index, Sharpe 0.75, DD −62%) **kết hợp
  overlay SMA200 chỉ số (franchise)** để cắt DD, chấm bằng tiền vs mua-giữ ETF, DSR n đúng.
- **A1/A2/C: KILL** (graveyard). **A3: signal-only, chết phí** — chỉ sống nếu nhập vào sổ có
  sẵn như bộ lọc thời điểm mua.
- **B1 F-score: KILL** trên VN (TEST ≈ null) — chất lượng "9 tín hiệu" kém hơn 2 thành phần
  đơn lẻ (accruals, GP/A) của chính nó.
- **Lead quarantined**: foreign participation |flow| (E2).

## 5. Chỗ QA nên soi (từ DISCLOSURES + PM)

1. 43 mã delisted được bổ sung dữ liệu TRƯỚC freeze (D§1) — survivorship đã xử lý; 1/475
   mã vẫn thiếu khối ngoại.
2. Lịch sử khối ngoại bị cắt theo sàn hiện tại: phủ 59-81% giai đoạn 2009-2017 → TRAIN trục
   A yếu hơn TEST về dữ liệu; verdict A đọc kèm V12.
3. `publish_date` chỉ từ 2018Q1, đổi phương pháp gần ranh TRAIN/TEST — V11 (lag pháp định
   toàn mẫu) cho B3 +15.6% → không phải nguồn kết quả.
4. E2/E7 là look SAU khi thấy kết quả — không được dùng làm bằng chứng, chỉ định hướng PREREG.
5. FINDINGS do PM viết sau khi agent đứt; mọi số trích nguyên từ output đã chạy, không có
   phép tính mới ngoài đọc bảng.

## 6. CHO CHỦ TÀI KHOẢN (tiếng Việt, nghiên cứu — KHÔNG phải khuyến nghị mua bán)

**Câu trả lời ngắn:** đây là lần đầu tiên lab thấy một tín hiệu KHÔNG phải giá có thông tin
thật trên cổ phiếu VN: **cổ phiếu RẺ theo sổ sách (B/M cao), lợi nhuận SẠCH (accruals thấp =
lợi nhuận đi kèm tiền mặt), và SINH LỜI trên tài sản cao** — mỗi thứ, riêng lẻ, chọn ra
được nhóm cổ phiếu thắng phần còn lại của rổ 100 mã thanh khoản 7-15 điểm %/năm giai đoạn
2019-2026, và nhóm ngược lại (đắt, lợi nhuận "giấy", kém sinh lời) thua đúng bấy nhiêu.

**Nhưng đừng đem tiền vào nguyên xi, vì ba lý do đã đo:**
1. Rổ "rẻ" **thua VN-Index suốt 2009-2019** (2,7%/năm so với 8,1%). Mười năm. Người thường
   bỏ cuộc sau hai.
2. **Sụt tối đa −66%** (VN-Index −46%). Rổ 20 mã vừa-nhỏ ăn trọn mọi cú sập.
3. Một nửa thành tích 2019-2026 đến từ **hai năm 2020-2021**; bỏ hai năm đó còn +6%/năm so
   với rổ (vẫn dương, nhưng khiêm tốn).

**Cách dùng hợp lý cho tài khoản spot** (chưa được kiểm chứng như một hệ thống, chỉ là luật
lọc):
- Khi chọn cổ phiếu để giữ, ưu tiên mã **B/M cao trong ngành**, **lợi nhuận có dòng tiền
  đi kèm** (CFO ≥ lợi nhuận), **lợi nhuận gộp/tổng tài sản cao**; tránh mã đắt và lợi nhuận
  không ra tiền.
- **Khối ngoại mua ròng KHÔNG phải tín hiệu mua**: nó chỉ là "mã đang tăng"; 2020-2024 mã bị
  ngoại bán ròng còn chạy tốt hơn. Đừng đọc bảng "NN mua ròng" như lời khuyên.
- **F-score tổng hợp không tốt hơn hai thành phần đơn lẻ** trên VN.
- Phần cắt lỗ/giảm sụt phải đến từ chỗ khác (ví dụ overlay SMA200 trên chỉ số) — đó là
  campaign kế tiếp nếu anh muốn.
