# Pha 2 — Bảng đối chiếu 7 rule với văn bản luật (bước 1)

Ngày: 2026-10-17. Trích dẫn lấy **nguyên văn** từ `be/ingestion_output.json` (cùng nội dung đã index trong Qdrant).
Văn bản: BLLĐ = `VBPLHN2026` (Bộ luật Lao động, VBHN 2026); NĐ 145 = `145_2020_ND-CP_459400`;
BLDS = `91_2015_QH13_296215` (Bộ luật Dân sự 2015). Code: `be/rules/`.
Ký hiệu: ✓ khớp; ⚠ lệch công thức; ❓ giới hạn phạm vi hoặc cần quyết định.

## 1. `dan_su.late_payment` — lãi chậm trả

| Căn cứ | Trích nguyên văn | Công thức theo luật | Code hiện tại | Đánh giá |
|---|---|---|---|---|
| BLDS Điều 357 K1 | "Trường hợp bên có nghĩa vụ chậm trả tiền thì bên đó phải trả lãi đối với số tiền chậm trả tương ứng với thời gian chậm trả." | lãi = số tiền chậm trả × lãi suất × thời gian chậm trả | `principal × rate × days / 365` | ✓ (lãi đơn) |
| BLDS Điều 357 K2 | "Lãi suất phát sinh do chậm trả tiền được xác định theo thỏa thuận của các bên nhưng không được vượt quá mức lãi suất được quy định tại khoản 1 Điều 468 của Bộ luật này; nếu không có thỏa thuận thì thực hiện theo quy định tại khoản 2 Điều 468 của Bộ luật này." | có thỏa thuận: ≤ trần; không thỏa thuận: K2 Điều 468 | rate > 0.20 → `ValueError`; `annual_rate=None` → 0.10 | ✓ |
| BLDS Điều 468 K1 | "lãi suất theo thỏa thuận không được vượt quá 20%/năm của khoản tiền vay, trừ trường hợp luật khác có liên quan quy định khác. Căn cứ tình hình thực tế và theo đề xuất của Chính phủ, Ủy ban thường vụ Quốc hội quyết định điều chỉnh mức lãi suất nói trên" | trần 20%/năm (có thể được điều chỉnh) | `MAX_ANNUAL_RATE = 0.20` cố định | ❓ trần cố định trong code |
| BLDS Điều 468 K2 | "lãi suất được xác định bằng 50% mức lãi suất giới hạn quy định tại khoản 1 Điều này tại thời điểm trả nợ." | 50% × 20% = 10%/năm | `DEFAULT_ANNUAL_RATE = MAX/2` | ✓ |
| (không có) | — | luật không quy định số ngày của năm | chia cho 365 | ❓ quy ước tính, đã duyệt giữ (mục 3) |
| BLDS Điều 466 K5 | "Trường hợp vay có lãi mà khi đến hạn bên vay không trả hoặc trả không đầy đủ thì bên vay phải trả lãi như sau: a) Lãi trên nợ gốc theo lãi suất thỏa thuận trong hợp đồng tương ứng với thời hạn vay mà đến hạn chưa trả; trường hợp chậm trả thì còn phải trả lãi theo mức lãi suất quy định tại khoản 2 Điều 468 của Bộ luật này; b) Lãi trên nợ gốc quá hạn chưa trả bằng 150% lãi suất vay theo hợp đồng tương ứng với thời gian chậm trả, trừ trường hợp có thỏa thuận khác." | vay **có lãi**: công thức khác (150% lãi suất vay trên nợ gốc quá hạn) | rule không xử lý | ❓ **mới**: ngoài phạm vi rule |
| BLDS Điều 466 K4 | "Trường hợp vay không có lãi mà khi đến hạn bên vay không trả nợ hoặc trả không đầy đủ thì bên cho vay có quyền yêu cầu trả tiền lãi với mức lãi suất theo quy định tại khoản 2 Điều 468 của Bộ luật này trên số tiền chậm trả tương ứng với thời gian chậm trả, trừ trường hợp có thỏa thuận khác hoặc luật có quy định khác." | vay **không lãi**: 10%/năm trên số chậm trả | trùng kết quả rule | ✓ (nhưng `legal_bases` chỉ ghi Điều 357, 468) |

**Hành vi hiện tại khi `annual_rate=None`** (mục 3 yêu cầu báo trước khi đổi): code **lặng lẽ** dùng 0.10, trả
`annual_rate: "0.1"`, `legal_bases` luôn là `["Điều 357", "Điều 468"]`, không có trường nào cho biết 10% là
mức áp dụng khi không có thỏa thuận. Lãi suất truyền vào là **phân số** (0.15), không phải phần trăm (15):
nhập `15` sẽ bị báo "vượt 0.20" — thông báo gây hiểu nhầm, cần kiểm tra đơn vị ở `tool_router`.

## 2. `dan_su.deposit` — đặt cọc

| Căn cứ | Trích nguyên văn | Công thức | Code | Đánh giá |
|---|---|---|---|---|
| BLDS Điều 328 K2 (ý 1) | "Trường hợp hợp đồng được giao kết, thực hiện thì tài sản đặt cọc được trả lại cho bên đặt cọc hoặc được trừ để thực hiện nghĩa vụ trả tiền" | bên đặt cọc nhận lại = cọc | `performed`: depositor = amount | ✓ |
| BLDS Điều 328 K2 (ý 2) | "nếu bên đặt cọc từ chối việc giao kết, thực hiện hợp đồng thì tài sản đặt cọc thuộc về bên nhận đặt cọc" | bên nhận cọc giữ = cọc | `depositor_breached`: recipient = amount | ✓ |
| BLDS Điều 328 K2 (ý 3) | "nếu bên nhận đặt cọc từ chối việc giao kết, thực hiện hợp đồng thì phải trả cho bên đặt cọc tài sản đặt cọc và một khoản tiền tương đương giá trị tài sản đặt cọc, trừ trường hợp có thỏa thuận khác." | bên đặt cọc nhận = 2 × cọc | `recipient_breached`: depositor = 2 × amount | ✓ |
| — | (tài sản đặt cọc có thể là "kim khí quý, đá quý hoặc vật có giá trị khác", K1) | — | chỉ tính tiền | ❓ chỉ hỗ trợ cọc bằng tiền |

"trừ trường hợp có thỏa thuận khác" → hỏi người dùng; có thỏa thuận riêng thì không tính (mục 4 đã duyệt).

## 3. `lao_dong.overtime` — tiền lương làm thêm giờ

| Căn cứ | Trích nguyên văn | Công thức | Code | Đánh giá |
|---|---|---|---|---|
| BLLĐ Điều 98 K1 | "a) Vào ngày thường, ít nhất bằng 150%; b) Vào ngày nghỉ hằng tuần, ít nhất bằng 200%; c) Vào ngày nghỉ lễ, tết, ngày nghỉ có hưởng lương, ít nhất bằng 300% chưa kể tiền lương ngày lễ, tết, ngày nghỉ có hưởng lương đối với người lao động hưởng lương ngày." | lương giờ × giờ × 1.5 / 2 / 3 (mức tối thiểu) | `MULTIPLIERS` 1.5 / 2 / 3 | ✓ (ban ngày) |
| BLLĐ Điều 98 K2 | "Người lao động làm việc vào ban đêm thì được trả thêm ít nhất bằng 30% tiền lương tính theo đơn giá tiền lương hoặc tiền lương thực trả theo công việc của ngày làm việc bình thường." | +0.3 | (gộp vào +0.5) | xem dưới |
| BLLĐ Điều 98 K3 | "Người lao động làm thêm giờ vào ban đêm thì ngoài việc trả lương theo quy định tại khoản 1 và khoản 2 Điều này, người lao động còn được trả thêm 20% tiền lương tính theo đơn giá tiền lương hoặc tiền lương theo công việc làm vào ban ngày của ngày làm việc bình thường hoặc của ngày nghỉ hằng tuần hoặc của ngày nghỉ lễ, tết." | +0.2 × lương ban ngày của ngày đó | `+0.5` cho mọi loại ngày | ⚠ đã biết |
| NĐ 145 Điều 57 K1 điểm b1–b3 | "b1) … ít nhất bằng 100% … đối với trường hợp người lao động không làm thêm giờ vào ban ngày của ngày đó …; ít nhất bằng 150% … đối với trường hợp người lao động có làm thêm giờ vào ban ngày của ngày đó …; b2) … ngày nghỉ hằng tuần, được tính ít nhất bằng 200% …; b3) … ngày nghỉ lễ, tết, ngày nghỉ có hưởng lương, được tính ít nhất bằng 300% …" | đêm = 2.0 / 2.1 / 2.7 / 3.9 | 2.0 / 2.0 / 2.5 / 3.5 | ⚠ đã biết → Pha 2b, Pha 2 chặn ca đêm |
| NĐ 145 Điều 57 K2 | lương theo sản phẩm: công thức theo đơn giá sản phẩm | — | chỉ lương giờ | ❓ chỉ hỗ trợ lương theo thời gian |

## 4. `lao_dong.leave` — số ngày nghỉ hằng năm

| Căn cứ | Trích nguyên văn | Công thức | Code | Đánh giá |
|---|---|---|---|---|
| BLLĐ Điều 113 K1 | "a) 12 ngày làm việc đối với người làm công việc trong điều kiện bình thường; b) 14 ngày làm việc đối với người lao động chưa thành niên, lao động là người khuyết tật, người làm nghề, công việc nặng nhọc, độc hại, nguy hiểm; c) 16 ngày làm việc đối với người làm nghề, công việc đặc biệt nặng nhọc, độc hại, nguy hiểm." | 12 / 14 / 16 | `BASE_DAYS` normal 12 / hazardous 14 / especially_hazardous 16 | ✓ số; ❓ tên enum `hazardous` không nói tới người chưa thành niên, người khuyết tật |
| BLLĐ Điều 113 K2 | "Người lao động làm việc chưa đủ 12 tháng cho một người sử dụng lao động thì số ngày nghỉ hằng năm theo tỷ lệ tương ứng với số tháng làm việc." | tỷ lệ theo tháng | `base × months / 12` | ✓ phần cơ bản |
| BLLĐ Điều 114 | "Cứ đủ 05 năm làm việc cho một người sử dụng lao động thì số ngày nghỉ hằng năm của người lao động theo quy định tại khoản 1 Điều 113 của Bộ luật này được tăng thêm tương ứng 01 ngày." | +1 ngày mỗi 5 năm | `+ years // 5` | ✓ khi đủ 12 tháng |
| **NĐ 145 Điều 66 K1** | "Số ngày nghỉ hằng năm của người lao động làm việc chưa đủ 12 tháng theo quy định tại khoản 2 Điều 113 của Bộ luật Lao động được tính như sau: lấy số ngày nghỉ hằng năm cộng với số ngày được nghỉ tăng thêm theo thâm niên (nếu có), chia cho 12 tháng, nhân với số tháng làm việc thực tế trong năm để tính thành số ngày được nghỉ hằng năm." | **(base + years // 5) × months / 12** | **base × months / 12 + years // 5** | ⚠ **LỆCH MỚI** |
| NĐ 145 Điều 66 K2 | "nếu tổng số ngày làm việc và ngày nghỉ có hưởng lương … chiếm tỷ lệ từ 50% số ngày làm việc bình thường trong tháng theo thỏa thuận thì tháng đó được tính là 01 tháng làm việc" | quy tắc làm tròn tháng | không có (nhận `worked_months` đã tính sẵn) | ❓ người dùng phải tự quy đổi |
| NĐ 145 Điều 65 | danh sách thời gian "được coi là thời gian làm việc" (thử việc, ốm đau ≤ 2 tháng, thai sản …) | — | không có | ❓ ngoài phạm vi |

**Ví dụ lệch:** điều kiện bình thường, làm 6 tháng trong năm, thâm niên 5 năm.
Theo NĐ 145 Điều 66 K1: (12 + 1) / 12 × 6 = **6,5 ngày**. Code: 12 × 6 / 12 + 1 = **7 ngày**.
Chỉ lệch khi `worked_months < 12` **và** thâm niên ≥ 5 năm. Ca C04 của bộ câu hỏi vàng (12 tháng, 6 năm) không bị ảnh hưởng: cả hai cách đều ra 13.
`legal_bases` của rule cũng chưa có NĐ 145 Điều 66.

## 5. `lao_dong.insurance` — tiền đóng bảo hiểm

| Căn cứ | Trích nguyên văn | Công thức | Code | Đánh giá |
|---|---|---|---|---|
| BLLĐ Điều 168 K1 | "Người sử dụng lao động, người lao động phải tham gia bảo hiểm xã hội bắt buộc, bảo hiểm y tế, bảo hiểm thất nghiệp; người lao động được hưởng các chế độ theo quy định của pháp luật về bảo hiểm xã hội, bảo hiểm y tế và bảo hiểm thất nghiệp." | điều này **không** quy định tỷ lệ hay công thức | `base × employee_rate`, `base × employer_rate` | ❓ chỉ là phép nhân; tỷ lệ chờ Pha 2b (dữ liệu chưa có luật BHXH để trích) |

## 6. `lao_dong.severance` — trợ cấp thôi việc

| Căn cứ | Trích nguyên văn | Công thức | Code | Đánh giá |
|---|---|---|---|---|
| BLLĐ Điều 46 K1 | "Khi hợp đồng lao động chấm dứt theo quy định tại các khoản 1, 2, 3, 4, 6, 7, 9 và 10 Điều 34 của Bộ luật này thì người sử dụng lao động có trách nhiệm trả trợ cấp thôi việc cho người lao động đã làm việc thường xuyên cho mình từ đủ 12 tháng trở lên, mỗi năm làm việc được trợ cấp một nửa tháng tiền lương, trừ trường hợp đủ điều kiện hưởng lương hưu theo quy định của pháp luật về bảo hiểm xã hội và trường hợp quy định tại điểm e khoản 1 Điều 36 của Bộ luật này." | điều kiện (lý do Điều 34, ≥ 12 tháng, trừ 2 ngoại lệ); số tiền = năm × 0,5 × lương | `eligible` do bên gọi truyền vào, `and actual >= 12`; `amount = salary × years × 0.5` | ✓ số tiền; điều kiện chờ Pha 2b |
| BLLĐ Điều 46 K2 | "Thời gian làm việc để tính trợ cấp thôi việc là tổng thời gian người lao động đã làm việc thực tế cho người sử dụng lao động trừ đi thời gian người lao động đã tham gia bảo hiểm thất nghiệp theo quy định của pháp luật về bảo hiểm thất nghiệp và thời gian làm việc đã được người sử dụng lao động chi trả trợ cấp thôi việc, trợ cấp mất việc làm." | thực tế − BHTN − đã chi trả | `actual - unemployment - paid` (lỗi nếu < 0) | ✓ **code CÓ trừ thời gian BHTN** (câu hỏi 7a) |
| BLLĐ Điều 46 K3 | "Tiền lương để tính trợ cấp thôi việc là tiền lương bình quân của 06 tháng liền kề theo hợp đồng lao động trước khi người lao động thôi việc." | bình quân 6 tháng liền kề theo HĐLĐ | nhận `average_salary` làm đầu vào, **không tự tính bình quân** | ✓ (câu hỏi 7b: người dùng phải cung cấp số bình quân) |
| NĐ 145 Điều 8 K1 | "… trừ các trường hợp sau: a) Người lao động đủ điều kiện hưởng lương hưu theo quy định tại Điều 169 của Bộ luật Lao động và pháp luật về bảo hiểm xã hội; b) Người lao động tự ý bỏ việc mà không có lý do chính đáng từ 05 ngày làm việc liên tục trở lên quy định tại điểm e khoản 1 Điều 36 của Bộ luật Lao động." | ngoại lệ | không có | chờ Pha 2b |
| NĐ 145 Điều 8 K3 điểm c | "Thời gian làm việc để tính trợ cấp thôi việc, trợ cấp mất việc làm của người lao động được tính theo năm (đủ 12 tháng); trường hợp có tháng lẻ ít hơn hoặc bằng 06 tháng được tính bằng 1/2 năm, trên 06 tháng được tính bằng 01 năm làm việc." | năm đủ + (lẻ 1–6 → 0,5; 7–11 → 1) | `divmod(months, 12)`; dư 0 → 0, ≤ 6 → 0,5, > 6 → 1 | ✓ |
| NĐ 145 Điều 8 K5 điểm a | "Tiền lương để tính trợ cấp thôi việc, trợ cấp mất việc làm là tiền lương bình quân của 06 tháng liền kề theo hợp đồng lao động trước khi người lao động thôi việc, mất việc làm." | như Điều 46 K3 | như trên | ✓ |

## 7. `lao_dong.job_loss` — trợ cấp mất việc làm

| Căn cứ | Trích nguyên văn | Công thức | Code | Đánh giá |
|---|---|---|---|---|
| BLLĐ Điều 47 K1 | "Người sử dụng lao động trả trợ cấp mất việc làm cho người lao động đã làm việc thường xuyên cho mình từ đủ 12 tháng trở lên mà bị mất việc làm theo quy định tại khoản 11 Điều 34 của Bộ luật này, cứ mỗi năm làm việc trả 01 tháng tiền lương nhưng ít nhất bằng 02 tháng tiền lương." | max(năm, 2) × lương | `salary × max(years, 2)`, `eligible and actual >= 12` | ✓ |
| BLLĐ Điều 47 K2, K3 | (giống Điều 46 K2, K3: trừ thời gian BHTN và đã chi trả; lương bình quân 06 tháng liền kề) | | dùng chung `benefit_years` | ✓ |
| NĐ 145 Điều 8 K2 | "Trường hợp người lao động có thời gian làm việc thường xuyên cho người sử dụng lao động từ đủ 12 tháng trở lên mất việc làm nhưng thời gian làm việc để tính trợ cấp mất việc làm quy định tại khoản 3 Điều này ít hơn 24 tháng thì người sử dụng lao động có trách nhiệm chi trả trợ cấp mất việc làm cho người lao động ít nhất bằng 02 tháng tiền lương." | < 24 tháng → ≥ 2 tháng lương | `max(years, 2)` | ✓ |

## Giá trị mặc định ngầm tìm thấy (mục 9)

| Rule | Tham số | Mặc định | Đề xuất |
|---|---|---|---|
| leave | `years_with_employer` | `0` | bắt buộc (đã duyệt) |
| overtime | `night` | `False` | bắt buộc (đã duyệt) |
| late_payment | `annual_rate` | `None` → 10% lặng lẽ | `tool_router` hỏi có thỏa thuận không; ghi rõ căn cứ (đã duyệt) |
| late_payment, deposit | `currency` | `"VND"` | giữ: chỉ là nhãn, không ảnh hưởng kết quả pháp lý |

## Nguồn giá trị mong đợi của bộ câu hỏi vàng (mục 8)

`golden.json` chỉ ghi `tool` + `inputs`; `run_eval.expected_rule_output` gọi **chính rule** để ra kết quả mong đợi.
Vì vậy `calc_match` chỉ chứng minh **"khớp rule"**, chưa chứng minh "đúng luật".

| Ca | Rule | Đối chiếu tay với luật | Nghi vấn |
|---|---|---|---|
| C01 | overtime, ngày thường, ban ngày | 100.000 × 2 × 150% = 300.000 (Điều 98 K1a) | không |
| C02 | late_payment, không thỏa thuận | 10.000.000 × 10% × 30/365 ≈ 82.191,78 | **có**: khoản **vay**; nếu vay có lãi thì áp Điều 466 K5, không phải rule này; câu hỏi không nói vay có lãi hay không; 365 ngày là quy ước |
| C03 | deposit, bên nhận cọc vi phạm | 50.000.000 × 2 = 100.000.000 (Điều 328 K2) | không |
| C04 | leave, 12 tháng, 6 năm | 12 + 1 = 13 (Điều 113 K1a, Điều 114) | không (lệch Điều 66 chỉ khi < 12 tháng) |
| C05 | severance | (72 − 24) = 48 tháng = 4 năm × 0,5 × 15.000.000 = 30.000.000 (Điều 46 K2, NĐ 145 Điều 8 K3c) | điều kiện hưởng chưa xác định (D4) |

Không có ca nào trong bộ câu hỏi vàng dùng ca đêm.
