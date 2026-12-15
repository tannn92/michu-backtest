# H-T2 + H-T3 — kết quả (2026-10-18)

Pre-register: `PREREG.md` (commit f872588, viết trước khi có số). H-T3 chạy theo yêu cầu của user ("test nốt"), không
theo điều kiện gác của §5. Code: `run.py`, dùng nguyên máy của prism-claims-2026-09. Chạy lại: `python run.py`, mất
khoảng 30 giây. Kết quả nằm trong `results_ht2.csv`, `results_ht3.csv`, `verdict.json`.

**Sanity:** C1 V0 1D tái tạo đúng n=238, +0,65R như campaign cũ.

**Độ trung thực với ZEC (data ext tới 22/09):**
- Ladder UP **có bắt** ZEC ngày 19–21/09. Node time-at-price từ dưới lên là 23 → 13 → 3–6, và close nằm trong node
  trên cùng. Pattern khớp với cách tác giả đọc.
- Target thì lệch: port ra **871** (mép trên của node 781–871). TV có thêm một node khoảng 1.000–1.078, vì TV dùng
  khoảng 80 hàng tuyến tính còn port dùng bin log 1%.
- Ngày 22/09 (close 1.630) nằm ngoài extent của node trên cùng nên ladder không bắn.

## Verdict

| Giả thuyết | Verdict | Lý do chính |
|---|---|---|
| H-T2 (A) standalone, 1D | **INCONCLUSIVE, nghiêng KILL** | FULL +0,30R so với null +0,04, lift +0,27R nhưng CI [−0,04, +0,61]. TRAIN +0,43R, **TEST −0,01R (lift −0,14)**. Majors −0,84R (n=11). |
| H-T2 (B) lồng trên C1 V0 | **N-BLOCKED** | Chỉ **1/238** signal V0 trùng với ladder. Hai pattern gần như không bao giờ xảy ra cùng lúc. |
| H-T3 Unaccepted theo mức giá | **KILL** | Lift so với N-dist **+0,2 pp** (CI [−0,4, +0,9]), n=16.466. Các mức Unaccepted còn được chạm lại **ít hơn** các mức Revisited cùng khoảng cách (40,2% so với 44,4%). |

### H-T2 chi tiết (1D, ALL, FULL)
- **Tỉ lệ chạm target trong 40 bar:** 59,3% so với null 47,1%, tức +12 pp (CI > 0). Nhưng TRAIN +20 pp, còn TEST
  **−6,5 pp**.
- **Theo hướng:** phía **SHORT**, đúng là kiểu lệnh ZEC của tác giả (fade đỉnh bậc thang tăng), cho **−0,06R, tệ hơn
  null +0,14R** (n=39). Toàn bộ lợi nhuận nằm ở phía LONG (fade đáy bậc thang giảm): +0,50R so với −0,02R (n=72).
- **Theo năm:** 2023 chiếm 49/111 lệnh, +0,69R (alt tạo đáy). 2024 +0,25R, 2025 +0,09R, **2026 −0,59R**.
- Bỏ top 5 lệnh còn +0,12R. Lệnh trải trên 56 coin.
- **4h:** lift ≈ 0 ở cả rate lẫn book, TEST −0,16R.

### H-T3 chi tiết
- 1D: chạm trong 40 bar là 45,0% so với 44,8% của mức ngẫu nhiên cùng khoảng cách (trung vị 3 ATR).
- 4h (n=100.435): **−1,1 pp**, CI < 0.
- Mức "chưa được chấp nhận" không bị hút về chút nào. Đây là cùng một kết luận với C3/C4 theo bar, giờ được kiểm
  chứng lại theo đúng định nghĩa theo mức giá của indicator.

## Kết luận
- **Claim gốc của lệnh ZEC (short ở đỉnh bậc thang node mỏng dần, chờ về mép node dưới): không được ủng hộ.** Phía
  SHORT thua cả null.
- Phần dương còn lại là LONG ở đáy bậc thang giảm. Nó chỉ sống ở TRAIN (2023), gãy ở TEST, và majors âm. Không theo,
  trừ khi muốn mở một pre-register mới chỉ cho phía LONG và chạy forward. Ứng viên này cũng là cơ chế hậu kiểm.
- Cùng với H-T1 (`../prism-ht1-2026-10`), cả 3 giả thuyết rút ra từ cách tác giả đọc tay trên TV đều không cho edge
  về mức giá. Các "mức" PRISM vẽ (node, POC, Unaccepted) **không hút giá hơn một mức ngẫu nhiên cùng khoảng cách**.
