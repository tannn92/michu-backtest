# SMC protected low → fib 0.71 + OB → buy limit 2.5R: kết quả (2026-12-11)

Pre-register: `PREREG.md` (sha `4eb9ae8d…`, commit `1b74bd8` trước khi có số). Sai lệch: `DISCLOSURES.md`.
Chạy lại: `../../.venv/bin/python run.py` (~30 giây, 10 process). Artefact: `results.csv`, `verdict.json`,
`out_run.txt`; lệnh ở `scratch/trades.parquet` (gitignore).

**HEADLINE: KILL** (primary F-4 LONG). Cả 10 ô verdict (F-4 k3/5/8, F-D, F-H × LONG/SHORT) đều KILL.

## Primary — F-4 4h, k=5, 73 perp, 2020 → 08/2026, taker 5 bps/side + funding
| side | n | hit TP | R:R | net R [CI symbol] | null cùng bracket | lift [CI symbol] | TRAIN R | TEST R | TEST lift |
|---|---|---|---|---|---|---|---|---|---|
| **LONG** | 2.209 | 28,9% | 2,42 | **+0,047** [−0,02; +0,11] | +0,026 | **+0,021** [−0,04; +0,08] | +0,17 | **−0,11** | −0,08 |
| SHORT | 1.818 | 22,0% | 2,41 | −0,170 [−0,23; −0,11] | +0,062 | **−0,231** [−0,29; −0,17] | −0,32 | +0,01 | −0,16 |

- **Hit 28,9% đúng bằng mức hoà vốn hình học** (1/(1+2,42) = 29,2%). "2.5R no guessing" = tỉ lệ thắng ngang tung xu
  có trọng số.
- **Không hơn entry ngẫu nhiên cùng SL%/TP%** (cùng coin, năm, trạng thái SMA200): lift +0,02R, CI qua 0; bootstrap
  theo ngày [−0,11; +0,16].
- **Lãi TRAIN là beta bull 2020–21 và 2023** (2021 +0,47R, 2023 +0,26R), thua 2022/2025/2026; TEST −0,11R. Bỏ 10 ngày
  tốt nhất: R −0,08, lift −0,11.
- **SHORT (mirror) tệ hơn ngẫu nhiên có ý nghĩa** (−0,23R, CI < 0, majors −0,41). Limit bán ở 0,71 của nhịp hồi trong
  downtrend bị khớp đúng lúc giá đi tiếp lên = adverse selection của lệnh chờ; khớp "cực đoan đi tiếp" lần 8.
- 84% setup không bao giờ khớp (giá lên đỉnh mới trước, hoặc hết 100 nến).

## Ablation — từng thành phần có đóng góp gì? (F-4 LONG FULL)
| biến thể | n | net R | lift vs null |
|---|---|---|---|
| primary (sweep + OB + U, fib 0,71) | 2.209 | +0,047 | +0,021 |
| **không cần sweep** (higher low thường) | 2.041 | +0,051 | +0,011 |
| **bỏ order block** | 2.940 | **+0,073** | +0,064 |
| bỏ unprotected low | 3.438 | +0,024 | +0,013 |
| fib 0,5 / 0,618 / 0,79 | 1.823 / 2.147 / 2.109 | +0,008 / +0,039 / +0,027 | −0,003 / +0,020 / +0,004 |

- **Sweep → "protected" không thêm gì:** lift_sweep −0,004R (k=3: −0,02, k=8: +0,08 nhưng chính k=8 lift_rand −0,01).
  Ở 1h, bản không sweep còn tốt hơn (+0,08 vs −0,03).
- **Order block làm tệ đi** (bỏ OB: +0,073 > +0,047). **0,71 không đặc biệt** so với 0,618/0,79.
- Không ô nào qua TEST: mọi biến thể LONG đều TRAIN dương → TEST âm (cùng một lời giải thích: beta năm bull).

## Khung phụ
F-D 1D: LONG +0,05R, lift −0,09 (n=458); SHORT 0,00R, lift −0,10. F-H 1h (12 coin): LONG −0,03R, lift 0,00; SHORT
−0,14R, lift −0,16 (CI < 0). Chi phí maker (1,5 vào/TP) chỉ cộng ~+0,005R, không đổi gì.

## Kết luận
- Mô hình **không có edge**: entry ngang ngẫu nhiên cùng bracket, phần lãi FULL của LONG là beta các năm tăng, TEST âm.
- Các khái niệm đặc trưng của nó (sweep → protected low, order block, mức 0,71) **không cái nào cộng thêm thông tin**;
  OB còn trừ.
- Phía SHORT là lỗi có hệ thống của lệnh limit ngược nhịp: bị khớp khi giá đang đi tiếp.
- Graveyard: kill-type 1 (zero-info) + 4 (phần dương = SMA200/beta). Không có điều kiện hồi sinh trên dữ liệu OHLCV.
