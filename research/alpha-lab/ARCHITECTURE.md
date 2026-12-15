# ALPHA LAB — Kiến trúc tổ chức nghiên cứu alpha kiểu WorldQuant cho Hyperliquid

*PM/Chief Quant, 2026-08-29. Tài liệu vận hành — mọi campaign mới PHẢI theo quy trình ở đây.*

Lab này KHÔNG xây từ giấy trắng. Nó chính thức hoá và hợp nhất những gì michu đã làm
qua ~30 campaign (opus5-sweep, alpha-factory-2026-08, strategy-fable…): PREREG đóng băng
trước khi tính, TEST chạy một lần, pass-bar cơ học, kill có cơ chế. Cái mới ở đây:
**một harness chuẩn duy nhất (`alpha_lib.py`), một schema kết quả duy nhất, một registry +
graveyard tập trung, và gate thống kê (DSR, momentum-neutralization) được nối cứng vào
harness thay vì tuỳ nghi.**

Nguyên tắc bất biến (đã trả giá để học được — xem `registry/GRAVEYARD.md`):
1. OOS > IS; TEST chạy đúng MỘT lần sau khi PREREG đóng băng.
2. Cost-adjusted > gross (rsi2-maker chết vì fill; MR taker chết vì phí).
3. Universe phải PIT + survivorship-free (curated-43 từng bóp méo cả hai chiều kết quả).
4. Mọi look đều được đếm vào multiplicity budget (forking-paths counted).
5. Alpha "mới" phải orthogonal với momentum + franchise (path-drawdown = momentum trá hình).
6. KHÔNG BỊA SỐ. Thiếu dữ liệu → ghi BLOCKED-DATA, xây pipeline, không mô phỏng giả.
7. Validate qua production path (`run_from_config`) trước khi nói về tiền thật (sim-mirage
   xs_momentum: +195% sim → −2.2% engine).

---

## A. KIẾN TRÚC AGENT

WorldQuant có 15 vai; michu có 5 session thường trực + subagent theo campaign. Vai trò là
**"mũ" được cưỡng chế bằng protocol artifact** (PREREG/FINDINGS/QA re-run), không phải 15
process. Điểm mấu chốt giữ được tinh thần WQ: **người đề xuất ≠ người kiểm chứng ≠ người
phê duyệt**, và validator có động cơ ngược với researcher.

| Vai WQ | Ai đảm nhận | Nhiệm vụ | Input → Output | Quyền hạn |
|---|---|---|---|---|
| **Research Director** | S0 `pm` (session này) | Agenda, phân công, chống trùng lặp, adjudicate verdict, quản registry+graveyard | AGENDA.md, FINDINGS → verdict, cập nhật registry, báo user | Quyết định cuối; KHÔNG tự QA công trình của mình |
| **Foundation Analyst** | Mũ của PM + trường `MECHANISM` bắt buộc trong PREREG | Trả lời "tại sao predictability có thể tồn tại?" trước khi cho chạy | Market observation → cơ chế (risk premium / behavioral / microstructure / artifact?) | Veto hypothesis không có cơ chế |
| **Data Researcher** | S1 `data` | Collectors, backfill, Data Dictionary (`DATA.md`), kiểm look-ahead ở tầng dữ liệu | Nguồn HL/Binance → parquet store + manifest | Chặn dataset chưa rõ PIT-cleanliness |
| **Alpha Researcher / Engineer / Generator** | Subagent theo family (fork/opus5), 1 family = 1 researcher | Viết PREREG (đóng băng), implement bằng `alpha_lib`, chạy, viết FINDINGS | PREREG.txt → harness.py + results.csv + FINDINGS.md | Chỉ được thêm alpha TRƯỚC khi thấy kết quả |
| **Fast Backtester** | `alpha_lib.py` (Tier-1, xem §D) | Sàng nhanh XS daily, cost 6.5bps | alpha DataFrame → pnl, gate G1 | Không được tuyên "validated" |
| **Backtest Engineer** | S2 `core` (sở hữu `hlbot/backtest/`, `brokers/sim.py`) | Tier-2 engine: fees/funding/slippage/dwell-fill; parity backtest↔live | ứng viên Tier-1 → engine run | Sửa cost model cần QA review |
| **Statistician / Adversarial Validator** | S4 `qa` + gate G2-G3 nối cứng trong lib | GIẾT alpha: repro độc lập, DSR, neutralization, sub-period, cost-perturbation | results + code → VERDICT_*.md | Đã có tiền lệ: QA repro xs-momentum exact rồi phát hiện regime-fragility |
| **Alpha Reviewer** | S4 `qa` (độc lập với researcher) | Review theo format chuẩn (§E.4) | FINDINGS → review + verdict đề xuất | Verdict "VALIDATED" cần QA ký |
| **Portfolio Constructor** | S0 `pm`, protocol ensemble-prereg (đóng băng trước khi thấy component) | Corr matrix giữa alpha pnl, chọn theo diversification | registry pnl series → tổ hợp đề xuất | Ưu tiên orthogonality > Sharpe đơn lẻ |
| **Risk Manager** | S3 `risk` | Veto; Risk-gate trước forward/live; limits (vol-target ≥$2k rule, $10-min HL) | ứng viên → gate PASS/FAIL | Quyền phủ quyết tuyệt đối trước live |
| **Execution Specialist** | S3 `risk` + maker-fill infra (`sim.py` dwell/penetration + `RestingFillLog`) | "Alpha còn sống sau khi phải THỰC SỰ giao dịch?" — maker fill-rate, adverse selection, 429/ratelimit | signal → executable check | REJECT nếu edge = fill artifact (tiền lệ rsi2) |
| **Regime Detector** | Cột conditioning chuẩn trong lib + monitors (`xsmom_monitor`, dispersion watch) | SMA200-state, vol regime, dispersion, months-since-halving trên mọi FINDINGS | pnl → per-regime breakdown | Bắt buộc: "alpha có trả tiền khi franchise FLAT không?" |

Giao tiếp: **team bus maildir** (`team/inbox/<role>/`, `team/bin/send.sh`) + research artifact
(PREREG/FINDINGS/VERDICT trong thư mục campaign). PM giữ global state ở
`registry/ALPHA-INDEX.md`. Commit theo `team/COMMIT-PROTOCOL.md` (pathspec + COMMIT-LOCK).

Chống trùng lặp: trước khi mở campaign, researcher PHẢI grep `registry/GRAVEYARD.md`
và ghi vào PREREG mục `GRAVEYARD-CHECK: <những corpse gần nhất + vì sao cái này khác>`.

## B. KIẾN TRÚC DỮ LIỆU

→ Tài liệu riêng: **`DATA.md`** (Data Dictionary đầy đủ, hiện trạng từng store, gaps,
collector ops). Tóm tắt: panel nghiên cứu chính = 684 perp survivorship-free (2019-09→nay);
funding HL 174 coin về 2023-05; microstructure forward (trades/L2/ctx) mới thu từ
2026-08-26 — order-book/order-flow alpha là "alpha của quý sau", chưa test được hôm nay.

## C. ALPHA EXPRESSION LANGUAGE

Quyết định thiết kế: **không xây DSL interpreter** (YAGNI — chưa có nhu cầu auto-generate
hàng nghìn formula, và §27 cấm alpha-spam). Thay vào đó:

1. **Vocabulary = hàm trong `alpha_lib.py`**, tên theo chuẩn WQ, pandas thuần, mọi `ts_*`
   là suffix-window (không look-ahead by construction):
   `xs_rank, xs_zscore, ts_mean, ts_std, ts_sum, ts_min, ts_max, ts_rank, ts_zscore,
   ts_corr, delta, delay, decay_linear, winsorize_xs` (+ numpy `sign/log/sqrt/abs` trực tiếp).
2. **Formula string** (human+machine readable) ghi trong PREREG và registry, ví dụ:
   `A2_amihud = ts_mean(abs(ret) / qvol, 20)`;
   `A4_divergence = sign(delta(close,5)/delay(close,5)) * ts_zscore(qvol_5, 60)`.
   Formula string phải khớp code 1-1; QA đối chiếu khi review.
3. **Định danh**: `<family>/<name>` + direction (+/−) + hold (1/5). Version khi đổi tham số:
   `name_v2`, không ghi đè kết quả cũ.
4. Mở rộng operator: thêm hàm vào `alpha_lib.py` + 1 dòng docstring; Core/QA review nếu
   operator có rủi ro leakage (vd bất kỳ thứ gì dùng `shift(-n)` bị CẤM tuyệt đối).

## D. KIẾN TRÚC BACKTEST — 3 TẦNG

**Tier-1 — XS screening (`alpha_lib.py`, STAGE 1 DISCOVERY):**
ngữ nghĩa canonical ghi ở docstring của lib (panel 684, PIT top-50 ADV30 shift-1,
tercile L/S gross 1.0, 6.5bps/side, shift-1 earn, TRAIN/TEST cố định, 2 chiều = 2 look).
Nhanh, đủ thật để giết; KHÔNG đủ để tuyên validated. Sáu harness cũ của alpha-factory
là tiền thân — campaign mới bắt buộc import lib, không copy-paste nữa.
Lưu ý so sánh lịch sử: legacy families khác nhau gross (beta-structure 2.0 vs chuẩn 1.0)
và eligibility → so Sharpe được, so ann/turnover phải quy đổi.

**Tier-2 — Engine validation (hlbot, STAGE 2):**
`run_from_config` qua `Engine` + `SimBroker`: maker/taker bps, slippage bps trên market
fill, funding accrual theo giờ, guardian, sizing, `$10-min` HL. Claim maker-fill phải bật
`fill_min_penetration`/`fill_dwell_bars` + `record_fill_log` (bài học: fill model lịch sử
là BRACKET không phải bound — không certify maker edge từ history, cần live-L2).
Cost constants hiện lệch 3 nơi — chuẩn: Tier-1 dùng 6.5bps/side; Tier-2 dùng
`configs/default.yaml` (taker 4.5 / maker 1.5 / slip 2.0) và PHẢI bật `funding.enabled: true`
cho mọi validation run (mặc định false hiện nay là bẫy — funding-drag từng ăn 18% của voltarget).

⚠️ **AUDIT 2026-08-30** (live-execution-audit): cho tới khi Core/Risk sửa — (1) paper/live
KHÔNG book maker fee (paper.py bỏ im lặng maker_bps) và KHÔNG book funding → mọi paper-track
nhạy maker/funding (đặc biệt candlestick_reversal) đang LẠC QUAN hệ thống, cấm dùng làm bằng
chứng promote; (2) sim funding-accrual bias +0.62%/yr (đảo dấu với sổ short) — mọi Tier-2
validation sổ SHORT phải chờ fix; (3) fee taker 4.5bps được xác nhận đúng bằng fill thật.

**Tier-3 — Forward paper (box Tokyo <server>):**
paper track chạy thật trên HL data live; đồng hồ 3 tháng sạch + Risk re-gate + user
approve trước bất kỳ live nào. Không có đường tắt từ Tier-1/2 lên live.

## E. VALIDATION FRAMEWORK — THANG GATE G0→G5

- **G0 PREREG** (trước mọi phép tính): hypothesis, MECHANISM, formula, universe, horizon,
  danh sách alpha ĐÓNG, pass-bar, multiplicity budget (số look), GRAVEYARD-CHECK,
  expected failure modes. Đóng băng = commit. Thêm alpha sau khi thấy số = campaign mới.
- **G1 Cơ học** (tự động trong `evaluate()`): TEST Sharpe ≥ 1.0; sign(TRAIN)==sign(TEST);
  |corr mom7| < 0.5; |beta mkt| < 0.3. Benchmark neutralization set (quyết định H22
  2026-08-30, luật đóng băng trong PREREG H22): {mom7-h1, mom1-h1} — mom1 bắt
  reversal-ngắn đội lốt; H22 xác nhận momentum không sống nhất quán ở horizon nào khác.
- **G2 Anti-artifact battery** (cho mọi alpha qua G1):
  (a) `resid_sharpe` — Sharpe sau momentum-neutralization (giết path-drawdown);
  (b) cost ×1.5 và entry delay +1 ngày — còn sống không?;
  (c) sub-period: per-year + PHASE-BREAKDOWN BẮT BUỘC (halving_band × btc_state, helpers
  trong alpha_lib) cho mọi look |Sharpe| ≥ 0.7 — kể cả khi KILL: một kill "sign-inconsistent"
  có thể là phase-mismatch TRAIN/TEST chứ không phải zero-info (feedback user 2026-08-29;
  panel chỉ phủ ~1.3 chu kỳ halving nên TRAIN và TEST nằm ở phase khác nhau);
  (d) đổi universe: top-30 / top-80 / bỏ top-5 coin — một coin gánh cả pnl là red flag;
  (e) crash-strip: bỏ top-20 ngày pnl (giết xs-funding-carry); LUẬT BỔ SUNG từ QA 2026-08-30:
  sổ hold>1 phải đo TOÀN BỘ battery trên SỔ TRANCHE (1/k vốn rebalance mỗi ngày — không có
  tự do lịch, là thứ live runner thật giao dịch) hoặc median-offset, KHÔNG BAO GIỜ offset đơn
  (M7/M8 lesson: (b) dương duy nhất ở offset may mắn); tiêu chí promote forward cũng đo trên
  tranche + forward crash-strip > 0;
  (f) kiểm tra "curated-universe artifact": kết quả phải đứng trên PIT universe, mọi
  tham chiếu curated-43 chỉ để so sánh;
  (g) PRICE-BASELINE CONTROL (luật thường trực từ 2026-08-30): mọi conditional-return
  study trên biến phi-giá (OI/CVD/funding/flow…) PHẢI kiểm xem một biến thuần-giá
  matched-count cùng cửa sổ có tái tạo ≥70% gap không — nếu có = kill-type 4. Đã giết
  2 campaign qua-bar-đóng-băng liên tiếp (cvd-effort E3 98%, flush-reversal 99-187%).
- **G3 DSR**: `family_dsr()` — DSR > 0.95 với n_trials = TOÀN BỘ look của family (kể cả
  look bỏ đi), cộng thêm budget sweep-wide nếu PM tuyên bố. Statistical ≠ economic:
  kèm ann return net đủ lớn để đáng build (~≥10%/yr trên gross 1.0, PM adjudicate).
- **G4 QA independent repro**: S4 re-run từ PREREG + code, không nói chuyện với researcher
  trước khi ra số (tiền lệ `strategy-qa/VERDICT_xsec_momentum.md`).
- **G5 Risk/Execution gate + forward-paper**: S3 veto quyền tuyệt đối; sau đó Tier-3.

**Verdict vocabulary** (không thêm bớt): `KILL` / `PARKED` (thiếu data/điều kiện, có trigger
hồi sinh) / `PASS-AS-PRIOR` (không đổi config, chỉ đổi sizing prior) / `FORWARD-ONLY`
(chỉ được chứng minh tiếp bằng dữ liệu tương lai) / `PHASE-LOCAL (FORWARD-ONLY)` (chỉ sống
trong một phase halving/trend-state; vì mỗi band chỉ xuất hiện 1-2 lần trong mẫu, verdict
này KHÔNG BAO GIỜ nâng được bằng backtest — chỉ forward tại occurrence kế tiếp, tiền lệ
R2 halving-prior n=3) / `PROMISING` (qua G1-G2, chờ G3-G4) / `VALIDATED` (qua G4) /
`PRODUCTION-CANDIDATE` (qua G5, chờ user).

**Kill-type taxonomy** (bắt buộc ghi trong FINDINGS khi KILL — làm resurrection logic
thành cơ học): `1 zero-info-gross` · `2 killed-by-costs/fill` · `3 killed-by-tail` ·
`4 redundant-with-franchise/momentum` · `5 self-gating` (trigger biến mất — để lại monitor $0).

**Format review** (G4, QA điền): ALPHA ID / FORMULA / HYPOTHESIS / MECHANISM / DATA /
UNIVERSE / HOLDING / IS / OOS / SHARPE / DD / TURNOVER / COST-ADJ / RESID-SHARPE / DSR /
PARAM STABILITY / CROSS-UNIVERSE / REGIME BREAKDOWN / CORR VỚI ALPHA HIỆN CÓ / RISKS /
FAILURE MODES / VERDICT.

## F. ALPHA DATABASE

Quyết định: **file-based, git-committed** (không thêm bảng Postgres lúc này — Postgres là
operational store của live; research cần diff-able + review-able. Di trú sang DB khi
số alpha > ~vài trăm).

- `results.csv` per family — schema THỐNG NHẤT = `alpha_lib.RESULTS_COLUMNS`:
  `family, alpha, direction, hold, train_sharpe, train_ann, test_sharpe, test_ann,
  test_dd, turn_yr, corr_mom, beta_mkt, resid_sharpe, verdict`.
- `registry/ALPHA-INDEX.md` — MỌI alpha đã/đang nghiên cứu: id, formula, status, verdict,
  đường dẫn PREREG/FINDINGS. PM cập nhật khi adjudicate. Đây là "global state".
- `registry/GRAVEYARD.md` — mọi corpse + kill-type + điều kiện hồi sinh. KHÔNG XOÁ.
- pnl series của alpha PROMISING+ lưu `registry/pnl/<family>__<alpha>.csv` để Portfolio
  Constructor tính corr mà không re-run.

## G. RESEARCH PIPELINE (điểm nối vào hạ tầng thật)

```
Observation/agenda (AGENDA.md, PM)
  → PREREG.txt đóng băng + GRAVEYARD-CHECK          [G0, commit trước khi chạy]
  → harness.py (import alpha_lib) → results.csv      [Tier-1, G1 tự động]
  → G2 battery (researcher chạy, QA soát)
  → FINDINGS.md + kill-type → registry update        [PM adjudicate]
  → (nếu PROMISING) G3 DSR → G4 QA re-run → VERDICT_*.md
  → (nếu VALIDATED) Tier-2 engine config → G5 Risk-gate
  → Tier-3 forward-paper (box) → 3mo clean → user quyết live
  → mọi nhánh: bài học → GRAVEYARD/MEMORY → agenda mới
```

## SCORING (xếp hạng survivor sau G3 — không dùng để cứu alpha rớt gate)

25% diversification (1−|corr| với sổ hiện có + trả tiền khi franchise flat?) ·
20% OOS robustness (walk-forward, sub-period) · 15% cost-adjusted ann ·
15% DSR margin · 10% param stability · 10% universe robustness · 5% capacity/executability.
Lý do lệch chuẩn WQ: sổ hiện tại chỉ có trend-overlay (long/flat) — thứ ta thiếu nhất
là orthogonality, không phải Sharpe.

## HAI TẦNG STAGE (nhắc lại ranh giới ngôn ngữ)

STAGE 1 nói: "đáng nghiên cứu tiếp / giết". STAGE 2 mới được nói: "validated".
Mọi văn bản gửi user phân biệt rõ *hypothetical / Tier-1 screen / engine-validated /
forward-paper / live*.

## RESEARCH MEMORY

Registry + Graveyard (repo, chi tiết) + auto-memory của PM (nén, cross-session) +
`team/decisions.md` (ADR). Quy tắc điều hướng budget: một family 0/N hai lần liên tiếp
với cùng cơ chế → đóng hướng đó trong AGENDA (đã áp dụng: funding-level, mechanical-PA,
calendar/sentiment layer đều đã đóng).
