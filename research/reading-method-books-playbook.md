# Playbook: đọc một cuốn sách PHƯƠNG PHÁP → biến thành strategy (không lặp lỗi sơ đẳng)

> Áp cho MỌI sách trading/method sẽ được feed về sau (không riêng Wyckoff). Mục tiêu: **không bias & coi nhẹ một
> phương pháp chỉ vì code + backtest hời hợt.** Lỗi đã dính với Wyckoff (exit sai khung, metric sai type, entry bỏ
> volume — 3 lần phải user nhắc) là minh chứng vì sao cần playbook này. Trước khi kết luận "method không ăn", phải
> chắc mình đã test ĐÚNG method.

## A. 5 chế độ thất bại phải cảnh giác (vì sao "đọc + note" vẫn rơi tinh túy)
1. **Note đầy đủ nhưng PHẲNG** — ghi mọi thứ đều trọng số; cái cốt lõi lẫn trong hàng trăm bullet, không được nâng
   thành nguyên tắc chi phối. → *Fix: chắt ra Essence Gate (mục C).*
2. **Phản ứng theo task cục bộ** — code hàm này / nhìn con số backtest này, đánh rơi "hiến pháp" của phương pháp. →
   *Fix: tái khẳng định Essence Gate ở MỌI quyết định build/test.*
3. **Thiên vị cái DỄ MÃ HOÁ** — hình học giá gọn → code ngay; volume/context/"holds"/regime mờ → vô thức né. Mà edge
   thường nằm đúng chỗ khó encode đó. → *Fix: đánh dấu riêng phần "khó formalize" và BẮT BUỘC build nó.*
4. **Không có skin-in-the-game** — coi nguyên tắc lõi là một CÂU, không phải VẾT SẸO; không ưu tiên như người từng
   mất tiền vì nó. → *Fix: guardrail cứng thay cho "cố nhớ".*
5. **Nhảy tới kết luận "method yếu"** — dễ hơn tự soi lại bản build của mình. → *Fix: faithfulness-first trên mọi
   kết quả xấu.*

## B. Quy trình 6 bước cho mỗi cuốn
1. **Đọc để RÚT TINH TÚY, không chỉ phủ rộng.** Vẫn note đầy đủ, nhưng SAU đó nén xuống 3-5 nguyên tắc BẮT BUỘC. Hỏi:
   *"Phương pháp này thực chất nói về CÁI GÌ? Tiền đến từ đâu (edge thesis)?"* (Wyckoff: volume/Effort-vs-Result.)
2. **Map CẢ LIFECYCLE theo Ý ĐỒ:** entry → hold/position-mgmt → exit → sizing → target → regime nó DÀNH CHO. Mỗi
   stage ghi *điều kiện thật của sách* (gồm volume/context), không chỉ hình học giá.
3. **Build FAITHFUL từng stage:** mỗi nguyên tắc lõi → 1 ràng buộc/test cứng. Cảnh giác bias mục A.3: nếu một điều
   kiện dễ code và một điều kiện mờ, cái mờ thường mới là bộ lọc thật — build nó.
4. **Chọn METRIC theo TYPE strategy:** mean-reversion/neutral → Sharpe/DSR ok; trend/breakout-rider (lumpy, ít
   winner to) → total return/MAR/expectancy/OOS, KHÔNG DSR. Chọn từ PROFILE phương pháp, không mặc định.
5. **Validate HONEST + FAITHFULNESS-FIRST:** OOS/walk-forward (không best-cell in-sample); benchmark buy-and-hold
   (chiến lược long phải thắng B&H mới là alpha). Kết quả xấu/bất ngờ → **giả thuyết ĐẦU TIÊN: "code chưa faithful,
   mình chưa test cái thật"**, KHÔNG phải "method sai". Chạy lại Essence Gate đối chiếu code TRƯỚC khi kết luận.
6. **Sản phẩm mỗi sách:** (a) `research/<method>-reference.md` có **ESSENCE GATE ở đầu**, (b) campaign/lifecycle map,
   (c) danh sách "bẫy cơ-giới-hoá". Đọc Essence Gate TRƯỚC mỗi lần build/test method đó.

## C. Mẫu ESSENCE GATE (đặt ở đầu mỗi <method>-reference.md)
> "Vi phạm 1 trong các điều này = KHÔNG CÒN LÀ <method>, dù code có chạy." 3-5 dòng, mỗi dòng 1 nguyên tắc
> bất-khả-xâm-phạm + (nếu có) lỗi đã từng dính. Dùng làm checklist cổng trước khi build/test/kết luận.
Ví dụ đã có: `research/wyckoff-reference.md` §0.

## D. Câu hỏi tự-kiểm trước khi nói "method X không có edge"
- [ ] Mình đã test đúng setup mà sách coi là CHỦ LỰC chưa? (Wyckoff: LPS, không chỉ Spring.)
- [ ] Entry/exit/metric có vi phạm Essence Gate không?
- [ ] Phần "khó mã hoá" (volume/context/regime) đã được implement, hay bị bỏ cho gọn?
- [ ] Đã OOS + benchmark B&H chưa? Kết quả xấu là do method hay do bản build hời hợt?
Nếu còn một ô chưa tick → chưa được kết luận method yếu.
