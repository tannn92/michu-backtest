# SMC "Protected low → Fib 0.71 + OB → Buy limit 2.5R" — pre-register (2026-12-11, viết TRƯỚC khi có số)

Nguồn: infographic user gửi 11/12 ("Liquidity Sweep = $$$", 6 bước). Mô hình LONG:
1. Cấu trúc tăng; một low chỉ "protected" khi **trước đó quét** low cũ (sweep) **rồi** nến **đóng thân** trên high gần
   nhất (BOS).
2. Low tạo sau đó mà không quét gì = **unprotected** = thanh khoản, sẽ bị lấy trước khi giá đi tiếp.
3. Fib từ protected low (1) tới high (0). Mức 0.71 nằm trong order block. Buy limit @0.71, SL dưới protected low,
   TP tại high → "2.5R, no guessing".

Ghi chú trước khi có số: 2.5R là **hình học** (lời 0,71 / lỗ 0,29 ≈ 2,45R), hoà vốn cần hit ≈ 29% + phí. Câu hỏi
thật: (a) entry có hơn entry ngẫu nhiên **cùng bracket** không, (b) điều kiện **sweep → protected** có thêm gì so với
một pullback fib 0.71 bất kỳ trong cấu trúc tăng không. Tiền lệ trong repo: `liqsweep-2026-10` KILL,
`reversal-confluence-2026-09` 0/201, `quasimodo` outlier mirage. Khác biệt: đây là **mua pullback trong trend**, không
phải bắt đảo chiều; lấy entry limit thật + SL/TP cấu trúc (bản SMC trung thực nhất từng test).

## Data
- **F-4 (primary):** 4h, 73 perp Binance `../prism-2026-09/scratch` (klines + funding), 2020-01-01 → 2026-08-31.
- **F-D (phụ):** 1D, cùng universe/window.
- **F-H (phụ):** 1h, 12 coin `../prism-1h-2026-10/scratch`, 2020-01-01 → 2026-10-17.
- TRAIN = fill ≤ 2023, TEST = fill ≥ 2024. Majors: BTC, ETH, SOL, XRP.

## Định nghĩa cơ giới (LONG; SHORT = mirror, phụ)
- **Swing:** fractal k trái/k phải, cực trị duy nhất trong cửa sổ; swing ở bar j chỉ được *biết* từ bar j+k.
  k primary: F-4 = 5, F-D = 3, F-H = 5. Biến thể F-4 k ∈ {3, 8} = EXPLORATORY.
- **Sweep:** swing low P có giá < swing low liền trước nó.
- **Last high:** swing high gần nhất có index < P.
- **BOS:** bar b đầu tiên sau P có **close** > last high, với low(P+1..b) ≥ P (P chưa thủng), b − P ≤ 100 bar.
  Thoả → P = **protected low**.
- **High (H):** duyệt các swing high sau b theo thứ tự; H hợp lệ nếu là giá cao nhất kể từ P và P chưa thủng tới lúc H
  được xác nhận (H + k).
- **Unprotected low (U):** swing low gần nhất với P < U < H (theo index), U > P, U > swing low liền trước U (không quét
  gì). Bắt buộc **U > E** (giá phải lấy U trên đường về 0.71, như bước 5).
- **E (entry)** = H − 0,71·(H − P). **SL** = P·(1 − 0,001). **TP** = H.
- **Order block:** tồn tại nến giảm (close < open) j, P < j < H, có low_j ≤ E ≤ high_j, và một trong 3 nến sau đóng
  trên high_j (displacement). Primary **có** OB (trung thành); ablation bỏ OB.
- **Đặt lệnh:** tại bar H + k. Nếu low(H+1..H+k) ≤ E thì bỏ (đã qua mức trước khi biết H) — đếm và báo cáo.
- **Lệnh chờ** từ H+k+1; **huỷ** khi: high > H (đỉnh mới → setup mới với H mới, cùng P), low < SL (P thủng),
  hoặc quá 100 bar.
- **Khớp (primary): trade-through** — low < E, khớp tại min(open, E). Biến thể: touch (low ≤ E).
- **Thoát:** bar khớp chỉ được tính SL (nếu low ≤ SL → thua). Từ bar sau: SL/TP; cùng bar chạm cả hai → SL;
  gap qua → khớp tại open. Time-stop 300 bar → close.
- Một vị thế mỗi coin mỗi lúc (setup khớp khi đang có lệnh mở → bỏ, đếm).
- **Chi phí (primary):** taker 5 bps/side cả vào lẫn ra + funding theo side. Biến thể: maker 1,5 vào / TP 1,5 / SL 5.
- **Đơn vị:** net R = (lãi/lỗ % − phí − funding) / (E − SL)/E.

## Null / ablation
- **N-rand (null chính):** mỗi lệnh khớp → 50 bar ngẫu nhiên cùng coin, cùng năm, cùng trạng thái close vs SMA200
  (frame đó); vào ở close, **cùng % SL và % TP** với lệnh thật, cùng luật thoát/phí/funding. lift_rand = R − mean(R_null).
- **N-nosweep (ablation then chốt):** y nguyên máy, nhưng P là **higher low không quét** (P ≥ swing low liền trước).
  lift_sweep = mean R(sweep) − mean R(nosweep).
- **Mức fib:** 0,5 / 0,618 / 0,79 thay 0,71 (mô tả).
- **OB off, U off** (mô tả).
- **CI:** cluster bootstrap theo symbol, 2.000 lần, 95%. Báo cáo thêm bootstrap theo ngày (fill date).

## Tiêu chí (F-4, k=5, LONG, primary fill/chi phí)
- **PARKED (n-blocked)** nếu FULL n < 100 hoặc TEST n < 30.
- **PASS** khi đồng thời:
  1. FULL mean net R > 0, CI symbol dưới > 0;
  2. FULL lift_rand CI symbol dưới > 0;
  3. TEST mean net R > 0 **và** TEST lift_rand > 0;
  4. majors và alts cùng dấu mean net R (majors xét khi n ≥ 20);
  5. lift_sweep > 0 (FULL).
- **KILL-4 (redundant)** nếu 1–4 đạt mà 5 trượt: edge là pullback fib, không phải sweep.
- **KILL** nếu lift_rand FULL CI chứa 0 hoặc ≤ 0, hoặc TEST lift_rand ≤ 0.
- **INCONCLUSIVE:** còn lại.

F-D, F-H, SHORT, k=3/8, fill touch, chi phí maker = nhất quán/EXPLORATORY; PASS ở đó không nâng verdict chính.
Mọi sai lệch so với văn bản này ghi vào `DISCLOSURES.md`.
