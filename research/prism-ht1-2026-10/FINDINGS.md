# H-T1 — naked POC chu kỳ lớn làm target: kết quả (2026-10-18)

Pre-register: `PREREG.md` (commit f55f7d8, sha trong `PREREG.sha256`), viết trước khi có số. Code: `run.py`. Chạy
lại: `python run.py`, mất khoảng 10 giây. Data dùng chung với `prism-2026-09` (73 perp, 1D tới 31/08) và
`prism-1h-2026-10` (12 coin, 1h tới 17/10). Kết quả nằm trong `results.csv` và `verdict.csv`.

## Verdict theo tiêu chí pre-register

| frame | chu kỳ | side | n | expR net (CI) | so với N-dist | so với N-touched | so với N-setup | verdict |
|---|---|---|---|---|---|---|---|---|
| **F-D 1D** | **quý** (primary) | LONG | 76 | +0,28 [+0,02, …] | +0,42 [+0,16, …] | +0,31 [+0,04, …] | **+0,06 [−0,05, …]** | **PASS** |
| **F-D 1D** | **quý** (primary) | SHORT | 86 | +0,33 [+0,11, …] | +0,39 [+0,17, …] | +0,12 [−0,15, …] | **−0,03** | **PASS** |
| F-D 1D | tháng (nested) | LONG / SHORT | 418 / 375 | −0,04 / +0,13 | +0,05 / +0,07 (CI qua 0) | ≈0 | ≈0 | KILL / INCONCL. |
| **F-H 1h** | **ngày** (primary) | LONG / SHORT | 2.594 / 2.189 | **−0,05 / −0,00** | +0,13 / +0,09 | ≈0 | ≈0 | **KILL / KILL** |
| F-H 1h | tuần (nested) | LONG / SHORT | 173 / 139 | +0,13 / −0,10 | +0,25 / +0,01 | +0,15 / −0,15 | +0,03 / +0,01 | PASS / KILL |

Theo năm (F-D quý, book):
- LONG: 2021 +0,52 (n=7) · 2022 +0,04 (9) · 2023 +0,03 (26) · 2024 +0,64 (29) · 2025 −0,62 (4).
- SHORT: 2021 −0,27 (11) · **2022 +0,67 (29)** · 2023 +0,01 (5) · 2024 +0,15 (20) · 2025 +0,54 (16) · 2026 +0,04 (5).

Bỏ top 5 lệnh: LONG còn +0,14, SHORT còn +0,20. Lợi nhuận không nằm trong đuôi. Lệnh trải trên 46 / 39 coin, nhưng
**majors chỉ có 2 lệnh LONG và 11 lệnh SHORT**.

## Đọc đúng kết quả: PASS theo câu chữ, nhưng cơ chế KHÔNG phải "POC làm target/nam châm"

1. **Bản thân mức POC không thêm thông tin.** Giữ nguyên bar setup của book, thay target bằng một mức ngẫu nhiên
   2–8 ATR (N-setup, control phụ đã khai báo trước): kết quả gần như y hệt (lift +0,06 / −0,03, CI qua 0). Giá không
   bị "hút" về POC hơn so với một mức bất kỳ cùng khoảng cách. Kết quả này lặp lại verdict C3 (magnet = excursion).
2. **Phần có tác dụng là bộ lọc context** (EXPLORATORY, ngoài pre-register: `explore_setup.py`, target ngẫu nhiên):
   - LONG: setup trơn (reclaim POC quý trước + phá range 10 bar) ≈ −0,00R (n=465). Breakout 10 bar trơn −0,02R
     (n=4.633). Chỉ những bar setup **đang có một naked POC quý phía trên, cách 2–8 ATR** mới cho +0,28R, và naked
     cũng hơn touched (+0,31, CI > 0). Điều kiện này về bản chất nói rằng: giá đã rời value của một quý cũ và chưa
     từng quay lại, tức đang ở trạng thái hồi sau một cú rơi xa. Đây là bộ lọc trạng thái, không phải target.
   - SHORT: setup trơn đã +0,19R (TRAIN +0,32 / TEST +0,08), chủ yếu nhờ năm 2022. Điều kiện POC chỉ lọc thêm một
     chút; lợi nhuận phần lớn là short breakdown sau khi reclaim thất bại trong thị trường gấu.
3. **Khung 1h (ngày) KILL.** Signal rất nhiều (khoảng 4.800 lệnh) nhưng net ≤ 0. Lift so với N-dist dương chỉ là
   hiệu ứng của setup breakout. POC ngày không có giá trị làm target.
4. **Độ trung thực so với lệnh mẫu của tác giả.** Theo data, POC Q4-2025 của BTC (bản port tính ra 89,8k, TV là 87,8k)
   **đã bị chạm lại ngày 02/01/2026**. Vì vậy TP 87k ngày 04/09 không phải "naked" theo nghĩa đen, và lệnh mẫu của tác
   giả rơi vào nhóm N-touched. Câu "chưa được giá quay lại kể từ khi chu kỳ đóng" trong `TV-VISUAL-READ.md` §2 là
   suy luận sai. Tác giả có lẽ chỉ nhắm "POC chu kỳ cũ phía trên", dù đã chạm hay chưa. Theo cách đọc đó (N-touched),
   kết quả ≈ 0R ở mọi frame.

## Kết luận

- **H-T1 như claim của tác giả (naked POC = target/nam châm): không được ủng hộ.** Mức POC không hơn một mức ngẫu
  nhiên cùng khoảng cách, ở cả 1D lẫn 1h.
- Thứ còn lại là một ứng viên hẹp: **F-D quý LONG**, tức "reclaim POC quý trước + phá range 10 bar + đang có naked
  POC quý phía trên 2–8 ATR". Ứng viên này có n=76 trên 73 coin, majors chỉ 2 lệnh, TRAIN +0,12 với CI qua 0, và
  2025 âm. Nó **chưa đủ để đưa vào live**. Ứng viên này xuất hiện sau khi đã thấy số (cơ chế hậu kiểm), nên nếu theo
  thì chỉ **forward-monitor**: pre-register mới với rule "bộ lọc context + target cố định", trên data sau 31/08/2026.
- F-D quý SHORT là beta của 2022 cộng một setup breakdown trơn. Không theo.
- H-T2 (bậc thang node) và H-T3 vẫn chưa chạy. H-T3 theo §5 chỉ chạy khi H-T1 có tín hiệu; tín hiệu ở đây không
  phải tín hiệu POC, nên không chạy.
