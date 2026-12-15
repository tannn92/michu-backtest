# AGENDA v2 — ĐỀ XUẤT (campaign `frontier-survey-2026-08`)

*Foundation Analyst / phó Research Director, 2026-08-30. **Đây là ĐỀ XUẤT, không phải verdict.**
Không có phép tính nào được chạy cho tài liệu này — 0 backtest, 0 look, 0 số mới. Mọi con số
trích trong đây đều là số ĐÃ CÓ trong registry/FINDINGS của Lab, có đường dẫn kèm theo.
Sản phẩm = danh mục hypothesis cho quý tới (2026-09 → 2026-12), lọc qua GRAVEYARD hiện hành
và tài sản dữ liệu thực tế.*

**Quy ước đọc:**
- `[ĐÃ BIẾT]` = kết quả đã đo trong repo này, có file dẫn chứng.
- `[LIT]` = kết quả đã công bố trong tài liệu học thuật — tôi ghi tên/tác giả/năm theo trí nhớ,
  **không trích số liệu cụ thể từ paper**. Mỗi trích dẫn có mức tin cậy ở §10.
- `[SPEC]` = suy đoán của tôi, chưa ai đo, không có paper chống lưng.
- Không mục nào trong tài liệu này là alpha. Tất cả đều phải qua G0→G5 như ARCHITECTURE §E.

---

## §0. TÓM TẮT MỘT TRANG

Lab đã đo và đóng một biên giới thật: **XS daily trên feature dẫn xuất từ price/volume, trên
rổ PIT top-50 ADV của Binance perp, là bão hoà** (134 look alpha-factory + 24 look H28 +
36 look H22 + 544 look phase-lens, 0 alpha triển khai được). Kết luận đó vững.

Nhưng nó vững **có điều kiện**, và điều kiện quan trọng nhất chưa bao giờ được thay đổi:
mọi look đều chạy trên **một định nghĩa universe duy nhất (top-50 ADV Binance), một cấu trúc
sổ duy nhất (tercile L/S EW gross 1.0), một mô hình chi phí duy nhất (6.5bps/side phẳng),
một tốc độ giao dịch duy nhất (rebalance mỗi N ngày)**. Bốn hằng số thiết kế đó chính là bốn
biến điều tiết (moderator) mà tài liệu học thuật nói là quyết định nhất đối với việc một
anomaly sống hay chết.

Và Lab **đã tình cờ chứng minh điều này rồi**: đổi universe từ "top-50 ADV Binance" sang
"top-30 ADV HL-native" biến mom7 từ ≈0 thành +0.59 (+0.81 từ 2024)
(`hl-native-panel-2026-08/FINDINGS.md` T2), và hl-xsmom xác nhận hiệu ứng nằm ở **CẤU TRÚC RỔ**
chứ không phải ở coin HL-only (bỏ 9 coin HL-only → +1.202 vs +1.205) và không phải listing-drift
(bỏ coin <120d → +1.031) (`hl-xsmom-2026-08/FINDINGS.md`). Đó không phải một alpha (DSR 0.001,
peeked, trần FORWARD-WATCH) — nhưng nó là **bằng chứng nội bộ rằng biến universe là biến sống-chết**,
và nó chưa từng được test một cách sạch trên panel dài.

Agenda v2 vì vậy có bốn trục, xếp theo giá trị kỳ vọng:

| Trục | Ý tưởng lõi | Lý do |
|---|---|---|
| **I. Moderator** | Test lại 4 hằng số thiết kế (universe tier, cấu trúc sổ, mô hình cost, tốc độ trade) trên danh sách tín hiệu ĐÓNG BĂNG | Có thể **làm tăng giá trị của 700+ look đã chạy** thay vì thêm look mới. Rẻ nhất, thông tin cao nhất |
| **II. Cấu trúc / limits-of-arbitrage** | Sự kiện và ràng buộc phi-giá: không có spot để arb, unlock nguồn cung, listing, tuổi coin | Cơ chế phi-giá = trực giao với toàn bộ graveyard theo cấu tạo |
| **III. Venue-native HL** | HLP vault inventory, funding-stamp hàng giờ, impact price, OI flush, địa chỉ đối ứng | Dữ liệu **không nơi nào khác có free**; không backfill được → mỗi ngày trễ là mất vĩnh viễn |
| **IV. Execution** | Passive-first + đo fill thật; micro-price; toxicity gate | Meta-conclusion của chính Lab: *cost là kẻ giết số 1 (drag 7-19%/yr)*. Giảm 30-50% cost > mọi tín hiệu mới có xác suất tìm được |

**Top-3 khuyến nghị:** F1 (liquidity-tier moderator), F9 (bật collector HLP-vault **hôm nay**),
F20+F14 (lane execution trên sổ live). Chi tiết §7.

---

## §1. NĂM SỰ THẬT XUẤT PHÁT (tất cả đều `[ĐÃ BIẾT]`)

1. **XS daily price/volume bão hoà trên top-50.** 10 family trực giao, 134 look, 0 PASS,
   1 FORWARD-ONLY (`alpha-factory-2026-08/CAMPAIGN-SUMMARY.md`).
2. **Cost giết ở tần suất ngày.** 6.5bps/side × turnover 100-300%/yr → drag 7-19%/yr.
   Trường hợp bệnh lý: F1_H1 turnover ~482x/yr → drag ~−0.63 Sharpe/yr **không đổi**, đủ để
   làm cả hai chiều net-âm (`h22-mom-structure-2026-08/FINDINGS.md`).
3. **crash-strip là công tắc giết hiệu quả nhất của Lab** — 23/24 look H28 có crash-strip ≤ 0
   (`weekly-horizon-2026-08/FINDINGS.md`). Xem cảnh báo phương pháp ở **M2**: công tắc này
   KHÔNG trung lập với dấu skew của cơ chế.
4. **Weekly không phải phép màu.** Nhóm turnover-cao (130-250x/yr): weekly chỉ mua *cost relief*,
   Δgross ÂM 4/5 → tín hiệu tự phân rã. Nhóm structural turnover-thấp (34-49x/yr): có
   horizon-effect gross THẬT (+0.15..+0.67) nhưng chết vì TRAIN-âm + crash-strip (H28).
5. **Phase là có thật nhưng chưa bankable.** Ngay cả REF_mom7 và REF_lowvol20 dao động ±1.5
   Sharpe qua các band halving (`alpha-lab/phase-lens/FINDINGS.md` §3). Panel chỉ phủ ~1.3 chu kỳ
   → mọi verdict phase-local là FORWARD-ONLY theo cấu tạo, không có đường tắt.

**Một sự thật hạ tầng ít được nhắc:** `alpha_lib.load_panel` chỉ đọc **daily klines**
(o/h/l/c/vol/qvol/trades). Funding, OI, orderbook, dữ liệu intraday **chưa bao giờ đi qua
harness chuẩn** — H08 và hl-xsmom phải tự vá `book_returns` cục bộ. Nghĩa là "biên giới đã
đóng" thực chất là "biên giới của **một loại dữ liệu duy nhất** đã đóng". Xem **M4**.

---

## §2. TÀI LIỆU HỌC THUẬT NÓI GÌ VỀ CÁC KẾT QUẢ ÂM CỦA LAB

*(Mục bắt buộc theo yêu cầu. Mục tiêu: kiểm tra xem các kill của Lab là **nhất quán với
kiến thức đã công bố** hay là dấu hiệu harness sai — và literature chỉ ra chỗ nào còn lại
cho một người chơi nhỏ.)*

### 2.1 "XS daily bão hoà" — NHẤT QUÁN, và đúng chỗ dự đoán được

- `[LIT]` **McLean & Pontiff (2016, JF), "Does academic research destroy stock return
  predictability?"** — lợi nhuận anomaly suy giảm mạnh sau khi công bố, và suy giảm mạnh nhất
  ở nhóm cổ phiếu thanh khoản cao, dễ arbitrage.
- `[LIT]` **Chordia, Subrahmanyam & Tong (2014)** — anomaly yếu đi theo thời gian đúng ở nơi
  thanh khoản và hoạt động giao dịch tăng.
- `[LIT]` **Shleifer & Vishny (1997, JF), "The limits of arbitrage"** — mispricing tồn tại ở
  nơi vốn arbitrage KHÔNG vào được, không phải ở nơi nó vào được.
- `[LIT]` Về crypto cụ thể: **Liu, Tsyvinski & Wu (2022, JF), "Common risk factors in
  cryptocurrency"** tìm thấy factor market/size/momentum — nhưng trên một **cross-section
  rộng, phần lớn là coin nhỏ, giai đoạn ~2014-2020, thị trường SPOT**. Ngược lại
  **Grobys & Sapkota (2019, Economics Letters)** KHÔNG tìm thấy momentum trên mẫu ~140 crypto.
  Hai kết quả này không mâu thuẫn nếu momentum crypto là hiện tượng của **đuôi nhỏ/kém thanh khoản**.

→ **Đọc:** Lab đo góc **được arbitrage nhiều nhất** của crypto (top-50 ADV perp của sàn perp
lớn nhất, 2021-2026, thời kỳ hậu-ETF đầy vốn tổ chức). Literature dự đoán chính xác kết quả
0/134 ở đó. Kill của Lab **không phải bằng chứng "crypto không có alpha XS"**; nó là bằng chứng
"crypto không có alpha XS **ở tier thanh khoản Lab đang đứng**". Chính T2/M7 của Lab
(mom7 ≈0 trên rổ Binance top-50 → +0.59/+0.81 trên rổ HL top-30) là quan sát nội bộ khớp với
đọc này. **Đây là lý do F1 là khuyến nghị số 1.**

Phản biện phải ghi cho công bằng: `[LIT]` **Hou, Xue & Zhang (2020, RFS), "Replicating anomalies"**
lập luận ngược — rất nhiều anomaly equity BIẾN MẤT khi xử lý microcap đúng cách (value-weight,
loại microcap), tức "premium ở tier nhỏ" một phần là artifact của equal-weighting. Kết hợp với
`[LIT]` **Novy-Marx & Velikov (2016, RFS), "A taxonomy of anomalies and their trading costs"**
(nhiều anomaly không sống nổi chi phí), suy ra: **câu hỏi ở tier thấp là câu hỏi CHI PHÍ, và nó
đo được**. Vì thế F1 bắt buộc phải đóng băng mô hình cost TRƯỚC (M1), và báo cả EW lẫn
liquidity-weighted.

### 2.2 "Funding đã được định giá" — NHẤT QUÁN, và là kết quả đáng mừng về mặt harness

H08 đo được: short coin HL-funding-cao thu ~15-33% funding tích luỹ nhưng mất **~2× số đó bên giá**
(`h08-funding-spread-2026-08/FINDINGS.md` §4). Đây đúng là chữ ký của một **risk premium được
định giá đúng**, không phải mispricing. Nhất quán với:
- `[LIT]` lý thuyết định giá perpetual futures: funding là giá cân bằng của mất cân đối cầu;
  ở venue mà short không bị ràng buộc và có desk basis hoạt động, nó phải gần fair.
- `[ĐÃ BIẾT]` chính Lab đã đo cash-and-carry hậu-ETF là marginal (memory `carry-basis-feasibility`).

→ **Đọc:** funding-as-level chết vì **cơ chế đã bị arbitrage**, không phải vì đo sai. Suy ra hệ quả
kiểm chứng được: funding chỉ có thể mang thông tin ở nơi **KHÔNG arbitrage được** (không có spot,
không có borrow). Đó là F5 — và là lý do duy nhất tôi dám đề nghị mở lại họ funding sau luật 3-strike.

### 2.3 "Dump continues / không có bounce" — CHỖ CÓ VẺ MÂU THUẪN, thực ra là chỗ CHƯA TEST

Short-term reversal là một trong những anomaly lâu đời nhất trong equity
(`[LIT]` **Jegadeesh (1990, JF)**, **Lehmann (1990, QJE)**). Lab lại tìm thấy 3 lần độc lập rằng
crypto **tiếp diễn**: dump-on-volume, down-streak, và event-study post-crash
(ISOLATED −8.6%/10d, `crash-event-2026-08/FINDINGS.md`).

Mâu thuẫn tan biến khi tách **information** khỏi **price pressure**:
- `[LIT]` **Campbell, Grossman & Wang (1993, QJE)** — chỉ những cú giá **do cầu thanh khoản**
  mới đảo chiều; cú giá do thông tin thì tiếp diễn. Volume một mình KHÔNG phân biệt được hai loại.
- `[LIT]` **Coval & Stafford (2007, JFE), "Asset fire sales"** — dòng tiền BỊ ÉP tạo áp lực giá
  và áp lực đó đảo chiều.
- `[LIT]` **Nagel (2012, RFS), "Evaporating liquidity"** — lợi nhuận của việc cung cấp thanh khoản
  (tức reversal) tăng vọt trong trạng thái căng thẳng, gần 0 ngoài trạng thái đó.

→ **Đọc:** cả ba kill của Lab đều điều kiện hoá trên **giá + volume**, tức trộn lẫn hai loại cú sốc.
Trong perp, cú giảm coin-specific thường LÀ tin xấu thật (exploit, delist, unlock, đội ngũ) → tiếp diễn,
đúng như Lab đo. Nhưng Lab **chưa bao giờ điều kiện hoá trên chữ ký FLOW BỊ ÉP** (OI sụp đồng thời với
giá — chữ ký deleveraging), vì lịch sử OI không mua được (DATA.md §2). Đó là F12, và nó không phải
biến thể corpse: nó thay biến điều kiện từ "giá+volume" (proxy) sang "OI" (đại lượng vị thế bị ép).

### 2.4 "Short-side chết / BAB âm" — NHẤT QUÁN, và Lab đã tự tìm ra cơ chế đúng

- `[LIT]` **Stambaugh, Yu & Yuan (2012, JFE), "The short of it"** — trong equity, phần lớn lợi nhuận
  anomaly nằm ở chân SHORT, **chính vì** short bị ràng buộc (chi phí borrow, cấm short).
- `[LIT]` **Frazzini & Pedersen (2014, JFE), "Betting against beta"** — BAB được **suy ra từ**
  ràng buộc đòn bẩy: nhà đầu tư không vay được thì bid up tài sản beta cao.

Perp xoá cả hai ràng buộc: ai cũng short được, ai cũng đòn bẩy 20-50× được. → nguồn của premium
biến mất, trong khi **đuôi phải (squeeze) vẫn còn nguyên**. Đây chính xác là cái Lab đo:
BAB neutralized ÂM cả hai chiều (`alpha-factory/beta-structure`), listing-drift SHORT chết vì
COAI squeeze 60× (`opus5-sweep/listing-drift`). Ghi công: nhận định "perp không có leverage
constraint" trong GRAVEYARD dòng beta-structure là một suy luận cơ chế đúng chuẩn literature.

→ **Hệ quả thiết kế, chưa ai khai thác:** nếu chân short cá biệt chỉ mang rủi ro đuôi phải mà không
mang premium, thì **cấu trúc sổ tercile L/S trên tên riêng lẻ là lựa chọn tệ** cho crypto perp.
Thay bằng **long-basket + short INDEX (hedge beta bằng rổ EW/BTC)**: giữ dollar/beta-neutral,
bỏ rủi ro đuôi phải idiosyncratic. Đó là F2 — và nó áp dụng lại được cho toàn bộ graveyard.

### 2.5 "MAX / lottery không tái hiện" — NHẤT QUÁN với điều kiện biên của hiệu ứng gốc

`[LIT]` **Bali, Cakici & Whitelaw (2011, JFE), "Maxing out"** và `[LIT]` **Kumar (2009, JF),
"Who gambles in the stock market?"** — hiệu ứng lottery tập trung ở cổ phiếu **nhỏ, kém thanh khoản,
retail nắm giữ**. Lab test MAX/skew/ivol trên **top-50 ADV** — tức đúng nhóm mà literature nói
hiệu ứng KHÔNG có. higher-moments 0/6 là kết quả *dự đoán được*, không phải bằng chứng bác bỏ.
→ Lại quy về F1.

### 2.6 Literature nói gì còn lại cho người chơi NHỎ

Bốn nhóm, khá thống nhất giữa các nhánh tài liệu:

1. **Ngách bị ràng buộc capacity** — nơi vốn arbitrage không vào vì quá nhỏ so với chi phí vận hành
   của họ, nhưng thừa lớn so với sổ $10k-$100k (Shleifer-Vishny; McLean-Pontiff). → F1, F5, F6.
2. **Dòng tiền cơ học / cấu trúc, có lịch** — settlement, rebalance, expiry, unlock, forced
   deleveraging. `[LIT]` Shleifer (1986) & Harris-Gurel (1986) *demand curves slope down*;
   `[LIT]` Field & Hanka (2001, JF) *lockup expiration*; `[LIT]` Coval-Stafford (2007).
   Đây là loại alpha **không cạnh tranh bằng tốc độ**, chỉ cần biết lịch. → F7, F10, F11, F12.
3. **Execution / cung cấp thanh khoản có chọn lọc** — `[LIT]` Cont, Kukanov & Stoikov (2014)
   order-flow imbalance; `[LIT]` Stoikov (2018) micro-price; `[LIT]` Glosten-Milgrom (1985)
   adverse selection; `[LIT]` Nagel (2012). Vốn yêu cầu nhỏ, horizon giây-phút chứ không phải
   micro giây (nên bot REST/WS còn cửa), và nó **cải thiện mọi thứ khác Lab từng deploy**. → F14, F16, F20, F21.
4. **Dữ liệu thật sự mới** — `[LIT]` **Boehmer, Jones, Zhang & Zhang (2021, JF), "Tracking retail
   investor activity"** cho thấy chỉ cần *nhận dạng được nhóm giao dịch* đã đủ tạo predictability.
   HL cho Lab thứ mà TAQ không cho: **danh tính bền vững của cả hai bên mọi print**. Đây là tài sản
   dữ liệu độc nhất của Lab. → F17, F18, F9.

**Tổng hợp 6 câu (bản gửi PM):** Các kill của Lab **nhất quán với literature**, và literature còn
giải thích được *vì sao* chúng chết — XS daily bão hoà ở đúng góc thanh khoản cao mà McLean-Pontiff
và Shleifer-Vishny dự đoán vốn arbitrage sẽ dọn sạch; funding-carry chết vì nó là một risk premium
được định giá đúng ở venue không có ràng buộc short; chân short và BAB chết vì perp **xoá bỏ chính
ràng buộc** sinh ra premium ở equity (Stambaugh-Yu-Yuan, Frazzini-Pedersen), chỉ để lại đuôi phải;
MAX/lottery không tái hiện vì hiệu ứng gốc sống ở tier nhỏ/retail mà top-50 ADV loại trừ (Bali et al.,
Kumar). Chỗ **duy nhất** literature không đồng ý với Lab là "no-bounce": reversal sau price-pressure
là hiệu ứng đã công bố lâu đời, nhưng Campbell-Grossman-Wang và Coval-Stafford nói rõ nó chỉ tồn tại
sau dòng tiền **bị ép**, mà Lab chưa bao giờ điều kiện hoá được vì thiếu dữ liệu OI — nên "dump
continues" hiện là kill của phiên bản *không điều kiện*, không phải của cơ chế. Cái còn lại cho một
người chơi nhỏ, theo literature, không phải là một factor XS đẹp hơn mà là: **ngách capacity-nhỏ,
dòng tiền cơ học có lịch, execution/liquidity-provision, và dữ liệu mà người khác không có** — cả
bốn đều nằm trong tầm với của Lab và ba trong bốn cái đó chỉ chờ collector chạy đủ lâu.

---

## §3. DANH MỤC HYPOTHESIS

Mỗi mục: **MECHANISM · GRAVEYARD-CHECK · DATA · FAILURE MODES + kill-type dự kiến · TIER**.
Kill-type theo ARCHITECTURE: `1 zero-info-gross · 2 killed-by-costs/fill · 3 killed-by-tail ·
4 redundant-with-franchise/momentum · 5 self-gating`.

---

### TIER A — chạy được ngay trên store hiện có (2026-09 → 2026-10)

---

#### **F1 — Liquidity-tier là biến điều tiết: chạy lại danh sách ĐÓNG BĂNG ở ADV rank 30-150**

> *Không phải alpha mới. Là phép thử hằng số thiết kế đã đứng yên suốt 700+ look.*

**MECHANISM.** Limits of arbitrage. Vốn arbitrage chuyên nghiệp tập trung ở nơi nó triển khai được
quy mô; ngách nhỏ bị bỏ lại vì chi phí vận hành/capacity không đáng với họ, **nhưng thừa lớn với sổ
$10k-$100k**. `[LIT]` Shleifer & Vishny (1997); McLean & Pontiff (2016) — decay tập trung ở nhóm
dễ arbitrage; Chordia et al. (2014). Bổ sung crypto: `[LIT]` Liu, Tsyvinski & Wu (2022) tìm thấy
momentum/size trên cross-section **rộng và nhỏ**, trong khi Grobys & Sapkota (2019) không tìm thấy
trên mẫu khác — mâu thuẫn giải được nếu hiệu ứng là hiệu ứng của **tier**.
Bổ sung mạnh nhất là bằng chứng NỘI BỘ: `[ĐÃ BIẾT]` đổi rổ từ Binance-top-50 sang HL-top-30 làm
mom7 nhảy từ ≈0 lên +0.59/+0.81, và hl-xsmom chứng minh hiệu ứng nằm ở **cấu trúc rổ**, không phải
coin HL-only (bỏ 9 coin HL-only: +1.202 vs +1.205) và không phải listing-drift (bỏ coin <120d: +1.031).

**GRAVEYARD-CHECK.** Corpse gần nhất là *toàn bộ* alpha-factory (134 look). Khác ở chỗ nào:
(a) F1 **không thêm alpha nào** — nó lấy đúng danh sách đã chết và đổi **một** biến;
(b) universe chưa bao giờ được biến thiên như một hypothesis, chỉ như robustness check (G2d:
top-30/top-80/bỏ top-5) — và top-80 **vẫn là tier cao**, không phải tier 2;
(c) khác **Amihud illiquidity premium** (corpse `volume-liquidity`) một cách căn bản: Amihud hỏi
"coin kém thanh khoản có return CAO HƠN không?" (một factor); F1 hỏi "các factor có hoạt động
TỐT HƠN trong nhóm kém thanh khoản không?" (một moderator). Amihud chết vì regime-luck/small-cap-beta
(TRAIN +0.87 → TEST −1.01) — điều đó không nói gì về câu hỏi moderator;
(d) khác **hl-xsmom (M7)**: M7 bị peek và chỉ có 2.3 năm/1 chu kỳ, trần FORWARD-WATCH vĩnh viễn.
F1 chạy trên panel Binance-678 **2019-2026, 2 chu kỳ halving, survivorship-free, chưa từng bị nhìn
ở tier này** → nếu cơ chế là tier, F1 là **phép OOS thật sự đầu tiên và duy nhất khả thi cho M7**,
trên dữ liệu độc lập. Đây là lý do F1 đáng chạy ngay cả khi PM tin XS đã chết.

**DATA.** Panel Binance-678 hiện có (`listing-drift/scratch/klines_1d/`, 2019-09→2026-08-26).
Không cần thu thêm gì. Cần **M1 (mô hình cost theo tier)** đóng băng trước.
Descriptive check bắt buộc chạy TRƯỚC và ghi vào PREREG: **30 coin top-ADV của HL nằm ở rank ADV
Binance nào?** Nếu chúng rơi vào rank ~5-80 → câu chuyện là *clientele/venue*, không phải *tier*,
và F1 phải đổi tên giả thuyết trước khi chạy (ghi cả hai nhánh vào PREREG để không đổi chuyện sau).

**FAILURE MODES.** (i) **kill-type 2 là số 1** — chi phí thật ở rank 50-150 cao hơn 6.5bps nhiều;
nếu M1 làm đúng, phần lớn edge sẽ bốc hơi. (ii) kill-type 3 — tier thấp có skew cực đoan, crash-strip
sẽ tàn sát (nhưng xem M2). (iii) Nhiễu EW-microcap kiểu Hou-Xue-Zhang: bắt buộc báo **cả EW lẫn
liquidity-weighted**; nếu chỉ EW sống → verdict tối đa là "microcap artifact, tier-2 cost gate".
(iv) Panel là **Binance**, nhưng tiền chạy trên **HL** → mọi thứ sống phải qua bước "coin này có
trade được trên HL với size này không" ở G5 (dùng impact price của F13/M1).
**Kill-type dự kiến: 2.**

**TIER A.** Budget đề xuất: 3 tier × (mom7, mom14, clv10, ivol20, upfrac20) × 2 chiều = 30 look,
+ 10 look weighting-variant = **40 look**. Danh sách tín hiệu phải đóng băng và LẤY TỪ registry,
cấm chọn thêm.

---

#### **F2 — Cấu trúc sổ: long-basket + short INDEX thay vì tercile L/S trên tên riêng**

**MECHANISM.** `[LIT]` Stambaugh, Yu & Yuan (2012): ở equity, chân short mang phần lớn lợi nhuận
**vì** short bị ràng buộc. Perp xoá ràng buộc đó → không còn nguồn premium ở chân short, nhưng
đuôi phải (short squeeze) thì không xoá được. `[LIT]` Barroso & Santa-Clara (2015, JFE)
"Momentum has its moments" và literature momentum-crash nói chung: rủi ro của factor L/S tập trung
ở những đợt bật của chân short. → Trong perp, chân short **trên tên riêng lẻ** là rủi ro thuần
không có phần thưởng. Thay bằng short **rổ/BTC** giữ được dollar+beta neutrality mà không mang
đuôi phải idiosyncratic.

**GRAVEYARD-CHECK.** Corpse gần nhất: **listing-drift SHORT** (chết vì COAI squeeze 60×, đuôi phải
không hedge được) và **beta-structure** (0/18). F2 khác: nó không đề xuất một tín hiệu short nào,
nó **bỏ chân short cá biệt đi**. Cũng khác **risk-parity basket construction** (corpse sweep
2026-07-10): đó là bài toán trọng số rủi ro giữa các chân; F2 đổi *cái gì được short*, không đổi
trọng số. Cũng phải phân biệt với "long-only" thuần (= đặt cược beta trá hình, sẽ redundant với
franchise, kill-type 4) — nên F2 **bắt buộc** hedge beta bằng rổ, và phải báo corr với trend-overlay.

**DATA.** Panel hiện có. Không cần gì thêm. Chỉ cần thêm một chế độ vào `ls_returns` (M5).

**FAILURE MODES.** (i) kill-type 4: nếu long-leg alpha ≈ beta thì sau khi hedge chỉ còn 0 →
đúng là câu trả lời cần biết. (ii) Basis risk: rổ EW hedge không khớp beta từng coin → residual
market exposure; phải kiểm |beta_mkt| như G1. (iii) Turnover tăng ở chân hedge (rebalance beta) →
kill-type 2. (iv) Rủi ro logic: nếu F2 "cứu" tín hiệu đã chết, đó là look mới trên dữ liệu cũ →
trần verdict = FORWARD-ONLY, phải khai trong PREREG.
**Kill-type dự kiến: 4.**

**TIER A.** Budget: cùng danh sách đóng băng của F1, 5 tín hiệu × 2 chiều = 10 look; chạy như một
biến thể có kỷ luật *bên trong* PREREG của F1 để không nhân đôi multiplicity.

---

#### **F3 — Tốc độ giao dịch tối ưu (banding), không phải kéo dài hold**

**MECHANISM.** `[LIT]` **Gârleanu & Pedersen (2013, JF), "Dynamic trading with predictable returns
and transaction costs"** — chính sách tối ưu không phải "đi tới target" mà "đi một phần tới
target hiện tại", với tốc độ đặt bởi tỉ số giữa tốc độ phân rã alpha và chi phí. `[LIT]`
Novy-Marx & Velikov (2016) — kỹ thuật giảm chi phí (banding / buy-hold spread) quyết định anomaly
nào sống sau phí.
**Điểm mấu chốt phân biệt với H28:** kéo dài hold (hold=5) **đóng băng tín hiệu 5 ngày** → vừa giảm
turnover vừa **làm cũ thông tin**. Banding **giữ tín hiệu tươi mỗi ngày** nhưng chỉ giao dịch những
tên vượt ngưỡng → giảm turnover mà **không** làm cũ thông tin. Hai thứ khác nhau về cơ chế.

**GRAVEYARD-CHECK.** Corpse gần nhất: **H28 weekly-horizon 0/24**. H28 đã chứng minh với nhóm
turnover-cao, hold dài chỉ mua cost relief và Δgross ÂM 4/5 — *đúng như dự đoán của lý thuyết
G&P nếu tín hiệu phân rã nhanh*. F3 hỏi câu H28 không hỏi được: **có thể giữ Δgross ≈ 0 mà vẫn cắt
turnover không?** Nếu H28 đúng rằng tín hiệu tự phân rã, F3 sẽ thất bại theo cách khác (banding
làm lệch danh mục khỏi target → gross giảm) và ta học được *hình dạng đường đánh đổi*, thứ chưa ai đo.

**DATA.** Panel hiện có + `results.csv` các family. Cần M3 (banding trong harness).

**FAILURE MODES.** (i) **Multiplicity nghiêm trọng**: các tín hiệu ứng viên đã bị nhìn gross rồi
(I1 gross TEST +0.96 net +0.53; funding A4−/A5 gross +0.4-1.0) → mọi "cứu" chỉ đạt trần
**FORWARD-ONLY**, phải viết vào PREREG bằng chữ in hoa. (ii) Banding thêm 1-2 tham số tự do
(độ rộng band) → phải khai band trước, quét ≤3 giá trị, đếm đủ look. (iii) kill-type 1: nếu gross
vốn ≈ 0 thì không cost engineering nào cứu được — đây là kết cục có xác suất cao nhất.
**Kill-type dự kiến: 1 (đa số) / 2 (phần còn lại).**

**TIER A.** Budget: 4 tín hiệu (gross-dương đã ghi sổ) × 3 band-width × 1 chiều declared = **12 look**.

---

#### **F4 — Không có spot để arbitrage: `no_spot` như biến điều kiện phổ quát**

**MECHANISM.** Limits of arbitrage ở dạng thuần nhất. Một perp **không có thị trường spot** thì:
không có ai carry-arb được funding, không có borrow để short spot, không có neo giá bên ngoài;
giá perp chỉ được kéo về giá trị bởi chính funding, vốn là cơ chế chậm. → mọi mispricing (kể cả
mispricing mà Lab đã đo là "đã được định giá") phải sống dai hơn ở nhóm này.
`[LIT]` Shleifer & Vishny (1997); `[LIT]` Makarov & Schoar (2020, JFE), "Trading and arbitrage in
cryptocurrency markets" — chênh lệch giá crypto tồn tại dai đúng ở nơi có rào cản vốn/ràng buộc
arbitrage. `[SPEC]` phần áp dụng riêng cho perp-không-spot là suy luận của tôi, chưa thấy paper trực tiếp.

**GRAVEYARD-CHECK.** Corpse gần nhất: **XS funding-carry (level)** và **H08** và luật
**ĐÓNG-HƯỚNG funding sau 3 kill liên tiếp**. Đây là **đề xuất duy nhất trong tài liệu này dám chạm
vào funding**, và lý do là: cả 3 kill đều đo funding *trên rổ top-50 ADV — tức nhóm có spot sâu và
desk basis hoạt động*, đúng nhóm mà cơ chế "funding phải fair" bắt buộc phải đúng. Biến điều kiện
của F4 **không phải một biến đổi funding khác** (đó chính là thứ luật 3-strike cấm), mà là một
**biến ràng buộc arbitrage**. Nếu PM giữ nguyên lệnh đóng hướng funding, F4 vẫn chạy được **không
cần funding** (áp `no_spot` lên mom/clv/upfrac...) — tôi đề xuất chạy phiên bản không-funding trước,
và chỉ mở chân funding nếu phiên bản không-funding cho thấy `no_spot` có sức điều tiết.

**DATA.** ✅ **ĐÃ CÓ, chi phí 0.**
`research/opus5-sweep-2026-08/listing-drift/scratch/spot_first.json` — 684 entry, trong đó
**232 perp KHÔNG có cặp spot Binance (34%), 452 có**, kèm timestamp ngày spot list (PIT dùng được:
biết được coin "có spot từ ngày nào"). Đây là dataset đã nằm sẵn trong repo, chưa ai dùng làm biến
điều kiện.
**Caveat PIT/định nghĩa bắt buộc ghi PREREG:** "không có spot **Binance**" ≠ "không có spot ở đâu cả"
(có thể có trên Coinbase/OKX/Upbit) → đây là **proxy** cho "khó arb", phải tự nhận là proxy;
và nó tương quan với size/tuổi coin → **bắt buộc double-sort với size và coin-age**, nếu không
`no_spot` chỉ là size-tilt trá hình (đúng bài học A1 của H29).

**FAILURE MODES.** (i) kill-type 4 — `no_spot` = size/age trá hình (khả năng cao nhất; phòng bằng
double-sort bắt buộc). (ii) kill-type 3 — nhóm no-spot nhiều meme, skew cực đoan. (iii) kill-type 2 —
nhóm no-spot kém thanh khoản hơn, cost thật cao hơn → M1 lại là điều kiện tiên quyết.
(iv) Trùng lặp với F1: `no_spot` và tier ADV tương quan mạnh → phải chạy như **double-sort
2×2 (tier × no_spot)**, không phải hai campaign rời.
**Kill-type dự kiến: 4.**

**TIER A.** Budget: 2×2 double-sort × 3 tín hiệu × 2 chiều = **24 look**. Gộp PREREG với F1.

---

#### **F5 — Tuổi coin <120d làm bộ lọc LOẠI TRỪ phổ quát cho chân long (H23 của agenda v1)**

**MECHANISM.** `[LIT]` Ritter (1991, JF) — IPO underperform dài hạn; `[LIT]` Field & Hanka (2001, JF)
— hết hạn lockup tạo áp lực bán. Coin mới list: float ban đầu nhỏ + lịch unlock dày + hype-decay →
drift âm có cấu trúc trong vài tháng đầu.
`[ĐÃ BIẾT]` Lab đã đo hiện tượng ở **cả hai venue**: Binance CAR[0,120] median −14.9%; HL median
**−25.8%** trên n=163 listing (`hl-native-panel-2026-08/FINDINGS.md` T3).

**GRAVEYARD-CHECK.** Corpse: **listing-drift SHORT** — chết vì đuôi phải (squeeze), kill-type 3.
F5 khác về bản chất rủi ro: nó **không short gì cả**, nó chỉ **loại coin trẻ khỏi chân LONG** của
mọi sổ XS. Không có exposure đuôi phải. Đây là phần "còn sống" của corpse đó và GRAVEYARD ghi rõ
"giữ coin-age filter (H23)". hl-xsmom đã dùng nó như một điều kiện verdict (e) và nó không phá tín hiệu.

**DATA.** Panel hiện có (ngày giao dịch đầu tiên suy ra được). Chi phí 0.

**FAILURE MODES.** (i) kill-type 1 — filter không đổi gì (rất có thể, vì PIT top-50 ADV vốn đã
loại phần lớn coin trẻ). (ii) Nếu nó cải thiện, phải kiểm nó không chỉ là **giảm breadth** →
so với một filter random cùng cỡ (placebo bắt buộc). (iii) Ngưỡng 120d là tham số tự do → khai
trước 2 ngưỡng tối đa (90/120), không quét.
**Kill-type dự kiến: 1.**

**TIER A.** Budget: overlay trên 4 tín hiệu × 1 chiều declared + 4 placebo = **8 look**. Rẻ, nên chạy.

---

#### **F6 — Sự kiện "thêm venue": coin được list perp trên HL trong khi đã trade nơi khác**

**MECHANISM.** `[LIT]` Shleifer (1986, JF), "Do demand curves for stocks slope down?" và
`[LIT]` Harris & Gurel (1986, JF) — thêm vào index tạo áp lực cầu và hiệu ứng giá dù không có
thông tin mới. Cơ chế tương tự cho "thêm một venue có sẵn dòng người dùng": HL list một perp
= mở một kênh cầu mới cho một tài sản đã có giá tham chiếu. Khác listing-drift ở chỗ đây **không
phải tài sản mới** — nên hiệu ứng phải là *migration thanh khoản + cầu mới*, không phải hype-decay.
`[SPEC]` phần "HL listing" cụ thể là suy luận, chưa có paper.

**GRAVEYARD-CHECK.** Corpse: **listing-drift** (Binance) = tài sản mới, drift ÂM 120 ngày,
short chết vì squeeze. F6 khác: (a) sự kiện khác (thêm venue cho tài sản đã tồn tại);
(b) dấu dự đoán **ngược** (cầu mới → drift dương ngắn hạn quanh event), nên nó không phải biến thể;
(c) horizon ngắn hơn (event window ngày, không phải 120 ngày).

**DATA.** HL panel 175 coin (`hl-native-panel-2026-08/scratch/hl_klines_1d/`) cho ngày HL-first;
panel Binance cho giá trước-HL. Chi phí 0. **Nhưng power thấp**: 175 listing trong 3.5 năm, phần
lớn theo đợt (163 coin có `first` ≥ 2023-05) → cụm sự kiện nặng, phải de-cluster như crash-event đã làm.

**FAILURE MODES.** (i) **Event clustering** → n hiệu dụng ≪ 163, phải báo n sau de-cluster.
(ii) Survivorship: coin đã bị HL delist không có trong panel (DATA.md ghi rõ) → thiên lệch
**dương**, phải tự nhận và coi kết quả dương là trần trên. (iii) kill-type 3 — vài event to gánh hết.
(iv) Không tách được khỏi "coin đang hot mới được list" (endogeneity) → cần control bằng return
trước event.
**Kill-type dự kiến: 3.**

**TIER A (power thấp).** Budget: 3 window × 2 chiều = **6 look**. Chạy như event-study, không phải sổ XS.

---

#### **F7 — Ai đang trả tiền khi franchise ngồi im: mandate "empty seat"**

**MECHANISM.** Không phải alpha — là **ràng buộc lựa chọn danh mục**. `[ĐÃ BIẾT]` trend-overlay
(thứ duy nhất VALIDATED) ngồi FLAT ~42% số ngày; SCORING của Lab cho 25% trọng số cho
diversification vì "thứ ta thiếu nhất là orthogonality, không phải Sharpe" (ARCHITECTURE §SCORING).
`[LIT]` logic Markowitz cơ bản + literature ensemble: một alpha Sharpe 0.5 **trực giao** cải thiện
sổ nhiều hơn một alpha Sharpe 0.9 **tương quan 0.8**.
Hệ quả cụ thể: một sổ **dollar-neutral** (F1/F2/F4) trực giao với trạng thái franchise **theo cấu tạo**
— đó là lý do kinh tế để ưu tiên nhánh XS hơn nhánh timing, ngay cả khi Sharpe thấp hơn.

**GRAVEYARD-CHECK.** Corpse: **F&G/sentiment overlay**, **breadth/dispersion overlay**,
**funding-throttle overlay** — tất cả đều là *overlay lên franchise* nên redundant theo cấu tạo
(kill-type 4). F7 làm điều ngược lại: nó **cấm** overlay và yêu cầu ứng viên phải trực giao.

**DATA.** `registry/pnl/` + cột btc_state có sẵn trong `alpha_lib.phase_stats`. Chi phí 0.

**FAILURE MODES.** Không phải hypothesis → không có kill-type. Rủi ro là **thủ tục**: nếu áp dụng
sau khi thấy kết quả thì thành lý do cứu alpha rớt gate (ARCHITECTURE đã cấm: "SCORING không dùng
để cứu alpha rớt gate"). Phải là **tiêu chí thứ tự ưu tiên khi phân công**, không phải tiêu chí pass.

**TIER A (meta, 0 look).** Đề nghị: đưa vào PREREG-CHECKLIST như trường bắt buộc
`ORTHOGONALITY-CLAIM: <alpha này trả tiền khi SMA200 flat không? bằng cấu tạo hay bằng thực nghiệm?>`.

---

#### **F8 — Đóng rẻ lane cross-venue price-discovery (H18) bằng lập luận độ trễ, không bằng backtest**

**MECHANISM.** `[LIT]` Hasbrouck (1995, JF) information share; `[LIT]` Gonzalo & Granger (1995) —
khung chuẩn để đo venue nào impound thông tin trước. `[LIT]` Baur & Dimpfl (2019, J. Futures Markets)
và các nghiên cứu price-discovery BTC — kết quả giữa các paper **không thống nhất** về việc spot hay
futures dẫn (đánh dấu là điểm tranh cãi, không phải fact).

**GRAVEYARD-CHECK.** Corpse: **BTC→alt lead-lag** (asset-level, chết vì contemporaneous 0.81 và
placebo lớn hơn). H18 (venue-level cùng asset) đúng là khác về nguyên tắc.

**DATA.** `effort/` có BTCUSDT CVD spot 4h/1d từ 2020-05 (1 symbol). Nhưng: nếu lead tồn tại,
literature nói nó ở thang **mili-giây tới giây**; ở 4h nó chắc chắn bằng 0.

**FAILURE MODES / lý do tôi đề xuất ĐÓNG chứ không chạy.** Bot của Lab đi qua REST/WS từ Tokyo,
độ trễ round-trip hàng chục-hàng trăm ms, và `[LIT]` Budish, Cramton & Shim (2015, QJE) mô tả
đúng cuộc đua này: ở thang đó người thắng là hạ tầng, không phải mô hình. → Kể cả khi hiệu ứng
CÓ THẬT, nó nằm dưới ngưỡng thực thi của Lab.
**Đề xuất verdict hành chính: đóng H18 với lý do "executability, không phải thiếu bằng chứng",
0 look, giải phóng budget.** Nếu PM muốn một look để chốt, giới hạn **2 look** ở thang 5-phút
(sau khi ctx đủ sâu) rồi đóng vĩnh viễn.
**Kill-type dự kiến: 2 (executability).**

**TIER A (hành chính, 0-2 look).**

---

### TIER B — cần tích luỹ dữ liệu (kiểm chứng được ~2026-11 → 2027-01). **Collector phải bật NGAY.**

> **Nguyên tắc chi phối cả Tier B:** dữ liệu forward **không backfill được**. Mỗi ngày trễ là một
> ngày mất vĩnh viễn. Chi phí bật collector ≈ giờ công của S1; chi phí không bật = mất một quý.
> `hl_forward` mới có từ 2026-08-26 (4 ngày) và **L2 đang TẮT**.

---

#### **F9 — Tồn kho của HLP vault như tín hiệu áp lực giá tạm thời** ⭐

**MECHANISM.** `[LIT]` **Hendershott & Menkveld (2014, JFE), "Price pressures"** — tồn kho của
market maker tạo ra áp lực giá **tạm thời** và áp lực đó **đảo chiều** khi MM giảm tồn kho;
`[LIT]` **Comerton-Forde, Hendershott, Jones, Moulton & Seasholes (2010, JF)** — thanh khoản và
spread biến động theo tồn kho/vốn của MM; `[LIT]` Nagel (2012).
Áp dụng: HL có **HLP** — vault cung cấp thanh khoản công khai, on-chain, vị thế **nhìn thấy được**
qua `info` API. Khi HLP net-long sâu một coin ⇒ taker đã bán ròng vào nó ⇒ theo Hendershott-Menkveld
một phần của cú giá đó là **áp lực tạm thời** và sẽ hoàn lại khi HLP giảm tồn kho.
Đây là đại lượng **VỊ THẾ**, không phải GIÁ — funding là *giá* của mất cân đối (đã chết vì được
định giá đúng); tồn kho là *lượng* mà nhà cung cấp thanh khoản đang phải gánh. Hai đối tượng khác nhau.

**GRAVEYARD-CHECK.** Không có corpse nào dùng tồn kho dealer. Gần nhất về mặt "đo crowding" là
**funding-dynamics (0/16)** và **H08 (0/10)** — nhưng cả hai đo *giá* của crowding; H08 đo chính xác
rằng giá đó là fair. Điều đó **không hàm ý** lượng tồn kho không có thông tin — trái lại, nếu funding
fair thì phần predictability còn lại phải nằm ở đại lượng khác, và literature chỉ thẳng vào tồn kho MM.
Khác **cross-venue carry (corpse type 5, self-gating)**: không cần trigger hiếm, HLP luôn có tồn kho.

**DATA.** ❌ **CHƯA THU — cần bật collector NGAY.** Payload rất nhỏ: poll `clearinghouseState` của
địa chỉ HLP (+ các vault công khai lớn) mỗi 1-5 phút → vài KB/ngày, không đụng ngân sách rate-limit
đáng kể. Test được sau ~60-90 ngày ⇒ **2026-11 → 2026-12**. `[SPEC]` cần S1 xác minh: HL có expose
vault state qua `info` không, ở endpoint nào, và có bao gồm per-coin position không — **nếu chỉ có
equity tổng mà không có breakdown theo coin thì hypothesis co lại thành TS 1 chuỗi, giá trị giảm mạnh**.
Đây là bước xác minh đầu tiên, làm trước khi hứa gì.

**FAILURE MODES.** (i) `[SPEC]` HLP có thể tự hedge/tự rebalance nhanh tới mức tồn kho không bao giờ
lệch đủ lâu → tín hiệu không có biến thiên (kill-type 1). (ii) Endogeneity: tồn kho HLP tương quan
mạnh với return đồng thời → phải chứng minh **lead**, không phải contemporaneous (đúng bài học đã
giết BTC→alt lead-lag: placebo bắt buộc). (iii) Reflexivity: nếu chiến lược này chạy đủ lớn nó
tự triệt tiêu — không phải vấn đề ở size của Lab. (iv) kill-type 2 — horizon đảo chiều có thể là
phút, tức vùng adverse-selection (bài học rsi2).
**Kill-type dự kiến: 1 (không đủ biến thiên) hoặc 2 (horizon quá ngắn).**

**TIER B — ưu tiên collector số 1.** Budget khi chạy: 3 horizon × 2 chiều = 6 look.

---

#### **F10 — Sốc nguồn cung: unlock / thay đổi circulating supply như factor XS**

**MECHANISM.** `[LIT]` **Field & Hanka (2001, JF), "The expiration of IPO share lockups"** — hết
lockup tạo áp lực bán và abnormal return âm quanh sự kiện, dù ngày hết hạn **ai cũng biết trước**
(tức là hiệu ứng price-pressure/limits-to-arbitrage, không phải hiệu ứng thông tin);
`[LIT]` Shleifer (1986) — đường cầu dốc xuống. Crypto có phiên bản cực đoan: lịch unlock công khai,
quy mô thường 1-5% cung mỗi tháng, người nhận (team/VC) có động cơ bán.
Đây là cơ chế **phi-giá, phi-volume, có lịch** — trực giao với toàn bộ graveyard theo cấu tạo.

**GRAVEYARD-CHECK.** Corpse gần nhất: **onchain DefiLlama layer (22 test, 0)** — nhưng đó là các
metric **tổng hợp toàn thị trường** (stablecoin supply, DEX volume, TVL, BTC addrs), không phải
sự kiện nguồn cung **per-token**. Khác hoàn toàn về đơn vị quan sát. Cũng khác **listing-drift**:
listing là sự kiện một lần lúc sinh; unlock là chuỗi sự kiện định kỳ suốt vòng đời, và có thể xảy ra
với coin đã 3 tuổi.

**DATA.** ❌ chưa có. Hai đường:
(a) **proxy rẻ, có LỊCH SỬ ngay**: chuỗi circulating-supply lịch sử (CoinGecko free API có
market-cap + circulating supply theo ngày cho phần lớn token) → `Δ log(circ_supply)` là proxy
định lượng cho unlock. Có lịch sử ⇒ **test được ngay sau ~1-2 tuần thu thập**, không phải chờ forward.
(b) lịch unlock rõ ràng (TokenUnlocks/CryptoRank) — chính xác hơn, ngày biết trước, nhưng
`[SPEC]` tôi không chắc mức độ free/lịch sử của các nguồn này; S1 phải khảo sát trước khi hứa.
**Bẫy PIT nghiêm trọng phải khai:** chuỗi supply lịch sử thường bị **restate** (nhà cung cấp sửa
số quá khứ) ⇒ không PIT. Bắt buộc: hoặc chỉ dùng ngày unlock đã biết trước (PIT theo cấu tạo),
hoặc trễ tín hiệu đủ lâu + tự nhận là non-PIT và coi kết quả là trần trên.

**FAILURE MODES.** (i) **Non-PIT / restatement** → kết quả dương có thể là look-ahead (đây là
failure mode số 1, và Data role có quyền chặn theo ARCHITECTURE). (ii) kill-type 1 — thị trường
biết trước lịch nên đã định giá (chính xác là điều Field-Hanka nói KHÔNG xảy ra ở equity, nhưng
crypto có thể trưởng thành hơn ở điểm này). (iii) kill-type 3 — unlock lớn tập trung ở ít coin.
(iv) Tương quan với tuổi coin và với size ⇒ double-sort bắt buộc (như F4).
**Kill-type dự kiến: 1, với rủi ro non-PIT cao.**

**TIER B (1-2 tuần thu thập, không phải 90 ngày).** Budget: 3 định nghĩa × 2 chiều × 2 hold = 12 look.

---

#### **F11 — Đồng hồ funding-stamp: dòng lệnh cơ học quanh mốc settle HÀNG GIỜ của HL**

**MECHANISM.** HL settle funding **mỗi giờ** (Binance 8 giờ). Ai muốn tránh trả funding hoặc muốn
thu funding có động cơ đóng/mở vị thế **ngay quanh mốc** ⇒ dòng lệnh có thể dự đoán được về thời
điểm và về dấu (dấu suy từ dấu funding hiện hành).
`[LIT]` Cơ chế cùng họ với dividend-capture quanh ngày ex-div, và với dòng rebalance có lịch của
index fund (`[LIT]` Petajisto (2011) về index premium/chi phí ẩn; Shleifer 1986). Đặc điểm chung:
dòng tiền **không do thông tin**, có lịch, nên tạo áp lực giá tạm thời.
**Sản phẩm chính không phải một sổ mới, mà là một LUẬT ĐỊNH THỜI THỰC THI** cho sổ đang có
(vào/ra lệnh lệch khỏi mốc bao nhiêu phút) — thứ áp dụng được miễn phí, không thêm rủi ro.

**GRAVEYARD-CHECK.** Corpse: **session/time-of-day hourly** — chết vì bump h21-UTC cần ≤3.8bp mà
chi phí thật 11-18bp (kill-type 2). F11 khác ở ba điểm: (a) nó là hiệu ứng **quanh một sự kiện cơ học
có dấu biết trước**, không phải "giờ nào trong ngày có return dương"; (b) mốc lặp **24 lần/ngày ×
176 coin** ⇒ power thống kê tích luỹ cực nhanh (khác 1 lần/ngày của session-structure);
(c) **sản phẩm là luật định thời, chi phí biên ≈ 0**, nên nó không phải vượt qua ngưỡng 3.8bp —
đó chính xác là lý do session-structure chết mà cái này có thể không.

**DATA.** `hl_forward/ctx` — 5 phút, 176 coin, có `funding, premium, mark_px, mid_px, oracle_px`.
⚠️ **Độ phân giải 5 phút là biên**: để nhìn hành vi *quanh* mốc giờ cần ít nhất vài điểm trước/sau
⇒ 5 phút cho ~12 điểm/giờ, **đủ để đo dịch chuyển premium/mid, KHÔNG đủ để đo microstructure**.
Nếu muốn sắc nét cần trades (chỉ 3 coin) hoặc tăng cadence ctx quanh mốc.
Đủ sâu để test: ~60 ngày ⇒ **2026-11**.

**FAILURE MODES.** (i) kill-type 1 — HL có thể đã smooth funding (accrual liên tục) làm mất tính
"sự kiện" của mốc; **S1 phải xác minh cơ chế settle chính xác TRƯỚC khi viết PREREG** — nếu funding
tích luỹ liên tục theo giây thì hypothesis chết ngay ở bàn giấy, tiết kiệm cả campaign.
(ii) kill-type 2 — biên độ vài bps, dưới spread. (iii) 5 phút quá thô. (iv) Multiplicity ẩn: "bao nhiêu
phút quanh mốc" là tham số tự do ⇒ khai trước ≤3 cửa sổ.
**Kill-type dự kiến: 1 (nếu accrual liên tục) hoặc 2.**

**TIER B.** Budget: 3 cửa sổ × 2 chiều = 6 look + 1 diagnostic mô tả.

---

#### **F12 — Đảo chiều sau FLUSH đòn bẩy: điều kiện hoá trên OI sụp, không trên giá+volume** ⭐

**MECHANISM.** Xem §2.3. `[LIT]` Campbell, Grossman & Wang (1993, QJE) — chỉ cú giá do cầu
thanh khoản mới đảo chiều; `[LIT]` Coval & Stafford (2007, JFE) — fire sale bị ép tạo áp lực đảo
chiều; `[LIT]` Nagel (2012, RFS) — lợi nhuận cung cấp thanh khoản tập trung trong stress.
Chữ ký nhận dạng flow-bị-ép trong perp: **giá giảm mạnh ĐỒNG THỜI open interest sụp** (vị thế bị
đóng cưỡng bức) — khác với giá giảm mà OI **tăng** (người ta chủ động mở short = thông tin/quan điểm).
Đây là biến phân loại mà cả 3 kill "dump continues" đều **không có**.

**GRAVEYARD-CHECK.** Corpse: **dump-on-volume reversal**, **sign-patterns down-streak**,
**post-crash bounce (crash-event, đóng vĩnh viễn cho bounce TỔNG QUÁT)**, **jump-response A3**.
Ba corpse đầu điều kiện hoá trên **giá và/hoặc volume**; crash-event nói rõ verdict của nó là
"bounce **tổng quát**". F12 thêm **một biến dữ liệu chưa từng có** (OI) mà DATA.md ghi rõ là
"lịch sử OI dài KHÔNG mua được free" — tức lý do các corpse trước không làm được là **thiếu dữ liệu**,
không phải đã bác bỏ. GRAVEYARD cũng để ngỏ đúng chỗ này: proxy liquidation = "OI drop + trade burst
từ ctx/trades stream (tự nhận là proxy, ghi rõ)". **F12 là hiện thực hoá đúng câu đó.**

**DATA.** `hl_forward/ctx` có `open_interest` 5 phút cho 176 coin từ 2026-08-26.
Đủ sâu để test: ~90 ngày **và cần ít nhất 1-2 sự kiện flush thật** ⇒ **2026-12 hoặc muộn hơn**;
nếu quý tới không có flush nào, verdict là BLOCKED-DATA, không phải KILL (phải viết vào PREREG).
**Pilot chạy được NGAY:** `effort/` có BTCUSDT **OI + CVD + funding 4h/1d từ 2020-05** — 1 symbol,
6 năm. Không đủ để kết luận XS, nhưng đủ để **kiểm tra chữ ký có tồn tại không** trên BTC ở 4h
trước khi đầu tư cả campaign. Đề nghị: pilot 4 look trên BTC (Tier A), campaign XS sau (Tier B).

**FAILURE MODES.** (i) **n sự kiện quá nhỏ** → đây là failure mode chính và phải khai trước ngưỡng
n tối thiểu, nếu không đủ thì BLOCKED-DATA. (ii) kill-type 3 — event-lottery, đúng cách A3
crash-bounce đã chết (top-20 ngày = 128% pnl); phòng bằng **bắt buộc báo phân phối, không chỉ median**.
(iii) kill-type 2 — cửa sổ đảo chiều tính bằng phút, maker-fill không certify được từ history
(bài học rsi2) ⇒ trần verdict thực tế là "cần live-L2". (iv) OI của HL là OI **của một venue**;
flush có thể xảy ra ở Binance và lan sang → proxy không hoàn chỉnh, phải tự nhận.
**Kill-type dự kiến: 3.**

**TIER B (pilot BTC = Tier A).** Budget: pilot 4 look; campaign 8 look.

---

#### **F13 — Impact price của chính HL: mô hình chi phí THẬT + factor thanh khoản không dẫn xuất từ volume** ⭐

**MECHANISM.** `[LIT]` Tóth và cộng sự (2011) *square-root law* của market impact; `[LIT]` Almgren
và cộng sự (2005) ước lượng impact trực tiếp; `[LIT]` Kyle (1985) lambda. Với người chơi nhỏ,
điều quan trọng không phải mô hình đẹp mà là **con số thật**.
Quan sát hạ tầng ít ai để ý: `hl_ctx_poll` **đã** thu `impact_bid`/`impact_ask` cho **176 coin mỗi
5 phút** — đây là giá HL báo để khớp một notional cố định, tức **"chi phí để giao dịch $X" đo trực tiếp**,
KHÔNG cần L2. Nghĩa là **collector L2 đang tắt KHÔNG chặn** việc dựng một mô hình chi phí per-coin.
Ba sản phẩm: (a) hằng số của square-root law hiệu chuẩn trên HL ⇒ **M1**, điều kiện tiên quyết của
F1/F4; (b) trả lời H33 (capacity: sổ XS chịu được bao nhiêu USD); (c) một **factor thanh khoản XS
dựa trên báo giá**, không dẫn xuất từ price/volume.

**GRAVEYARD-CHECK.** Corpse: **Amihud illiquidity premium** (kill-type 4, regime-luck/small-cap-beta)
và cả family **volume-liquidity 0/9**. Amihud = |ret|/qvol, tức một **proxy suy ra từ giá và volume** —
đúng loại feature mà CAMPAIGN-SUMMARY tuyên bố bão hoà. Impact price là **đại lượng báo giá trực tiếp**,
không dùng return, không dùng volume ⇒ khác về nguồn dữ liệu và về cấu tạo. Quan trọng hơn:
**vai trò chính của F13 là mô hình CHI PHÍ, không phải factor** — và ở vai trò đó nó không cạnh tranh
với corpse nào, nó phục vụ mọi campaign khác.

**DATA.** `hl_forward/ctx` (đã ACTIVE). Mô hình cost dùng được sau ~30 ngày ⇒ **~2026-10**;
factor XS cần ~90 ngày ⇒ 2026-12.
⚠️ caveat: impact price ở notional cố định của HL — phải tra cứu notional đó là bao nhiêu và nó có
đổi theo coin không; nếu nó lớn hơn size của Lab nhiều thì nó là **trần trên** của chi phí (bảo thủ,
chấp nhận được), nếu nhỏ hơn thì phải extrapolate bằng square-root law và tự nhận là extrapolation.

**FAILURE MODES.** (i) Là factor: kill-type 4 (tương quan cao với size/ADV → chỉ là size-tilt; đúng
bài học A1 của H29 avg-trade-size). (ii) Là mô hình cost: rủi ro là **quá bảo thủ** ⇒ giết nhầm alpha
thật; phòng bằng đối chiếu với **fill thật của sổ live** (nối vào F20). (iii) impact price là báo giá
tại một thời điểm, không phải chi phí đã thực hiện — chỉ fill thật mới là sự thật.
**Kill-type dự kiến: 4 (ở vai trò factor); ở vai trò cost model thì không có kill-type — nó là hạ tầng.**

**TIER B sớm (~30 ngày cho cost model).** Budget: cost model = 0 look (hạ tầng); factor = 4 look.

---

#### **F14 — Order-flow imbalance đa tầng → return 5 phút–1 giờ** (H14 của agenda v1)

**MECHANISM.** `[LIT]` **Cont, Kukanov & Stoikov (2014, J. Financial Econometrics), "The price impact
of order book events"** — mất cân đối dòng lệnh (OFI) ở best bid/ask là biến dự báo thay đổi giá ngắn
hạn mạnh và **tuyến tính**, một trong những kết quả vững nhất của microstructure hiện đại;
`[LIT]` Cont, Cucuringu & Zhang (~2023) mở rộng sang **đa tầng** và **cross-impact** — tầng sâu thêm
thông tin. `[LIT]` Kyle (1985), Glosten-Milgrom (1985) là nền lý thuyết (informed flow ⇒ impact).

**GRAVEYARD-CHECK.** Không có corpse order-flow (chưa từng có dữ liệu). Gần nhất về tinh thần:
**mechanical PA ×11** (entry zero-info kể cả zero-fee) — nhưng đó là pattern **hình nến**, tức
price-shape, không phải flow. Và **rsi2-maker** cảnh báo đúng vùng này: đây là **vùng adverse
selection** — chính điều đó khiến F14 phải đi kèm F20/F21 chứ không đứng một mình.

**DATA.** `hl_forward/trades` (dòng taker: side/px/sz ⇒ OFI phía taker) + `l2` (OFI đầy đủ cần
thay đổi ở các tầng book).
❌ **L2 ĐANG TẮT** ⇒ chỉ dựng được **taker-flow imbalance**, không phải OFI đúng nghĩa Cont et al.
⇒ **Bật lại L2 với cadence an toàn là điều kiện tiên quyết** (DATA.md §4 đã liệt là việc ưu tiên).
❌ trades chỉ **3 coin** (DATA.md) trong khi README collector nói cấu hình 13 coin — **mâu thuẫn cần
S1 xác minh và sửa NGAY**; 3 coin không đủ làm cross-section.
Đủ sâu: 60-90 ngày sau khi sửa ⇒ **2026-11 → 2026-12**.

**FAILURE MODES.** (i) kill-type 2 — OFI có edge gross ở thang giây-phút nhưng bị spread+fee ăn;
đây là kết cục có xác suất cao nhất và literature không hứa hẹn gì hơn cho người chậm.
(ii) Adverse selection: cạnh sinh ra đúng lúc bạn không muốn được fill (bài học rsi2, và
`[LIT]` Glosten-Milgrom là lý do lý thuyết). (iii) Không có L2 ⇒ chỉ có nửa tín hiệu.
(iv) Latency: từ Tokyo tới HL, tín hiệu 5 phút thì OK, tín hiệu 5 giây thì không.
**Kill-type dự kiến: 2.**

**TIER B.** Budget: 3 horizon × 2 định nghĩa OFI × 2 chiều = 12 look.

---

#### **F15 — Micro-price / book imbalance như MÔ HÌNH XÁC SUẤT FILL, không phải alpha**

**MECHANISM.** `[LIT]` **Stoikov (2018, Quantitative Finance), "The micro-price"** — ước lượng
giá trị hợp lý từ book tốt hơn mid, dùng imbalance; `[LIT]` Avellaneda & Stoikov (2008) khung
market-making với tồn kho; `[LIT]` Moallemi & Yuan (~2016, working paper — **độ chắc chắn trung bình**)
định giá vị trí hàng đợi.
Vấn đề mà nó giải **là vấn đề chặn của chính Lab**: memory ghi rõ "fill model lịch sử là BRACKET
không phải bound — không certify maker edge từ history, cần live-L2". Micro-price + queue position
là cách chuẩn của literature để biến "bracket" thành ước lượng có cơ sở.

**GRAVEYARD-CHECK.** Corpse: **rsi2 mean-rev 1h maker** (kill-type 2, edge = maker-fill artifact,
fill-cost 11-18bps ≫ 3.5 BE) và **candlestick_reversal PARKED (maker-fill certify)**. F15 không hồi
sinh tín hiệu nào — nó xây **công cụ để phán xử** cả hai, đúng điều kiện hồi sinh mà GRAVEYARD ghi
("live-L2 certify fill").

**DATA.** `l2` (ĐANG TẮT — điều kiện tiên quyết) + log fill thật của sổ live (F20).
⇒ 2026-11 sớm nhất.

**FAILURE MODES.** (i) Không phải alpha ⇒ không có kill-type; rủi ro là **hạ tầng**: L2 45s là
snapshot, quá thô cho queue dynamics — cần tick-level hoặc ít nhất 1s quanh thời điểm quote.
(ii) Kết quả có thể đơn giản là "maker fill-rate quá thấp ở size của Lab" ⇒ đóng vĩnh viễn nhánh
maker, đó cũng là kết quả **giá trị** (giải phóng rsi2/candlestick khỏi trạng thái PARKED lơ lửng).
**TIER B.** 0 look alpha; sản phẩm là một báo cáo hiệu chuẩn.

---

#### **F16 — Dòng tiền của địa chỉ có kỹ năng bền vững ("smart flow")** (H16 của agenda v1)

**MECHANISM.** `[LIT]` **Boehmer, Jones, Zhang & Zhang (2021, JF), "Tracking retail investor
activity"** — chỉ cần **nhận dạng được nhóm** giao dịch (họ dùng subpenny của TAQ để tách retail)
là mất cân đối lệnh của nhóm đó dự báo được cross-section return. HL cho thứ mạnh hơn hẳn:
**danh tính bền vững của cả hai bên mỗi print**, miễn phí, qua public API. Không venue lớn nào khác
cho cái này.

**GRAVEYARD-CHECK.** Không có corpse về flow theo danh tính (chưa từng có dữ liệu). Gần nhất:
**avg-trade-size XS (H29, 0/12)** — dùng `qvol/trades` như proxy "retail vs whale", chết vì
kill-type 1+3 (level = size-tilt pha loãng). F16 khác căn bản: proxy kích thước lệnh là **suy đoán
về ai đang giao dịch**; địa chỉ là **quan sát trực tiếp**. H29 chết chính vì proxy quá thô — đó là
lập luận ỦNG HỘ việc đo trực tiếp, không phải chống.

**DATA.** `hl_forward/trades` — ⚠️ **hiện chỉ 3 coin** (xem F14). Cần ≥13 coin và ≥90 ngày
⇒ **2026-12 sớm nhất, và chỉ nếu S1 mở rộng danh sách coin NGAY**.

**FAILURE MODES.** (i) **Winner's curse / không có persistence** — đây là failure mode số 1 và có
`[LIT]` chống lưng: **Carhart (1997, JF)** cho thấy hiệu suất quỹ hầu như không bền vững ngoài nhóm
tệ nhất. ⇒ **Phép thử persistence phải là GATE ĐẦU TIÊN, rẻ và quyết định**: xếp hạng địa chỉ ở kỳ
t, đo hiệu suất ở kỳ t+1; nếu rank-correlation ≈ 0 thì đóng campaign ngay, không viết alpha nào.
(ii) Market maker chiếm phần lớn print và "thắng" theo cách không copy được ⇒ phải lọc MM
(two-sided, tần suất cao, tồn kho ~0). (iii) kill-type 2 — theo sau một địa chỉ có nghĩa là vào
sau họ, tức trả spread + impact họ vừa tạo. (iv) Địa chỉ có thể phân mảnh (nhiều ví/1 người).
(v) Ethics/ToS: dữ liệu public API — DATA.md đã kết luận OK; giữ nguyên, không de-anonymize.
**Kill-type dự kiến: 1 (không có persistence).**

**TIER B.** Budget: gate persistence = 2 look; nếu qua, 6 look. **Không viết alpha trước khi qua gate.**

---

#### **F17 — Breadth người tham gia (số địa chỉ khác nhau/coin/ngày) như factor XS**

**MECHANISM.** `[LIT]` **Chen, Hong & Stein (2002, JFE), "Breadth of ownership and stock returns"** —
breadth **giảm** dự báo return thấp, cơ chế là ràng buộc short + bất đồng quan điểm. Số địa chỉ
tham gia là một đại lượng breadth **quan sát trực tiếp**, và nó **không phải volume**: volume bị
chi phối bởi churn của MM, số người tham gia thì không.

**GRAVEYARD-CHECK.** Corpse: **ADV-rank/attention long (kill-type 1, negative alpha, đóng cả hai
chiều ở H26)** và **volume-liquidity family**. F17 khác ở hai điểm cứng: (a) đại lượng khác
(đếm người ≠ đếm đô-la); (b) **dấu dự đoán ngược**: Chen-Hong-Stein dự đoán breadth-TĂNG ⇒ return
CAO, trong khi attention/ADV-rank của Lab cho thấy chú ý-tăng ⇒ alpha ÂM. Hai lý thuyết mâu thuẫn
nhau và **cùng một phép đo phân xử được** — đó là một hypothesis tốt, không phải một biến thể.

**DATA.** `hl_forward/trades` với **nhiều coin** (điều kiện tiên quyết như F14/F16). ⇒ 2026-12.

**FAILURE MODES.** (i) kill-type 4 — số địa chỉ tương quan rất cao với volume/ADV ⇒ chỉ là
attention trá hình; **bắt buộc báo rank-corr với ADV và chạy phiên bản residual-hoá theo ADV**
(đúng cách volofvol bị lộ là low-vol trá hình với rank-corr 0.83). (ii) Bot/wash trading thổi
phồng số địa chỉ. (iii) Cross-section chỉ 13 coin ⇒ tercile mỗi chân 4 tên, nhiễu khổng lồ ⇒
có thể phải chờ mở rộng collector lên nhiều coin hơn nữa.
**Kill-type dự kiến: 4.**

**TIER B.** Budget: 2 định nghĩa × 2 chiều × 2 hold = 8 look.

---

#### **F18 — Dao động premium (mark − oracle) trên 176 coin** (H13 của agenda v1)

**MECHANISM.** Premium = lệch giữa giá giao dịch trên HL và giá tham chiếu bên ngoài. `[LIT]`
Hendershott & Menkveld (2014) áp lực tồn kho; `[LIT]` Makarov & Schoar (2020) chênh lệch giá giữa
các venue tồn tại và mean-revert theo tốc độ do rào cản arbitrage quyết định. Ở đây premium là
đại lượng **có mỏ neo bên ngoài** ⇒ mean-reversion có cơ sở cấu trúc, không phải giả định thống kê.

**GRAVEYARD-CHECK.** Corpse: **Coinbase premium (ETH)** — chết vì raw signal là **artifact của
USDT-basis** (kill-type 1+artifact). Bài học chuyển giao trực tiếp: F18 **bắt buộc** kiểm
"premium này có phải artifact của stablecoin/basis không" như bước 1, trước khi tính alpha nào.
Khác: Coinbase premium là **spot cross-venue trên 2 coin**; F18 là **perp-vs-oracle của chính venue
sẽ trade, trên 176 coin**, và oracle là median nhiều sàn (nên basis-artifact yếu hơn nhiều).
Cũng phải phân biệt với **funding** (đã đóng hướng): funding là *tích phân* của premium theo thời
gian; F18 nhắm dao động **trong giờ** — nếu PREREG không tách bạch được điều này thì nó là biến thể
funding và phải bị từ chối.

**DATA.** `hl_forward/ctx` (ACTIVE, có cả `mark_px`, `oracle_px`, `mid_px`, `premium`). ⇒ ~2026-11.

**FAILURE MODES.** (i) kill-type 2 — biên độ premium nhỏ hơn spread+fee (khả năng rất cao).
(ii) kill-type 4 — chỉ là funding ở tần suất cao hơn. (iii) 5 phút quá thô cho dao động trong giờ.
(iv) Artifact: oracle stale ⇒ "premium" chỉ là độ trễ của oracle, không phải mispricing giao dịch được.
**Kill-type dự kiến: 2.**

**TIER B.** Budget: 2 horizon × 2 chiều = 4 look.

---

#### **F19 — Dòng tiền sơ cấp của ETF spot → áp lực giá BTC/ETH và đảo chiều**

**MECHANISM.** `[LIT]` **Brown, Davies & Ringgenberg (2021, Review of Finance), "ETF arbitrage,
non-fundamental demand, and return predictability"** — dòng tiền ETF phản ánh cầu phi-cơ-bản và
dự báo return **kèm đảo chiều**; `[LIT]` **Ben-David, Franzoni & Moussawi (2018, JF)** — cơ chế
arbitrage của ETF truyền áp lực cầu vào tài sản cơ sở. Ở crypto cơ chế **cơ học hơn equity**: AP
phải mua/bán coin thật để tạo/huỷ đơn vị quỹ.

**GRAVEYARD-CHECK.** Corpse: **MR-post-ETF** (null) — đó là câu hỏi "chế độ mean-reversion có thay
đổi sau khi ETF ra đời không", một câu hỏi về **regime**; F19 dùng **dòng tiền hàng ngày làm tín
hiệu**, đối tượng hoàn toàn khác. Cũng khác **F&G/sentiment overlay** (corpse type 4): F&G là chỉ số
tổng hợp mà đầu vào phần lớn **dẫn xuất từ giá** ⇒ redundant với franchise theo cấu tạo; dòng ETF là
**đô-la thật đã chuyển**, không dẫn xuất từ giá.

**DATA.** ❌ chưa có; nguồn công khai miễn phí (bảng flow theo ngày của các issuer / trang tổng hợp).
Có **lịch sử từ 2024-01** ⇒ test được ngay sau khi thu, không phải chờ forward.
⚠️ **PIT nghiêm ngặt**: flow ngày T được công bố buổi tối T (hoặc T+1) ⇒ chỉ được dùng cho return T+1
trở đi; số cũng hay bị **restate**. Phải khai rõ và trễ tín hiệu một cách bảo thủ.

**FAILURE MODES.** (i) **n quá nhỏ**: ~1.7 năm, 2 tài sản, ~1 quan sát/ngày ⇒ power thấp, và Lab đã
học bài "n=3 ⇒ FORWARD-ONLY" từ R2 halving-prior. Trần verdict thực tế: **FORWARD-ONLY**.
(ii) Endogeneity: flow và return đồng thời (người ta mua vì giá tăng) ⇒ phải kiểm placebo/lead-lag
đúng cách BTC→alt lead-lag đã bị giết. (iii) kill-type 4 — flow ≈ momentum trá hình.
(iv) Chỉ áp dụng cho BTC/ETH = đúng 2 coin Lab đang trade live ⇒ nếu sống thì là **overlay lên
franchise**, tức đúng vùng đã chết 4 lần (F&G, breadth, funding-throttle, calendar).
Điểm (iv) là lý do tôi xếp F19 **cuối Tier B**, dù cơ chế mạnh.
**Kill-type dự kiến: 4.**

**TIER B (cuối hàng).** Budget: 2 horizon × 2 chiều = 4 look.

---

#### **F20 — Lane EXECUTION: passive-first + đo fill thật trên sổ ĐANG LIVE** ⭐

**MECHANISM.** Không phải alpha — là **kinh tế học chi phí**. `[LIT]` Novy-Marx & Velikov (2016) —
kỹ thuật giảm chi phí quyết định anomaly nào sống; `[LIT]` Gârleanu & Pedersen (2013) — cost quyết
định chính sách tối ưu. Số của chính Lab: drag 7-19%/yr ở turnover 100-300%/yr; cost model Tier-2
hiện là taker 4.5bps / maker 1.5bps / slip 2.0bps. Chênh taker↔maker ≈ **3bps/side**; ở turnover
100%/yr đó là ~6%/yr — **lớn hơn ann return của phần lớn ứng viên Lab từng thấy**.
Sản phẩm phụ (quan trọng hơn sản phẩm chính): **log fill thật** — thứ duy nhất certify được
maker-fill, mở khoá rsi2 + candlestick_reversal + F15 + F21.

**GRAVEYARD-CHECK.** Không phải hypothesis alpha ⇒ không có corpse. Nhưng nó là **điều kiện hồi
sinh đã ghi sẵn** trong GRAVEYARD cho rsi2 ("live-L2 certify fill") và trong ALPHA-INDEX cho
candlestick_reversal ("PARKED — maker-fill certify").

**DATA.** Sổ live BTC+ETH đang chạy + `sim.py` đã có `fill_min_penetration`/`fill_dwell_bars`/
`RestingFillLog` (hạ tầng ĐÃ CÓ, memory `maker-fill-realism`).

**FAILURE MODES / RỦI RO — mục này phải đọc kỹ vì đây là tiền thật.**
(i) **Rủi ro vận hành, không phải rủi ro thống kê**: post-only bị miss ⇒ vị thế không vào ⇒ tracking
error so với backtest; **bắt buộc có taker fallback sau N giây và giới hạn cứng**.
(ii) Miss ở đúng lúc thị trường chạy = adverse selection ⇒ có thể **làm sổ live TỆ ĐI**.
(iii) **Thẩm quyền:** đây là thay đổi money-path ⇒ theo ARCHITECTURE, S3 Risk có quyền phủ quyết
tuyệt đối và user phải duyệt. Tôi đề xuất **shadow-mode trước**: ghi "lệnh passive lẽ ra đã đặt ở
đâu, có được fill không" **song song** mà KHÔNG đổi hành vi đặt lệnh — thu được toàn bộ giá trị dữ
liệu với **rủi ro bằng 0**. Chỉ sau khi shadow-mode cho thấy fill-rate đủ mới đề xuất bật thật.
**⇒ Khuyến nghị cụ thể: chạy shadow-mode ngay; KHÔNG đổi execution path trước khi có số.**

**TIER A (shadow-mode) / B (bật thật, cần Risk + user).** 0 look alpha.

---

#### **F21 — Cung cấp thanh khoản có chọn lọc: chỉ quote khi trạng thái ít độc**

**MECHANISM.** `[LIT]` Glosten & Milgrom (1985, JFE) — spread tồn tại vì adverse selection; MM có
lãi khi phân biệt được flow có thông tin và flow thanh khoản. `[LIT]` Easley, López de Prado &
O'Hara (2012, RFS) VPIN như đại lượng "độc tính" của flow — **đánh dấu: VPIN gây tranh cãi**,
`[LIT]` Andersen & Bondarenko (2014) phản biện mạnh; nên VPIN dùng như *một* ứng viên đại lượng,
không phải chân lý. `[LIT]` Nagel (2012) — phần thưởng cho cung cấp thanh khoản tập trung trong
stress, gần 0 ngoài đó ⇒ **chọn lọc thời điểm là toàn bộ trò chơi**.

**GRAVEYARD-CHECK.** Corpse: **rsi2-maker** (edge = fill artifact). F21 lật ngược bài toán: rsi2 hỏi
"tín hiệu này có edge nếu tôi được fill không?"; F21 hỏi "khi nào thì việc **được fill** là có lãi?" —
tức nó **đo trực tiếp cái mà rsi2 phải giả định**. Không hồi sinh rsi2; nếu F21 cho kết quả, rsi2 mới
được xét lại qua đúng điều kiện hồi sinh đã ghi.

**DATA.** L2 (ĐANG TẮT) + trades + log fill của F20. ⇒ 2027-Q1, phụ thuộc F20.

**FAILURE MODES.** (i) Ở size của Lab, rebate/edge maker có thể nhỏ hơn chi phí vận hành và rủi ro
tồn kho ⇒ kill-type 2. (ii) HL không có rebate maker hào phóng như một số venue ⇒ biên mỏng
(`[SPEC]` cần S1 xác nhận biểu phí hiện hành). (iii) Đây là chiến lược **capacity-nhỏ và cạnh tranh
bằng hạ tầng** — cần đánh giá tỉnh táo xem Lab có muốn vào cuộc đua đó không.
**Kill-type dự kiến: 2.**

**TIER B/C (phụ thuộc F20).**

---

### TIER C — suy đoán, dữ liệu yếu, hoặc giá trị kỳ vọng thấp (chỉ chạy khi lane A/B trống)

---

**F22 — Options-implied (DVOL / skew 25-delta) như SIZING PRIOR, không phải cổng định hướng.**
MECHANISM: `[LIT]` Bollerslev, Tauchen & Zhou (2009, RFS) và `[LIT]` Carr & Wu (2009, RFS) —
variance risk premium là hiệu ứng vững; skew rủi ro-trung tính chứa thông tin định hướng ở equity
(`[LIT]` Conrad, Dittmar & Ghysels 2013 — **độ chắc chắn trung bình**).
GRAVEYARD-CHECK: corpse **F&G/sentiment overlay** (redundant với franchise). Khác biệt thật: F&G là
composite mà đầu vào phần lớn **dẫn xuất từ giá** ⇒ redundant theo cấu tạo; IV/skew là **giá của một
chứng khoán khác**, do một nhóm người khác (dealer/tổ chức) định. Nhưng khác biệt này **chưa đủ** để
thoát khỏi phán quyết "overlay lên franchise = đã chết 4 lần" ⇒ vì vậy tôi chỉ đề xuất dạng
**sizing prior** (như R2 halving), không phải cổng long/flat.
DATA: ❌ cần thu Deribit (public API; `[SPEC]` DVOL có lịch sử vài năm — S1 xác minh).
FAILURE: kill-type 4 (redundant franchise) — xác suất cao. **TIER C.**

**F23 — Pinning quanh expiry options tháng của Deribit.**
MECHANISM: `[LIT]` **Ni, Pearson & Poteshman (2005, JFE)** — giá cổ phiếu bị "ghim" quanh strike
vào ngày đáo hạn do hedging của dealer. Crypto: expiry Deribit hàng tháng lớn so với volume spot.
GRAVEYARD-CHECK: corpse **calendar/seasonality** — nhưng đó là lịch generic (thứ trong tuần, tháng,
chu kỳ tổng thống); đây là một **sự kiện cơ học có counterparty và cơ chế cụ thể**. Khác biệt hợp lệ
nhưng mỏng.
DATA: ❌ cần OI theo strike (thu forward) — chỉ ngày expiry và giá settle là có sẵn.
FAILURE: n nhỏ (~12 expiry/năm), kill-type 3. **TIER C.**

**F24 — Phân rã return của factor theo phiên trong ngày (chẩn đoán, phục vụ định thời thực thi).**
MECHANISM: `[LIT]` **Lou, Polk & Skouras (2019, JFE), "A tug of war: Overnight versus intraday
expected returns"** — momentum kiếm tiền qua đêm, reversal trong phiên; tức **cùng một factor có
dấu khác nhau theo thời điểm trong ngày**. Crypto 24/7 không có "overnight" nhưng có phiên
Á/Âu/Mỹ rõ rệt.
GRAVEYARD-CHECK: corpse **session/time-of-day hourly** (chết vì cần ≤3.8bp). Khác: đây **không phải
một sổ**, mà là chẩn đoán "factor kiếm tiền vào giờ nào" ⇒ sản phẩm là luật định thời cho lệnh của
sổ đã có, chi phí biên ≈ 0 (cùng logic với F11).
DATA: cần intraday cho nhiều coin — `binance/` có 1m-1d nhưng **CURATED 43 coin ⇒ cấm dùng cho XS
claim** (DATA.md). ⇒ chỉ làm được dạng TS trên majors, giá trị hẹp. **TIER C.**

**F25 — Reversal ngắn hạn có điều kiện trạng thái stress toàn thị trường.**
MECHANISM: `[LIT]` Nagel (2012, RFS) — lợi nhuận reversal ≈ 0 khi bình thường, tăng vọt khi VIX cao.
GRAVEYARD-CHECK: **Đây là mục gần corpse nhất trong cả tài liệu và tôi ghi rõ điều đó.** Corpse:
XS reversal 1-3d (H22/H25, net âm mọi hold), I3_rev5_in_hiamihud (0), I6_crash_in_hivolz (0), và
kết luận chung của family interactions ("conditioning làm alpha TỆ hơn base 5/6"). Khác biệt duy
nhất còn lại: Nagel điều kiện trên **trạng thái vol TOÀN THỊ TRƯỜNG** (một chuỗi thời gian), còn
I3/I6 điều kiện trên **rank chéo trong ngày** (cross-sectional) — thật sự là hai phép điều kiện khác
nhau. Nhưng khác biệt đó mỏng, và kể cả nếu sống thì nó là chiến lược **cung cấp thanh khoản** ⇒ rơi
đúng vào bức tường maker-fill chưa certify.
**Đề xuất: KHÔNG chạy trong quý này.** Ghi vào đây để lần sau ai nghĩ ra ý này thì thấy nó đã được
cân nhắc và bị hoãn có lý do. **TIER C (hoãn).**

---

## §4. NÂNG CẤP PHƯƠNG PHÁP / HẠ TẦNG (điều kiện tiên quyết cho §3)

Đây không phải hypothesis nhưng **F1/F3/F4 không chạy được nếu thiếu M1/M3/M5**.

**M1 — Mô hình chi phí theo coin, thay 6.5bps phẳng.**
6.5bps/side phẳng cho mọi coin ở mọi tier là giả định thiên lệch **có hướng**: nó quá đắt cho
top-10 và quá rẻ cho rank 100+. Mọi kết luận về tier (F1, F4) phụ thuộc vào chỗ này.
Đề xuất: hiệu chuẩn square-root law (`[LIT]` Tóth et al. 2011; Almgren et al. 2005) bằng
impact price của HL (F13), rồi áp lên ADV của panel Binance. Đóng băng công thức TRƯỚC khi chạy F1.
Ghi rõ: đây là **mô hình**, không phải fill thật; fill thật chỉ đến từ F20.

**M2 — crash-strip không trung lập với dấu skew: bổ sung, không thay thế.**
crash-strip (bỏ top-20 ngày) là công tắc giết hiệu quả nhất của Lab (23/24 ở H28) và nó đã cứu Lab
khỏi nhiều tự lừa. Nhưng nó **giả định ngầm rằng pnl tập trung đuôi phải = artifact**. Với các cơ chế
mà literature nói **phải** có skew dương — cung cấp thanh khoản trong stress (Nagel 2012), event-driven,
áp lực giá bị ép (Coval-Stafford) — việc bỏ top-20 ngày chính là bỏ đi **đúng phần return mà cơ chế
hứa hẹn**. Ngược lại với momentum (skew ÂM, `[LIT]` Barroso & Santa-Clara 2015) thì crash-strip là
phép thử rất đúng chỗ.
Đề xuất **không bỏ crash-strip** mà thêm hai điều:
(a) PREREG phải khai **dấu skew kỳ vọng của cơ chế** trước khi chạy;
(b) với cơ chế skew-dương-theo-thiết-kế, bổ sung một phép thử ít thiên lệch hơn — winsorize ở
phân vị 99 (giữ sự kiện, giới hạn ảnh hưởng) và **block bootstrap** trên pnl — thay vì chỉ truncation
top-20. Verdict vẫn cần cả hai, nhưng lý do KILL phải nói rõ phép nào giết.
`[SPEC]` Đây là ý kiến phương pháp của tôi, không phải trích dẫn một paper cụ thể.

**M3 — Banding / partial adjustment như một chế độ của harness** (điều kiện của F3).
Thêm vào `ls_returns`: chỉ giao dịch tên vượt ngưỡng lệch |w_target − w_current| > band. Khác
`hold=N` (đóng băng tín hiệu) về cơ chế — xem F3.

**M4 — `Base` phải mang được panel PHI-GIÁ.**
Hiện `load_panel` chỉ đọc daily klines ⇒ funding/OI/supply/địa chỉ phải vá cục bộ (H08, hl-xsmom đã
phải làm). Với Tier B toàn bộ là dữ liệu phi-giá, đây thành nút cổ chai. Đề xuất: `Base` nhận
`extra: dict[str, DataFrame]` căn theo cùng index/columns, với một trường bắt buộc "biết được lúc nào"
(timestamp semantics) theo DATA.md §5.

**M5 — Chế độ cấu trúc sổ `short_index=True`** (điều kiện của F2).

**M6 — Ngân sách multiplicity phải mang theo cả agenda v1.**
Sweep-wide hiện đã ~312 (dẫn trong PREREG hl-universe-factors). Agenda v2 đề xuất thêm ~160 look
(§6). Mọi `family_dsr` phải cộng dồn, không reset. `[LIT]` Harvey, Liu & Zhu (2016, RFS) — ngưỡng
t-stat cho factor mới phải cao hơn nhiều so với 2.0 khi tính đa kiểm định; Lab dùng DSR nên đã đúng
hướng, chỉ cần giữ kỷ luật cộng dồn.

---

## §5. HÀNH ĐỘNG DỮ LIỆU KHẨN (không backfill được — mỗi ngày trễ là mất vĩnh viễn)

Xếp theo "mất bao nhiêu nếu trễ 30 ngày":

| # | Việc | Chặn hypothesis nào | Ghi chú |
|---|---|---|---|
| 1 | **Bật collector HLP-vault** (poll `clearinghouseState` vault công khai, 1-5 phút) | **F9** | Payload vài KB/ngày. **Chưa tồn tại — cần viết.** Bước 0: xác minh API có breakdown theo coin không |
| 2 | **Mở rộng `hl_trades_ws` từ 3 → ≥13 coin** | **F14, F16, F17** | DATA.md nói 3 coin, README collector nói 13 — **mâu thuẫn, S1 xác minh và sửa**. Cross-section 3 coin = vô dụng |
| 3 | **Bật lại L2 với cadence an toàn 429** | **F14 (OFI đủ), F15, F21**, và điều kiện hồi sinh của rsi2 | Đã là việc ưu tiên trong DATA.md §4 từ trước. Cân nhắc IP riêng / ít coin hơn / cadence thưa hơn |
| 4 | Xác minh cơ chế settle funding của HL (rời rạc theo giờ hay accrual liên tục) | **F11** | Trả lời sai ⇒ mất cả campaign. Chi phí: đọc docs, 1 giờ |
| 5 | Thu circulating-supply lịch sử (CoinGecko free) + khảo sát nguồn lịch unlock | **F10** | Có lịch sử ⇒ không phải chờ forward |
| 6 | Thu flow ETF spot hàng ngày từ 2024-01 | **F19** | Có lịch sử; chú ý restatement |
| 7 | (đã có trong DATA.md) resume funding backfill; vá lỗ AVAX từ 2024-07; chuyển panel HL vào `data_store/` + cron tháng | H08 kế thừa, M1/M7 monitor | `hl_forward` **không có trong `_manifest.jsonl`** — nên đăng ký |

---

## §6. NGÂN SÁCH LOOK ĐỀ XUẤT CHO AGENDA v2

| Nhóm | Look |
|---|---|
| F1 + F2 + F4 (một PREREG hợp nhất "moderator", double-sort tier × no_spot) | 74 |
| F3 banding | 12 |
| F5 coin-age overlay (+placebo) | 8 |
| F6 HL listing event | 6 |
| F8 H18 đóng (nếu PM muốn chốt bằng số) | 0-2 |
| F12 pilot BTC (Tier A) | 4 |
| Tier B (F9 6, F10 12, F11 6, F12 8, F13 4, F14 12, F16 2+6, F17 8, F18 4, F19 4) | 72 |
| **Tổng đề xuất agenda v2** | **~180** |

Cộng dồn sweep-wide: ~312 (hiện tại) + ~180 = **~492**. Mọi DSR phải dùng con số cộng dồn này.
Hệ quả thẳng thắn: với n_trials ~500, ngưỡng DSR-implied sẽ rất cao (H28 đã cho thấy ở n=158,
best look DSR chỉ 0.787). **Nghĩa là: một alpha mới muốn qua G3 bằng backtest gần như là không thể.**
Đây không phải lý do dừng nghiên cứu — đó là lý do **agenda v2 nghiêng hẳn về (a) moderator test
làm tăng giá trị công việc cũ, (b) dữ liệu mới nơi n_trials bắt đầu lại từ đầu với cơ chế khác,
(c) execution nơi thước đo là chi phí đo được chứ không phải Sharpe cần deflate.**

---

## §7. TOP-3 KHUYẾN NGHỊ

### 1. **F1 (+F2, +F4) — "chúng ta đã đo góc bị arbitrage nhiều nhất"**

Lý do xếp số 1:
- Đây là đề xuất duy nhất **làm tăng giá trị của 700+ look đã chạy** thay vì thêm look mới. Nếu
  moderator có tác dụng, một phần graveyard được đọc lại kèm điều kiện capacity; nếu không, Lab đóng
  XS với độ chắc chắn cao hơn hẳn "chúng tôi đã test top-50".
- Nó có **bằng chứng nội bộ**, không chỉ literature: mom7 ≈0 trên rổ Binance top-50 → +0.59/+0.81
  trên rổ HL top-30, và hl-xsmom đã loại trừ hai lời giải thích cạnh tranh (coin HL-only, listing-drift).
- Nó là **phép OOS thật sự duy nhất khả thi cho M7**. M7 bị peek, DSR 0.001, 2.3 năm, trần
  FORWARD-WATCH vĩnh viễn — không có đường nào nâng hạng bằng chính dữ liệu HL. Nhưng nếu cơ chế là
  *tier*, thì nó phải tái hiện trên panel Binance ở tier tương đương, **trên 2 chu kỳ halving, dữ liệu
  chưa từng bị nhìn ở tier đó**. Đó là cách duy nhất biến một lead peeked thành một câu hỏi trả lời được.
- Chi phí: panel đã có, lib đã có. Chỉ cần M1 (cost model) đóng băng trước.
- Rủi ro chính đã biết và đo được: cost ở tier thấp (M1), và EW-microcap artifact (báo cả hai weighting).

### 2. **F9 — bật collector HLP-vault HÔM NAY (và mở rộng trades lên ≥13 coin cùng lúc)**

Lý do xếp số 2 dù chưa test được tới ~2026-11:
- **Cơ chế hạng nhất, dữ liệu độc nhất, chi phí gần bằng 0.** Hendershott-Menkveld price-pressure
  là một trong những cơ chế microstructure vững nhất, nó dựa trên **vị thế** (không phải giá, không
  phải volume, không phải funding), và HL công khai vị thế của nhà cung cấp thanh khoản chính —
  điều mà không venue tập trung nào khác cho miễn phí.
- **Không backfill được.** Đây là toàn bộ lập luận. Quyết định hôm nay không phải "có nên nghiên cứu
  HLP inventory không" mà là "có nên trả một giờ công để giữ quyền chọn đó không". Trễ 90 ngày =
  mất 90 ngày, vĩnh viễn.
- Cùng logic áp cho việc **mở rộng `hl_trades_ws` từ 3 lên ≥13 coin**: 3 coin không làm được
  cross-section, và mỗi ngày chạy với 3 coin là một ngày dữ liệu cross-section mất luôn.
- Bước 0 trung thực: xác minh API có trả vị thế theo coin không. Nếu không, hypothesis co lại rất
  nhiều và nên biết điều đó trước khi hứa.

### 3. **F20 — lane execution, bắt đầu bằng SHADOW-MODE trên sổ live**

Lý do xếp số 3:
- Meta-conclusion của chính Lab là "**cost là kẻ giết số 1**" (drag 7-19%/yr), và blocker cứng nhất
  của Lab là "**không certify được maker-fill từ history**". Một campaign giải quyết cả hai.
- Số học: chênh taker↔maker trong cost model Tier-2 hiện tại ≈ 3bps/side; ở turnover 100%/yr đó là
  ~6%/yr — **lớn hơn ann return của gần như mọi ứng viên Lab từng thấy**. Không tín hiệu mới nào có
  xác suất mang lại ngần đó với rủi ro thấp bằng.
- Nó **mở khoá dây chuyền**: rsi2 (điều kiện hồi sinh đã ghi), candlestick_reversal (PARKED),
  F15, F21, và cải thiện net Sharpe của bất cứ thứ gì Lab deploy sau này.
- **Nhưng phải làm đúng thứ tự**: shadow-mode trước (ghi "lệnh passive lẽ ra đặt ở đâu, có fill không"
  song song, **không đổi hành vi đặt lệnh**) ⇒ thu toàn bộ giá trị dữ liệu với rủi ro tiền thật = 0.
  Chỉ đề xuất đổi execution path thật sau khi có số, và khi đó phải qua Risk-gate (S3) + user duyệt.

**Á quân (hypothesis mới sắc nhất, không nằm trong top-3 vì phải chờ dữ liệu và có thể chờ cả sự kiện):**
**F12** — đảo chiều sau flush đòn bẩy điều kiện hoá trên OI. Đây là phản biện khoa học sắc nhất đối
với một kết luận đã được xác nhận 3 lần của Lab, và nó dựa trên một biến (OI) mà cả 3 lần trước
**không có trong tay**, chứ không phải trên một biến đổi khác của cùng dữ liệu. Pilot BTC 4h chạy
được ngay từ `effort/` — nên chạy pilot trước khi cam kết campaign.

---

## §8. NHỮNG THỨ TÔI CỐ TÌNH **KHÔNG** ĐỀ XUẤT (và lý do)

Ghi lại để PM không phải đoán, và để lần sau ai nghĩ ra thì biết đã được cân nhắc:

| Ý tưởng | Vì sao bị loại |
|---|---|
| Bất kỳ biến đổi funding nào (spread, vol, percentile, term-structure, basis) | Luật 3-strike đã đóng hướng; F4 chạm vào funding **chỉ qua biến ràng buộc arbitrage** và có phiên bản không-funding chạy trước |
| Thêm feature XS daily từ price/volume (bất kỳ tên nào) | CAMPAIGN-SUMMARY tuyên bố bão hoà với 134 look; thêm cái thứ 135 là alpha-spam, ARCHITECTURE §27 cấm |
| Beta/correlation-structure biến thể (BAB có điều kiện, beta bất đối xứng…) | 0/18, và cơ chế BAB **không tồn tại** ở perp (không có ràng buộc đòn bẩy) — đây là kill cơ chế, không phải kill thống kê |
| Bất kỳ overlay nào lên franchise (sentiment, breadth, macro, on-chain, ETF-flow dạng cổng) | Đã chết 4 lần độc lập với cùng cơ chế (redundant). F19 được xếp **cuối** Tier B đúng vì rủi ro này; F22 xếp C |
| Mechanical PA / pattern nến ở bất kỳ timeframe nào | 11 corpse, entry zero-info **kể cả zero-fee** — kill sạch nhất trong graveyard |
| Short-side event (short post-crash ISOLATED) | Đuôi phải đã giết listing-drift-short; crash-event nói rõ chỉ mở với PREREG lấy tail-analysis làm trung tâm. Không đề xuất trong quý này |
| Hồi sinh I1 (mom trong low-vol) như một alpha | interactions FINDINGS ghi rõ "chỉ mở lại bằng PREREG MỚI", và nó gần lãnh địa quality/low-vol của franchise. Nó **xuất hiện trong F3 như đối tượng của phép thử phương pháp**, không phải như ứng viên |
| Bất kỳ thứ gì cần lịch sử L2/liquidation dài | Không tồn tại và không mua được free; HL không có liquidation feed công khai (DATA.md kết luận cứng) |
| Chuyển sang thị trường VN / US equity | Ngoài phạm vi Lab; VN factors 0/3 |

---

## §9. TRÌNH TỰ ĐỀ XUẤT THEO QUÝ

**2026-09 (tuần 1) — không cần chờ gì:**
- S1: hành động dữ liệu #1-#4 ở §5 (HLP collector, mở rộng trades, L2, xác minh funding settle).
  *Đây là việc khẩn nhất trong toàn bộ tài liệu.*
- Core/PM: M1 (cost model theo tier) + M5 (short_index) + M3 (banding) vào `alpha_lib`.
- PM: quyết F8 (đóng H18 bằng lập luận executability) để giải phóng budget.
- Risk/PM: phê duyệt **shadow-mode** của F20 (rủi ro tiền = 0).

**2026-09 → 2026-10 — Tier A:**
- PREREG hợp nhất **F1+F2+F4** (moderator), có descriptive check "HL top-30 nằm ở rank ADV Binance
  nào" chạy TRƯỚC và ghi cả hai nhánh giải thích.
- F5 (coin-age overlay, rẻ), F12-pilot trên BTC từ `effort/`, F6 (HL listing event).
- F3 banding sau khi M3 xong.

**2026-11 → 2026-12 — Tier B mở khoá dần:**
- ~30 ngày ctx ⇒ **F13** cost model (nuôi ngược lại M1).
- ~60 ngày ⇒ **F11** funding-stamp, **F18** premium.
- ~90 ngày ⇒ **F9** HLP inventory, **F14** OFI, **F16** gate persistence địa chỉ, **F17** breadth.
- **F12** campaign XS — chỉ khi có đủ sự kiện flush; nếu không thì BLOCKED-DATA, không phải KILL.
- **F10** unlock, **F19** ETF flow (sau khi thu xong, không phụ thuộc forward).

**Xuyên suốt:** chấm 7 forward monitor (M1-M7) theo lịch đã cam kết trong `FORWARD-MONITORS.md` —
đây là nghĩa vụ đã đăng ký, không phải việc tuỳ chọn, và M7 sẽ có điểm đầu tiên từ 2026-09.

---

## §10. TRÍCH DẪN & MỨC ĐỘ CHẮC CHẮN

**HARD RULE đã tuân thủ:** không có số liệu nào từ paper được trích trong tài liệu này. Mọi con số
đều đến từ file trong repo (có đường dẫn). Trích dẫn học thuật chỉ dùng ở mức **tên/tác giả/năm +
kết luận định tính**.

**Cao (tôi tin tên/tác giả/kết luận định tính là đúng):**
Kyle (1985, Econometrica) · Glosten & Milgrom (1985, JFE) · Shleifer (1986, JF) · Harris & Gurel
(1986, JF) · Jegadeesh (1990, JF) · Lehmann (1990, QJE) · Ritter (1991, JF) · Campbell, Grossman &
Wang (1993, QJE) · Hasbrouck (1995, JF) · Carhart (1997, JF) · Shleifer & Vishny (1997, JF) ·
Field & Hanka (2001, JF) · Chen, Hong & Stein (2002, JFE) · Ni, Pearson & Poteshman (2005, JFE) ·
Coval & Stafford (2007, JFE) · Avellaneda & Stoikov (2008, Quantitative Finance) · Bollerslev,
Tauchen & Zhou (2009, RFS) · Carr & Wu (2009, RFS) · Kumar (2009, JF) · Bali, Cakici & Whitelaw
(2011, JFE) · Easley, López de Prado & O'Hara (2012, RFS) · Nagel (2012, RFS) · Stambaugh, Yu &
Yuan (2012, JFE) · Gârleanu & Pedersen (2013, JF) · Cont, Kukanov & Stoikov (2014, J. Financial
Econometrics) · Frazzini & Pedersen (2014, JFE) · Hendershott & Menkveld (2014, JFE) · Barroso &
Santa-Clara (2015, JFE) · Budish, Cramton & Shim (2015, QJE) · Harvey, Liu & Zhu (2016, RFS) ·
McLean & Pontiff (2016, JF) · Novy-Marx & Velikov (2016, RFS) · Moreira & Muir (2017, JF) ·
Ben-David, Franzoni & Moussawi (2018, JF) · Lou, Polk & Skouras (2019, JFE) · Makarov & Schoar
(2020, JFE) · Hou, Xue & Zhang (2020, RFS) · Boehmer, Jones, Zhang & Zhang (2021, JF) ·
Liu & Tsyvinski (2021, RFS) · Liu, Tsyvinski & Wu (2022, JF).

**Trung bình (tôi tin kết luận định tính, có thể lệch về venue/năm/tên đồng tác giả):**
Almgren và cộng sự (2005, Risk) · Comerton-Forde và cộng sự (2010, JF) · Petajisto (2011,
J. Empirical Finance) · Tóth và cộng sự (2011, Physical Review X) · Conrad, Dittmar & Ghysels
(2013, JF) · Andersen & Bondarenko (2014, J. Financial Markets) · Moallemi & Yuan (~2016, working
paper) · Stoikov (2018, Quantitative Finance) · Grobys & Sapkota (2019, Economics Letters) ·
Baur & Dimpfl (2019, J. Futures Markets) · Brown, Davies & Ringgenberg (2021, Review of Finance) ·
Cont, Cucuringu & Zhang (~2023) · Milionis, Moallemi, Roughgarden & Zhang (2022, working paper,
loss-versus-rebalancing) · Barbon & Ranaldo (working paper, chất lượng thị trường CEX vs DEX).

**`[SPEC]` — suy đoán của tôi, không có paper chống lưng:** áp dụng riêng của limits-of-arbitrage
cho perp-không-spot (F4) · hiệu ứng listing HL cụ thể (F6) · giả định HLP expose vị thế theo coin
(F9) · tính sẵn có/độ dài lịch sử của nguồn unlock và DVOL (F10, F22) · biểu phí maker hiện hành
của HL (F21) · đề xuất phương pháp M2 (winsorize + block bootstrap bổ sung cho crash-strip).

**Không có paper nào về Hyperliquid được trích** — tôi không nắm chắc tài liệu học thuật về venue
này, nên mọi hypothesis HL-native ở đây được xây trên **cơ chế tổng quát đã công bố + đặc điểm
venue quan sát được từ chính repo**, và được đánh dấu như vậy.

---

*Hết đề xuất. Không có look nào được chạy, không có verdict nào được cấp, không có file nào ngoài
thư mục campaign này bị chạm tới.*
