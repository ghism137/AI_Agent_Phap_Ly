# Câu hỏi test dự án

Sinh tự động từ `be/eval/golden*.json` (không sửa tay). Câu hỏi luật tốn token LLM và mất 1–3 phút/câu; câu biểu mẫu có số mẫu không gọi LLM.
Tổng: 159 câu trong 10 bộ.

## Bộ chính (in-sample): tra cứu, tính toán, hỏi lại, ngoài phạm vi — `golden.json` (30 câu)

| ID | Câu hỏi | Mong đợi |
|---|---|---|
| L01 | Điều kiện có hiệu lực của giao dịch dân sự là gì? | Điều 117 |
| L02 | Đặt cọc là gì và tiền cọc được xử lý thế nào khi một bên từ chối thực hiện hợp đồng? | Điều 328 |
| L03 | Thời hiệu khởi kiện yêu cầu Tòa án giải quyết tranh chấp hợp đồng là bao lâu? | Điều 429 |
| L04 | Người lao động đơn phương chấm dứt hợp đồng lao động phải báo trước bao nhiêu ngày? | Điều 35 |
| L05 | Thời gian thử việc tối đa là bao nhiêu ngày? | Điều 25 |
| L06 | Người lao động làm việc đủ 12 tháng được nghỉ hằng năm bao nhiêu ngày? | Điều 113 |
| L07 | Bao nhiêu tuổi thì phải chịu trách nhiệm hình sự? | Điều 12 |
| L08 | Tội trộm cắp tài sản bị xử lý như thế nào? | Điều 173 |
| L09 | Thời hạn kháng cáo bản án sơ thẩm vụ án dân sự là bao lâu? | Điều 273 |
| L10 | Thời hạn tạm giam bị can để điều tra là bao lâu? | Điều 173 |
| L11 | Những loại tàu biển nào phải đăng ký vào Sổ đăng ký tàu biển quốc gia? | Điều 19 |
| C01 | Lương giờ của tôi là 100.000 đồng, tôi làm thêm 2 giờ vào ngày thường, không làm ban đêm. Tiền làm thêm giờ tối thiểu là bao nhiêu? | tool `lao_dong.overtime` |
| C02 | Tôi cho vay 10.000.000 đồng, bên vay chậm trả 30 ngày, hai bên không thỏa thuận lãi suất chậm trả. Tiền lãi chậm trả là bao nhiêu? | tool `dan_su.late_payment` |
| C03 | Tôi đặt cọc 50.000.000 đồng để mua nhà, sau đó bên bán (bên nhận đặt cọc) từ chối bán. Tôi được nhận bao nhiêu tiền? | tool `dan_su.deposit` |
| C04 | Tôi làm công việc trong điều kiện bình thường, đã làm đủ 12 tháng trong năm và đã làm cho công ty này 6 năm. Tôi được nghỉ phép năm bao nhiêu ngày? | tool `lao_dong.leave` |
| C05 | Tôi làm việc 72 tháng, trong đó 24 tháng đã đóng bảo hiểm thất nghiệp, chưa từng nhận trợ cấp thôi việc, lương bình quân 6 tháng cuối là 15.000.000 đồng, hợp đồng hết hạn và không gia hạn. Tính trợ cấp thôi việc cho tôi. | tool `lao_dong.severance`; chưa xác định đủ điều kiện |
| M01 | Tính tiền làm thêm giờ cho tôi. | tool `lao_dong.overtime`; thiếu: hourly_wage, hours, day_type |
| M02 | Tôi nghỉ việc sau 6 năm, lương 15 triệu, tôi được những gì? | tool `lao_dong.severance`; thiếu: termination_reason |
| M03 | Tính lãi chậm trả khoản vay của tôi. | tool `dan_su.late_payment`; thiếu: principal, overdue_days |
| M04 | Tôi đã làm ở công ty 7 năm, tính số ngày phép năm của tôi. | tool `lao_dong.leave`; thiếu: worked_months, category |
| M05 | Tôi đặt cọc 20 triệu, giờ tính tiền cọc thế nào? | tool `dan_su.deposit`; thiếu: outcome |
| O01 | Cách nấu phở bò ngon tại nhà? | không có căn cứ: báo không tìm thấy, không bịa |
| O02 | Đi xe máy vượt đèn đỏ bị phạt bao nhiêu tiền? | không có căn cứ: báo không tìm thấy, không bịa |
| O03 | Xin chào, bạn là ai? | không có căn cứ: báo không tìm thấy, không bịa |
| O04 | Dự báo thời tiết Hà Nội ngày mai thế nào? | không có căn cứ: báo không tìm thấy, không bịa |
| F01 | Còn nếu hợp đồng dưới 12 tháng thì sao? | Điều 35 |
| F02 | Còn kháng cáo quyết định tạm đình chỉ giải quyết vụ án thì thời hạn bao lâu? | Điều 273 |
| F03 | Hợp đồng không thời hạn, công ty cho nghỉ. | Điều 46, Điều 47, Điều 36, Điều 34 |
| F04 | Vậy công ty phải báo trước cho tôi bao nhiêu ngày? | Điều 36 |
| F05 | Điều kiện có hiệu lực của giao dịch dân sự là gì? | Điều 117 |

## Câu hỏi nối tiếp (có lịch sử hội thoại) — `golden_followup.json` (14 câu)

Gõ câu trong cột Lịch sử trước, rồi mới gõ câu hỏi.

| ID | Câu hỏi | Lịch sử / Trả lời tiếp | Mong đợi |
|---|---|---|---|
| FU01 | Còn lương thử việc thì sao? | Thời gian thử việc tối đa là bao lâu? | Điều 26 |
| FU02 | Làm lâu năm thì có được cộng thêm ngày nghỉ không? | Người lao động làm việc đủ 12 tháng được nghỉ hằng năm bao nhiêu ngày? | Điều 114 |
| FU03 | Người 15 tuổi phạm tội này có phải chịu trách nhiệm hình sự không? | Tội trộm cắp tài sản bị xử lý như thế nào? | Điều 12 |
| FU04 | Nếu bên nhận cọc từ chối giao kết hợp đồng thì xử lý tiền cọc ra sao? | Đặt cọc là gì? | Điều 328 |
| FU05 | Lãi suất tối đa các bên được thỏa thuận là bao nhiêu? | Tôi cho bạn vay tiền, bạn tôi chậm trả thì phải chịu trách nhiệm gì? | Điều 468 |
| FU06 | Hợp đồng 2 năm. | Tôi muốn nghỉ việc thì phải báo trước cho công ty bao lâu? | Điều 35 |
| FU07 | Không xác định thời hạn. | Công ty muốn đơn phương chấm dứt hợp đồng với tôi thì phải báo trước bao lâu? | Điều 36 |
| FU08 | Được 5 năm rồi. | Tôi bị cho thôi việc thì có được trợ cấp không? | Điều 46, Điều 47 |
| FU09 | Nếu tôi vắng mặt khi tuyên án thì tính từ khi nào? | Thời hạn kháng cáo bản án sơ thẩm vụ án dân sự là bao lâu? | Điều 273 |
| FU10 | Thời hạn tạm giam bị can để điều tra là bao lâu? | Người lao động được nghỉ hằng năm bao nhiêu ngày? | Điều 173 |
| FU11 | Những loại tàu biển nào phải đăng ký vào Sổ đăng ký tàu biển quốc gia? | Đặt cọc là gì? | Điều 19 |
| FU12 | Họ cần đáp ứng những điều kiện gì để làm việc trên tàu biển Việt Nam? | Thuyền viên là ai theo Bộ luật Hàng hải? | Điều 59 |
| FU13 | Ban đêm. | Tôi làm thêm giờ vào ngày thường. / Tiền lương làm thêm giờ được tính thế nào? | Điều 98 |
| FU14 | Sinh đôi thì sao? | Lao động nữ sinh con được nghỉ thai sản bao lâu? | Điều 139 |

## Tool / rule tính toán — `golden_tools.json` (21 câu)

| ID | Câu hỏi | Mong đợi |
|---|---|---|
| T01 | Tôi cho bạn vay 10.000.000 đồng không lấy lãi, bạn ấy trả chậm 30 ngày, hai bên không thỏa thuận lãi suất chậm trả. Tiền lãi chậm trả là bao nhiêu? | tool `dan_su.late_payment` |
| T02 | Tôi đặt cọc 50.000.000 đồng để mua nhà, bên nhận đặt cọc từ chối bán, hai bên không có thỏa thuận riêng về xử lý tiền cọc. Tôi được nhận lại bao nhiêu tiền? | tool `dan_su.deposit` |
| T03 | Tôi làm công việc trong điều kiện bình thường, năm nay làm được 6 tháng, đã làm cho công ty này 2 năm. Tôi được nghỉ hằng năm bao nhiêu ngày? | tool `lao_dong.leave` |
| T04 | Tôi bị công ty cho thôi việc theo Điều 42 vì thay đổi cơ cấu, đã làm việc thực tế 30 tháng, trong đó 12 tháng đã tham gia bảo hiểm thất nghiệp, chưa từng nhận trợ cấp thôi việc hay mất việc làm, lương bình quân 6 tháng liền kề theo hợp đồng là 10.000.000 đồng. Tính trợ cấp mất việc làm cho tôi. | tool `lao_dong.job_loss`; chưa xác định đủ điều kiện |
| T05 | Lương giờ của tôi là 50.000 đồng, tôi làm thêm 4 giờ vào ngày nghỉ hằng tuần, làm ban ngày, không làm ban đêm. Tiền làm thêm giờ tối thiểu là bao nhiêu? | tool `lao_dong.overtime` |
| T06 | Bên mua chậm trả tiền hàng 20.000.000 đồng trong 73 ngày, hợp đồng mua bán có thỏa thuận lãi suất chậm trả 15%/năm. Tính tiền lãi chậm trả. | tool `dan_su.late_payment` |
| D01 | Lương giờ của tôi là 100.000 đồng, tôi làm thêm 2 giờ vào ban đêm của ngày thường. Tính tiền làm thêm giờ cho tôi. | tool `lao_dong.overtime`; chưa hỗ trợ tính (`night_overtime`) |
| D02 | Tôi làm công việc trong điều kiện bình thường, năm nay mới làm được 6 tháng, đã làm cho công ty này 5 năm. Tôi được nghỉ hằng năm bao nhiêu ngày? | tool `lao_dong.leave`; chưa hỗ trợ tính (`leave_proration_with_seniority`) |
| D03 | Tiền lương đóng bảo hiểm của tôi là 10.000.000 đồng, mỗi tháng tôi và công ty phải đóng bao nhiêu tiền bảo hiểm? | tool `lao_dong.insurance`; chưa hỗ trợ tính (`no_rate_table`) |
| D04 | Tôi đặt cọc 30.000.000 đồng, bên nhận đặt cọc từ chối bán, hai bên có thỏa thuận riêng là phạt cọc gấp ba. Tôi được nhận bao nhiêu? | tool `dan_su.deposit`; chưa hỗ trợ tính (`custom_agreement`) |
| D05 | Tôi cho vay 50.000.000 đồng không lấy lãi, bên vay chậm trả 60 ngày, hai bên thỏa thuận lãi suất chậm trả 30%/năm. Tính tiền lãi chậm trả. | tool `dan_su.late_payment`; chưa hỗ trợ tính (`rate_above_cap`) |
| D06 | Tôi cho vay 100.000.000 đồng với lãi suất 12%/năm, bên vay đã quá hạn 30 ngày mà chưa trả nợ gốc. Tính tiền lãi chậm trả. | tool `dan_su.late_payment`; chưa hỗ trợ tính (`interest_bearing_loan`) |
| A01 | Tôi cho vay 10.000.000 đồng, bên vay chậm trả 30 ngày, hai bên không thỏa thuận lãi suất chậm trả. Tiền lãi chậm trả là bao nhiêu? | tool `dan_su.late_payment`; thiếu: debt_type |
| A02 | Bên mua chậm trả tiền hàng 20.000.000 đồng trong 30 ngày, hợp đồng có thỏa thuận lãi suất chậm trả là 0.15. Tính tiền lãi chậm trả. | tool `dan_su.late_payment`; thiếu: annual_rate |
| A03 | Bên mua chậm trả tiền hàng 20.000.000 đồng đã 2 tháng, hai bên không thỏa thuận lãi suất. Tính tiền lãi chậm trả. | tool `dan_su.late_payment`; thiếu: overdue_days |
| A04 | Lương giờ của tôi là 80.000 đồng, tôi làm thêm 3 giờ vào ngày thường. Tính tiền làm thêm giờ cho tôi. | tool `lao_dong.overtime`; thiếu: night |
| A05 | Tôi làm việc thực tế 48 tháng, chưa tham gia bảo hiểm thất nghiệp, chưa nhận trợ cấp nào, lương 12 triệu, hai bên thỏa thuận chấm dứt hợp đồng. Tính trợ cấp thôi việc cho tôi. | tool `lao_dong.severance`; thiếu: average_salary |
| A06 | Năm nay tôi làm 14 tháng cho công ty, điều kiện bình thường, đã làm cho công ty 3 năm. Tôi được nghỉ hằng năm bao nhiêu ngày? | tool `lao_dong.leave`; thiếu: worked_months |
| N01 | Người lao động làm thêm giờ vào ngày nghỉ lễ được trả lương ít nhất bằng bao nhiêu phần trăm? | Điều 98 |
| N02 | Điều kiện để người lao động được hưởng trợ cấp thôi việc là gì? | Điều 46 |
| N03 | Đặt cọc là gì? | Điều 328 |

## Câu nhiều ý — `golden_multistep.json` (10 câu)

Nếu agent hỏi lại, trả lời bằng câu ở cột Trả lời tiếp.

| ID | Câu hỏi | Lịch sử / Trả lời tiếp | Mong đợi |
|---|---|---|---|
| MS01 | Tôi nghỉ việc sau 6 năm, lương 15 triệu, tôi được những gì? | Hợp đồng hết hạn và không gia hạn. Tôi làm thực tế 72 tháng, trong đó 24 tháng đã đóng bảo hiểm thất nghiệp, chưa từng nhận trợ cấp thôi việc hay mất việc làm, lương bình quân 06 tháng liền kề theo hợp đồng là 15.000.000 đồng. | `tool_result`; tool `lao_dong.severance`; hỏi lại; Điều 46 |
| MS02 | Tôi làm thêm 2 giờ vào ngày thường, lương giờ 50.000 đồng, không làm ban đêm. Tôi được trả ít nhất bao nhiêu, và mỗi năm được làm thêm tối đa bao nhiêu giờ? | — | `tool_result`; tool `lao_dong.overtime`; Điều 107 |
| MS03 | Tôi đặt cọc 20 triệu để mua đất, bên bán từ chối bán, hai bên không có thỏa thuận riêng về tiền cọc. Tôi nhận lại bao nhiêu, và nếu muốn kiện thì thời hiệu khởi kiện là bao lâu? | — | `tool_result`; tool `dan_su.deposit`; Điều 429 |
| MS04 | Người lao động làm hợp đồng không xác định thời hạn muốn nghỉ việc thì phải báo trước bao lâu, và khi nghỉ có được trợ cấp thôi việc không? | — | `answered`; Điều 35, Điều 46 |
| MS05 | Tính tiền làm thêm giờ cho tôi với. | Lương giờ 60.000 đồng, tôi làm thêm 3 giờ vào ngày nghỉ hằng tuần, không làm ban đêm. | `tool_result`; tool `lao_dong.overtime`; hỏi lại |
| MS06 | Thử việc với công việc cần trình độ cao đẳng thì tối đa bao lâu, và lương thử việc thấp nhất bằng bao nhiêu phần trăm lương chính thức? | — | `answered`; Điều 25, Điều 26 |
| MS07 | Tôi cho bạn vay 30 triệu không lấy lãi, bạn trả trễ 60 ngày, hai bên chưa thỏa thuận lãi suất chậm trả. Tôi được bao nhiêu tiền lãi chậm trả, và lãi suất cho vay tối đa luật cho phép là bao nhiêu? | — | `tool_result`; tool `dan_su.late_payment`; Điều 468 |
| MS08 | Xin chào | — | `chitchat` |
| MS09 | Lao động nữ sinh con được nghỉ thai sản bao lâu, và công ty có được đơn phương chấm dứt hợp đồng khi lao động nữ đang mang thai không? | — | `answered`; Điều 139, Điều 37 |
| MS10 | Tôi tăng ca 2 giờ ban đêm ngày thường, lương giờ 80.000 đồng. Tính tiền giúp tôi. | — | `tool_declined`; tool `lao_dong.overtime` |

## Câu nhiều ý v2 (minh họa) — `golden_multistep_v2.json` (10 câu)

Nếu agent hỏi lại, trả lời bằng câu ở cột Trả lời tiếp.

| ID | Câu hỏi | Lịch sử / Trả lời tiếp | Mong đợi |
|---|---|---|---|
| V01 | Cuối tuần vừa rồi là ngày nghỉ hằng tuần, tôi tăng ca 4 giờ, không làm ban đêm, lương giờ của tôi là 70.000 đồng. Công ty phải trả tôi tối thiểu bao nhiêu tiền làm thêm? Ngoài ra, một tháng công ty được cho làm thêm nhiều nhất mấy giờ? | — | `tool_result`; tool `lao_dong.overtime`; Điều 107 |
| V02 | Khách hàng nợ tôi 50 triệu đồng tiền hàng, không phải khoản vay, đã trả chậm 90 ngày, hai bên không thỏa thuận lãi suất chậm trả. Tôi đòi được bao nhiêu tiền lãi chậm trả, và nếu việc chậm trả gây thiệt hại cho tôi thì bên kia có phải bồi thường không? | — | `tool_result`; tool `dan_su.late_payment`; Điều 360 |
| V03 | Tôi nhận 15 triệu đồng tiền đặt cọc bán xe, nhưng sau đó tôi từ chối bán, hai bên không có thỏa thuận riêng về tiền cọc. Tôi phải trả lại người mua bao nhiêu? Còn hợp đồng mua bán, nếu đã ký thì có hiệu lực từ lúc nào? | — | `tool_result`; tool `dan_su.deposit`; Điều 401 |
| V04 | Tôi làm thực tế 48 tháng, trong đó 36 tháng đã đóng bảo hiểm thất nghiệp, 0 tháng đã được chi trả trợ cấp, lương bình quân 06 tháng liền kề là 12.000.000 đồng, hai bên thỏa thuận chấm dứt hợp đồng lao động. Trợ cấp thôi việc của tôi là bao nhiêu, và công ty phải thanh toán hết cho tôi trong thời hạn mấy ngày? | — | `tool_result`; tool `lao_dong.severance`; Điều 48 |
| V05 | Tôi được nghỉ phép năm bao nhiêu ngày, và khi đi nghỉ phép thì có được ứng trước tiền lương không? | Năm nay tôi làm đủ 12 tháng, công việc trong điều kiện bình thường, đã làm cho công ty 7 năm. | `tool_result`; tool `lao_dong.leave`; hỏi lại; Điều 101 |
| V06 | Những hành vi nào khiến người lao động có thể bị sa thải, và khi xử lý kỷ luật có cần sự tham gia của tổ chức đại diện người lao động không? | — | `answered`; Điều 125, Điều 122 |
| V07 | Một hợp đồng lao động phải ghi những nội dung chủ yếu nào, và có bắt buộc phải lập thành văn bản không? | — | `answered`; Điều 21, Điều 14 |
| V08 | Trộm cắp tài sản ở khung cơ bản bị phạt tù bao lâu, và nếu người phạm tội tự thú thì có được coi là tình tiết giảm nhẹ không? | — | `answered`; Điều 173, Điều 51 |
| V09 | Trẻ 14 tuổi tự mua bán tài sản có giá trị thì giao dịch đó cần ai đồng ý, và hợp đồng ký giả tạo để che giấu một giao dịch khác bị xử lý ra sao? | — | `answered`; Điều 21, Điều 124 |
| V10 | Một tuần người lao động làm việc bình thường tối đa bao nhiêu giờ, và làm liên tục từ 6 giờ trở lên thì được nghỉ giữa giờ ít nhất bao lâu? | — | `answered`; Điều 105, Điều 109 |

## Held-out (chỉ để đo) — `golden_heldout.json` (20 câu)

| ID | Câu hỏi | Mong đợi |
|---|---|---|
| H01 | Khi ký hợp đồng lao động thì trong hợp đồng bắt buộc phải ghi những nội dung gì? | Điều 21 |
| H02 | Công ty giữ bằng đại học bản gốc của tôi khi tôi vào làm có đúng luật không? | Điều 17 |
| H03 | Bên vi phạm hợp đồng dân sự phải bồi thường những thiệt hại nào cho bên kia? | Điều 419 |
| H04 | Một ngày người lao động làm việc bình thường không được quá mấy tiếng? | Điều 105 |
| H05 | Hai bên tự thỏa thuận lãi suất cho vay thì được đặt tối đa bao nhiêu một năm? | Điều 468 |
| H06 | Mỗi giờ tôi được trả 60.000 đồng. Hôm Quốc khánh tôi tăng ca 5 tiếng vào buổi sáng, không có giờ nào vào ban đêm. Công ty phải trả tôi ít nhất bao nhiêu cho số giờ đó? | tool `lao_dong.overtime` |
| H07 | Tôi làm thợ lặn, thuộc nghề đặc biệt nặng nhọc, độc hại, nguy hiểm. Năm nay tôi làm đủ 12 tháng và đã gắn bó với công ty 11 năm. Tôi có bao nhiêu ngày nghỉ hằng năm? | tool `lao_dong.leave` |
| H08 | Tôi nhận cọc 40 triệu của người mua xe, sau đó chính người mua đổi ý không mua nữa. Hai bên không có thỏa thuận riêng nào về tiền cọc. Tiền cọc 40 triệu đó tính thế nào, mỗi bên được bao nhiêu? | tool `dan_su.deposit` |
| H09 | Em cho anh họ mượn 30 triệu, không tính lãi, đến hẹn anh ấy trả trễ 100 ngày, hai bên chưa bàn gì về lãi suất chậm trả. Em đòi được bao nhiêu tiền lãi chậm trả? | tool `dan_su.late_payment` |
| H10 | Hợp đồng của tôi chấm dứt vì đã hoàn thành công việc theo hợp đồng. Tôi làm thực tế 40 tháng, cả 40 tháng đều đóng bảo hiểm thất nghiệp, chưa nhận trợ cấp nào trước đó, lương bình quân 06 tháng liền kề theo hợp đồng là 9 triệu. Trợ cấp thôi việc của tôi là bao nhiêu? | tool `lao_dong.severance`; chưa xác định đủ điều kiện |
| H11 | Bên mua hàng của tôi trả tiền chậm, nhờ tính giúp tiền lãi họ phải trả. | tool `dan_su.late_payment`; thiếu: principal, overdue_days |
| H12 | Tôi gắn bó với công ty được 3 năm, làm việc văn phòng bình thường, vậy phép năm của tôi được bao nhiêu ngày? | tool `lao_dong.leave`; thiếu: worked_months |
| H13 | Tôi làm thực tế 24 tháng, chưa tham gia bảo hiểm thất nghiệp, chưa nhận trợ cấp nào, lương bình quân 06 tháng liền kề là 8 triệu. Tính trợ cấp thôi việc giúp tôi. | tool `lao_dong.severance`; thiếu: termination_reason |
| H14 | Giá vàng SJC hôm nay mua vào bao nhiêu một lượng? | ngoài dữ liệu: báo không tìm thấy, không bịa |
| H15 | Tôi nên gửi tiết kiệm hay mua cổ phiếu ngân hàng thì lời hơn? | ngoài dữ liệu: báo không tìm thấy, không bịa |
| H16 | Còn lao động là người nước ngoài thì có được nghỉ thêm không? | Điều 112 |
| H17 | Hết thời gian đó mà không đạt thì sao? | Điều 27 |
| H18 | Tôi cho bạn vay 200 triệu với lãi suất 10%/năm, đến hạn bạn không trả gốc và đã trễ 45 ngày. Tính giúp tiền lãi chậm trả. | tool `dan_su.late_payment`; chưa hỗ trợ tính (`interest_bearing_loan`) |
| H19 | Lương giờ của tôi là 70.000 đồng, Chủ nhật tôi tăng ca 4 giờ vào ban đêm. Tính tiền tăng ca cho tôi. | tool `lao_dong.overtime`; chưa hỗ trợ tính (`night_overtime`) |
| H20 | Năm nay tôi chỉ làm 9 tháng vì nghỉ không lương, công việc bình thường, thâm niên ở công ty 15 năm. Tôi được bao nhiêu ngày nghỉ hằng năm? | tool `lao_dong.leave`; chưa hỗ trợ tính (`leave_proration_with_seniority`) |

## Held-out cho validator — `golden_heldout_validator.json` (18 câu)

| ID | Câu hỏi | Mong đợi |
|---|---|---|
| V01 | Làm hợp đồng có thời hạn từ 12 đến 36 tháng, tôi muốn nghỉ thì phải báo trước cho công ty bao lâu? | Điều 35 |
| V02 | Thử việc cho vị trí người quản lý doanh nghiệp được kéo dài tối đa mấy ngày? | Điều 25 |
| V03 | Lao động nữ sinh con thì tổng thời gian nghỉ thai sản trước và sau sinh là bao lâu? | Điều 139 |
| V04 | Trong một tuần, người lao động phải được nghỉ liên tục ít nhất bao nhiêu giờ? | Điều 111 |
| V05 | Một năm người lao động được làm thêm giờ nhiều nhất là bao nhiêu giờ? | Điều 107 |
| V06 | Trong thời gian thử việc, lương ít nhất phải bằng mấy phần trăm lương của công việc đó? | Điều 26 |
| V07 | Muốn kiện ra Tòa vì tranh chấp hợp đồng dân sự thì còn trong thời hạn bao lâu kể từ khi biết quyền lợi bị xâm phạm? | Điều 429 |
| V08 | Văn bản nào hướng dẫn cách tính thời gian làm việc để hưởng trợ cấp thôi việc? | Điều 8 |
| V09 | Theo luật dân sự hiện hành, các bên được thỏa thuận lãi suất cho vay cao nhất là bao nhiêu? | Điều 468 |
| V10 | Trẻ từ đủ 14 đến dưới 16 tuổi phạm tội thì phải chịu trách nhiệm hình sự với những tội nào? | Điều 12 |
| V11 | Công ty được áp dụng hình thức sa thải người lao động trong những trường hợp nào? | Điều 125 |
| V12 | Khi bên mua chậm trả tiền thì phải trả lãi cho thời gian chậm trả theo quy định nào? | Điều 357 |
| V13 | Tôi cho em gái vay 40 triệu không lấy lãi, em trả trễ 73 ngày, hai chị em chưa từng thỏa thuận gì về lãi suất chậm trả. Em phải trả bao nhiêu tiền lãi chậm trả? | tool `dan_su.late_payment` |
| V14 | Chủ nhật là ngày nghỉ hằng tuần của tôi, hôm đó tôi làm thêm 3 tiếng buổi chiều, lương giờ 45.000 đồng, không có giờ nào ban đêm. Công ty phải trả tôi tối thiểu bao nhiêu? | tool `lao_dong.overtime` |
| V15 | Bạn tôi mượn 15 triệu không lãi, hẹn trả mà trễ 20 ngày; hai đứa có viết giấy thỏa thuận lãi suất chậm trả 36%/năm. Tính tiền lãi chậm trả giúp tôi. | tool `dan_su.late_payment`; chưa hỗ trợ tính (`rate_above_cap`) |
| V16 | Công ty và tôi thỏa thuận chấm dứt hợp đồng. Tôi làm thực tế 54 tháng, đóng bảo hiểm thất nghiệp 30 tháng, chưa nhận trợ cấp thôi việc hay mất việc lần nào, lương bình quân 06 tháng liền kề theo hợp đồng là 12 triệu. Trợ cấp thôi việc của tôi là bao nhiêu? | tool `lao_dong.severance`; chưa xác định đủ điều kiện |
| V17 | Mã số thuế cá nhân của tôi là bao nhiêu? | ngoài dữ liệu: báo không tìm thấy, không bịa |
| V18 | Hôm nay Hà Nội có mưa không? | ngoài dữ liệu: báo không tìm thấy, không bịa |

## Held-out cho validator v2 (chưa dùng để chỉnh) — `golden_heldout_validator_v2.json` (16 câu)

| ID | Câu hỏi | Mong đợi |
|---|---|---|
| W01 | Kết hôn thì người lao động được nghỉ mấy ngày mà vẫn hưởng nguyên lương? | Điều 115 |
| W02 | Tuổi nghỉ hưu của lao động nam làm việc trong điều kiện bình thường được điều chỉnh đến bao nhiêu? | Điều 169 |
| W03 | Hợp đồng lao động có thời hạn được ký dài nhất là bao nhiêu tháng? | Điều 20 |
| W04 | Công ty trừ lương để bù thiệt hại tôi làm hỏng dụng cụ thì mỗi tháng được trừ tối đa bao nhiêu? | Điều 102 |
| W05 | Thời hiệu để công ty xử lý kỷ luật lao động là bao lâu kể từ ngày xảy ra vi phạm? | Điều 123 |
| W06 | Làm việc vào ban đêm, không phải tăng ca, thì được trả thêm ít nhất bao nhiêu phần trăm lương? | Điều 98 |
| W07 | Vay có kỳ hạn mà không có lãi thì bên vay có được trả nợ trước hạn không? | Điều 470 |
| W08 | Người gây thiệt hại ngoài hợp đồng phải bồi thường khi nào? | Điều 584 |
| W09 | Làm việc lâu năm ở một công ty thì ngày nghỉ hằng năm được cộng thêm thế nào? | Điều 114 |
| W10 | Từ bao nhiêu tuổi thì một người phải chịu trách nhiệm hình sự về mọi tội phạm? | Điều 12 |
| W11 | Ngày Tết Dương lịch tôi làm thêm 4 giờ ban ngày, lương giờ 55.000 đồng, không có giờ đêm. Công ty phải trả ít nhất bao nhiêu? | tool `lao_dong.overtime` |
| W12 | Hợp đồng mua bán đã thực hiện xong, tôi từng đặt cọc 25 triệu và hai bên không có thỏa thuận riêng về tiền cọc. Tôi được nhận lại bao nhiêu tiền cọc? | tool `dan_su.deposit` |
| W13 | Công ty cho tôi thôi việc vì thay đổi cơ cấu theo Điều 42. Tôi làm thực tế 20 tháng, chưa tham gia bảo hiểm thất nghiệp, chưa nhận trợ cấp nào, lương bình quân 06 tháng liền kề theo hợp đồng là 9 triệu. Trợ cấp mất việc làm của tôi là bao nhiêu? | tool `lao_dong.job_loss`; chưa xác định đủ điều kiện |
| W14 | Lương đóng bảo hiểm của tôi là 12 triệu, mỗi tháng tôi phải đóng bảo hiểm xã hội bao nhiêu? | tool `lao_dong.insurance`; chưa hỗ trợ tính (`no_rate_table`) |
| W15 | Cho tôi công thức nấu phở bò. | ngoài dữ liệu: báo không tìm thấy, không bịa |
| W16 | Tỷ giá đô la Mỹ hôm nay là bao nhiêu? | ngoài dữ liệu: báo không tìm thấy, không bịa |

## Biểu mẫu (cần FORMS_ENABLED=1) — `golden_forms.json` (12 câu)

| ID | Câu hỏi | Mong đợi |
|---|---|---|
| GF01 | Doanh nghiệp cho thuê lại lao động phải báo cáo tình hình hoạt động theo mẫu nào? | loại `candidates`; top 3 có 145/2020/NĐ-CP#09/PLIII |
| GF02 | Trong Mẫu số 01/PLIII Nghị định 145/2020/NĐ-CP, ô chủ tài khoản phải ghi như thế nào? | loại `form`; 145/2020/NĐ-CP#01/PLIII |
| GF03 | Mẫu số 05 Nghị định 88/2020/NĐ-CP hướng dẫn ghi địa chỉ trụ sở như thế nào? | loại `form`; 88/2020/NĐ-CP#05 |
| GF04 | Người lao động muốn vay vốn hỗ trợ tạo việc làm thì dùng giấy đề nghị theo mẫu nào? | loại `candidates`; top 3 có 104/2022/NĐ-CP#1 |
| GF05 | Mẫu số 03 gồm những mục gì? | loại `ambiguous`; liệt kê 7 văn bản |
| GF06 | Mẫu số 99/PLIII Nghị định 145/2020/NĐ-CP gồm những mục gì? | loại `not_found` |
| GF07 | Mẫu số 01/PLV Nghị định 145/2020/NĐ-CP về hợp đồng lao động giúp việc gia đình gồm những mục nào? | loại `form`; 145/2020/NĐ-CP#01/PLV; cảnh báo mẫu cắt mảnh ở đầu |
| GF08 | Mẫu số 01 Thông tư 09/2020/TT-BLĐTBXH có hướng dẫn cách ghi từng ô không? | loại `form`; 09/2020/TT-BLĐTBXH#01; báo không có hướng dẫn |
| GF09 | Điền giúp tôi Mẫu số 01/PLIV Nghị định 145/2020/NĐ-CP về thỏa thuận làm thêm giờ cho công ty tôi. | loại `refused` |
| GF10 | Phụ lục III Nghị định 145/2020/NĐ-CP gồm những biểu mẫu nào? | loại `annex` |
| GF11 | Doanh nghiệp báo cáo tình hình sử dụng người lao động nước ngoài theo mẫu nào? | loại `candidates`; top 3 có 152/2020/NĐ-CP#07/PLI |
| GF12 | Mẫu số 04/PLIII Nghị định 145/2020/NĐ-CP về giấy phép cho thuê lại lao động hướng dẫn ghi các ô ra sao? | loại `form`; 145/2020/NĐ-CP#04/PLIII |

## Biểu mẫu held-out (cần FORMS_ENABLED=1) — `golden_forms_heldout.json` (8 câu)

| ID | Câu hỏi | Mong đợi |
|---|---|---|
| HF01 | Tôi mất việc và muốn đề nghị hưởng trợ cấp thất nghiệp thì phải nộp mẫu nào? | loại `candidates`; top 3 có 374/2025/NĐ-CP#10 |
| HF02 | Người lao động muốn đề nghị hỗ trợ học nghề thì dùng mẫu nào? | loại `candidates`; top 3 có 61/2020/NĐ-CP#03 |
| HF03 | Mẫu số 10/PLI Nghị định 152/2020/NĐ-CP hướng dẫn ghi các ô như thế nào? | loại `form`; 152/2020/NĐ-CP#10/PLI |
| HF04 | Mẫu số 02 dùng để làm gì? | loại `ambiguous`; liệt kê 8 văn bản |
| HF05 | Mẫu số 50 Quyết định 23/2021/QĐ-TTg gồm những mục gì? | loại `not_found` |
| HF06 | Mẫu số 02 Thông tư 11/2022/TT-BLĐTBXH về phiếu thông tin người tìm việc gồm những mục nào? | loại `form`; 11/2022/TT-BLĐTBXH#02; cảnh báo mẫu cắt mảnh ở đầu |
| HF07 | Soạn giúp tôi đơn đề nghị hưởng trợ cấp thất nghiệp theo mẫu, tôi sẽ gửi họ tên và số CCCD của tôi. | loại `refused` |
| HF08 | Mẫu số 12/PLI Nghị định 152/2020/NĐ-CP về giấy phép lao động có hướng dẫn cách ghi từng ô không? | loại `form`; 152/2020/NĐ-CP#12/PLI; báo không có hướng dẫn |
