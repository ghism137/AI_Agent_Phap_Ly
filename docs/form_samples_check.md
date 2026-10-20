# Kiểm tra mẫu ghép ô ↔ ghi chú (Phần I, mục 0a)

Quy tắc chặt (FORM-MAP duyệt 2026-10-21): ghép `(n)` chỉ khi ký hiệu xuất hiện đúng một lần trong thân mẫu và đúng một ghi chú bắt đầu bằng `(n)`. 15 mẫu chọn ngẫu nhiên `random.Random(20261021).sample(...)` trong 80/212 đoạn có ký hiệu ô (không tính hàng số thứ tự cột). Cột "Tự kiểm": đánh giá của trợ lý khi đọc lại (Đ = khớp nghĩa, S = ghép sai, ? = không chắc); chủ dự án đọc đối chiếu sau.

## Tóm tắt

- **Tự kiểm 22/22 cặp khớp nghĩa (Đ), 0 ghép sai (S), 0 không chắc.** Một số dòng chứa ô là cả hàng tiêu đề bảng (ví dụ mẫu 3 ô (7), mẫu 9 ô (3)): ghi chú đúng với cột của hàng đó.
- Độ phủ theo **đoạn** (212 đoạn, bỏ hàng số thứ tự cột): 324 ô — ghép 171 (53%), mơ hồ 86 (27%), không có hướng dẫn 67 (21%).
- Độ phủ theo **mẫu** (185 mẫu, ghép các phần của cùng một mẫu trước khi tách — cách module dùng khi trả lời): 302 ô — **ghép 182 (60%), mơ hồ 109 (36%), không có hướng dẫn 11 (4%)**; 53 mẫu có ít nhất một ô được ghép. Mẫu cắt mảnh (6, 8, 13, 14 dưới đây) hiện "không có hướng dẫn" ở mức đoạn vì ghi chú nằm ở phần khác của mẫu.
- "Mơ hồ": có ghi chú nhưng ký hiệu lặp lại (ví dụ "(1)" vừa là tên cơ sở vừa ở chỗ khác) hoặc một ghi chú gộp nhiều ký hiệu ("- (3), (4), (10) Ghi rõ …", "(1), (2) Ghi rõ số nhà …"); ghi chú hiện ở mục ghi chú chung, ô không bị gọi là "không có hướng dẫn".
- **Mẫu không lấy được số (mục 0b):** 1/212 — Thông tư 11/2022/TT-BLĐTBXH, Mẫu số 03 (`provision_id` …/item:1). Nguyên nhân: bảng tiêu đề bị làm phẳng thành chữ, "Mẫu số 03" nằm ở ô bên phải của dòng thứ 3 ("Xã/phường /thị trấn: | Mẫu số 03"), không ở dòng đầu. Đã xử lý: tìm "Mẫu số" trong ô bảng của 5 dòng đầu → 212/212.

## 1. 88/2020/NĐ-CP — Mẫu số 04 — GIÁM ĐỐC SỞ LAO ĐỘNG - THƯƠNG BINH VÀ XÃ HỘI ...............
`chunk_id` 11937122-0dad-50b4-b270-1c0d3a21b0a5 · mảnh: không · ghép 2, mơ hồ 1, không hướng dẫn 0, ghi chú chung 1

| Ô | Dòng chứa ô (gốc) | Ghi chú đã ghép (gốc) | Tự kiểm |
|---|---|---|---|
| (2) | Cơ quan Bảo hiểm xã hội tỉnh/thành phố chịu trách nhiệm chuyển kinh phí hỗ trợ cho cơ sở (… | Điền đầy đủ thông tin về tên chủ tài khoản; số tài khoản; ngân hàng, kho bạc nhà nước nơi cơ sở mở tài khoản. | Đ |
| (3) | DANH SÁCH NGƯỜI LAO ĐỘNG ĐƯỢC HỖ TRỢ KINH PHÍ ĐÀO TẠO CHUYỂN ĐỔI NGHỀ NGHIỆP (3) | Tùy theo yêu cầu quản lý, Sở Lao động - Thương binh và Xã hội có thể bổ sung thêm các cột thông tin khác trong bảng danh… | Đ |
- Mơ hồ (ghi chú vào ghi chú chung): (1)
- Ghi chú chung (đầu): (1) Ghi đầy đủ tên cơ sở.

## 2. 70/2023/NĐ-CP — Mẫu số 17/PLI — BÁO CÁO TÌNH HÌNH NGƯỜI LAO ĐỘNG NƯỚC NGOÀI ĐẾN LÀM VIỆC
`chunk_id` ce86c79f-362d-54eb-bf7a-6ed39ffde8e4 · mảnh: không · ghép 0, mơ hồ 1, không hướng dẫn 0, ghi chú chung 1

- Mơ hồ (ghi chú vào ghi chú chung): (1)
- Ghi chú chung (đầu): (1) Bộ Lao động - Thương binh và Xã hội (Cục Việc làm) và Sở Lao động - Thương binh và Xã hội tỉnh, thành phố...

## 3. 88/2020/NĐ-CP — Mẫu số 09 — I. THÔNG TIN VỀ CƠ SỞ
`chunk_id` 68ed20d1-9f5c-5fb9-99df-68602515803b · mảnh: không · ghép 6, mơ hồ 1, không hướng dẫn 0, ghi chú chung 2

| Ô | Dòng chứa ô (gốc) | Ghi chú đã ghép (gốc) | Tự kiểm |
|---|---|---|---|
| (1) | Kính gửi: Sở Lao động - Thương binh và Xã hội (1) | Ghi tên tỉnh, thành phố trực thuộc trung ương, nơi người sử dụng lao động đóng bảo hiểm xã hội cho người lao động. | Đ |
| (3) | 2. Địa chỉ trụ sở(3): | Ghi đầy đủ địa chỉ nơi cơ sở đóng trụ sở: số nhà, ngõ (ngách, hẻm), đường phố, tổ (thôn, xóm, ấp), xã (phường, thị trấn)… | Đ |
| (4) | 3. Điện thoại cố định: ..............................Điện thoại di động: (4) | Ghi rõ số điện thoại của cơ sở; số điện thoại di động của cá nhân liên hệ giải quyết hỗ trợ người lao động của cơ sở. | Đ |
| (5) | 5. Người đại diện(5): Chức vụ | Ghi đầy đủ họ và tên người đại diện của cơ sở. | Đ |
| (6) | 2. Đăng ký nhận thông báo kết quả giải quyết thủ tục hành chính bằng:(6) | Chỉ được lựa chọn một hình thức và đánh dấu X vào ô trống □ . | Đ |
| (7) | Số TT ¦ Họ và tên ¦ Ngày tháng năm sinh ¦ Giới tính ¦ Số sổ bảo hiểm xã hội/Mã số bảo hiểm… | Ứng với từng người lao động chỉ được chọn một hình thức nhận tiền hỗ trợ là “Chuyển khoản” hoặc “Tiền mặt”, đồng thời đi… | Đ |
- Mơ hồ (ghi chú vào ghi chú chung): (2)
- Ghi chú chung (đầu): (2) Ghi đầy đủ tên cơ sở. / - Trường hợp chuyển khoản: Ghi số tài khoản và ngân hàng của người lao động được nhận chế độ;

## 4. 104/2022/NĐ-CP — Mẫu số 1 — GIẤY ĐỀ NGHỊ VAY VỐN
`chunk_id` ed0101a4-24ea-5540-ac13-cbd1b205d340 · mảnh: không · ghép 1, mơ hồ 0, không hướng dẫn 0, ghi chú chung 0

| Ô | Dòng chứa ô (gốc) | Ghi chú đã ghép (gốc) | Tự kiểm |
|---|---|---|---|
| (1) | Nơi thường trú hoặc nơi tạm trú(1):.......................................................… | Trường hợp đề nghị vay vốn tại nơi thường trú thì ghi thông tin nơi thường trú; trường hợp đề nghị vay vốn tại nơi tạm t… | Đ |

## 5. 70/2023/NĐ-CP — Mẫu số 07/PLI — BẢNG TỔNG HỢP NGƯỜI LAO ĐỘNG NƯỚC NGOÀI
`chunk_id` ebb3fe28-115c-524b-8346-4d57b67b7f17 · mảnh: không · ghép 0, mơ hồ 1, không hướng dẫn 0, ghi chú chung 4

- Mơ hồ (ghi chú vào ghi chú chung): (1)
- Ghi chú chung (đầu): (1) Bộ Lao động - Thương binh và Xã hội (Cục Việc làm)/Sở Lao động - Thương binh và Xã hội tỉnh, thành phố.(Trường hợp doanh nghiệp/tổ chức thuộc đối tượng thực hiện việc cấp giấy phép lao động tại Bộ…

## 6. 75/2023/NĐ-CP — Mẫu số 7 — HỢP ĐỒNG KHÁM BỆNH, CHỮA BỆNH BẢO HIỂM Y TẾ Năm 202…
`chunk_id` b551a84d-b6a2-5de5-8e72-69d06a4e5f1b · mảnh: có · ghép 0, mơ hồ 0, không hướng dẫn 5, ghi chú chung 0

- Không có hướng dẫn: (1), (2), (3), (4), (5)

## 7. 374/2025/NĐ-CP — Mẫu số 22 — TỔ CHỨC DỊCH VỤ VIỆC LÀM CÔNG … ______________________________________
`chunk_id` 2db3a08f-1a97-5441-a64e-c27ca52eb436 · mảnh: không · ghép 0, mơ hồ 0, không hướng dẫn 2, ghi chú chung 1

- Không có hướng dẫn: (1), (2)
- Ghi chú chung (đầu): Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.

## 8. 188/2025/NĐ-CP — Mẫu số 5 — HỢP ĐỒNG KHÁM BỆNH, CHỮA BỆNH BẢO HIỂM Y TẾ NĂM …
`chunk_id` ad3a50df-f628-5fff-9a8a-30aeb4e34e29 · mảnh: có · ghép 0, mơ hồ 0, không hướng dẫn 5, ghi chú chung 0

- Không có hướng dẫn: (1), (2), (3), (4), (5)

## 9. 88/2020/NĐ-CP — Mẫu số 10 — GIÁM ĐỐC SỞ LAO ĐỘNG - THƯƠNG BINH VÀ XÃ HỘI............
`chunk_id` 149f426c-2c14-5c60-ac11-f3171fce6323 · mảnh: không · ghép 3, mơ hồ 0, không hướng dẫn 0, ghi chú chung 2

| Ô | Dòng chứa ô (gốc) | Ghi chú đã ghép (gốc) | Tự kiểm |
|---|---|---|---|
| (1) | Điều 1. Hỗ trợ kinh phí phục hồi chức năng lao động từ Quỹ bảo hiểm tai nạn lao động, bệnh… | Ghi đầy đủ tên cơ sở. | Đ |
| (2) | DANH SÁCH NGƯỜI LAO ĐỘNG ĐƯỢC HỖ TRỢ KINH PHÍ PHỤC HỒI CHỨC NĂNG LAO ĐỘNG (2) (Kèm theo Qu… | Tùy theo yêu cầu quản lý, Sở Lao động - Thương binh và Xã hội có thể bổ sung thêm các cột thông tin khác trong bảng danh… | Đ |
| (3) | Số TT ¦ Họ và tên ¦ Ngày tháng năm sinh ¦ Giới tính ¦ Số sổ bảo hiểm xã hội/Mã số bảo hiểm… | Ứng với từng người lao động ghi rõ một hình thức trả tiền hỗ trợ là “Chuyển khoản” hoặc “Tiền mặt”, đồng thời điền đủ cá… | Đ |
- Ghi chú chung (đầu): - Trường hợp chuyển khoản: Ghi số tài khoản và ngân hàng của người lao động được nhận chế độ; / - Trường hợp chuyển tiền mặt: Ghi rõ một nơi trả là “Tại cơ quan BHXH” hoặc “Qua tổ chức dịch vụ BHXH”.

## 10. 88/2020/NĐ-CP — Mẫu số 12 — GIÁM ĐỐC SỞ LAO ĐỘNG - THƯƠNG BINH VÀ XÃ HỘI...............
`chunk_id` 5ed86768-78d4-547a-a106-3555b7a9ec66 · mảnh: không · ghép 2, mơ hồ 1, không hướng dẫn 0, ghi chú chung 1

| Ô | Dòng chứa ô (gốc) | Ghi chú đã ghép (gốc) | Tự kiểm |
|---|---|---|---|
| (2) | Cơ quan Bảo hiểm xã hội tỉnh/thành phố chịu trách nhiệm chuyển kinh phí hỗ trợ cho (1) ...… | Điền đầy đủ thông tin về tên chủ tài khoản; số tài khoản; ngân hàng, kho bạc nhà nước nơi cơ sở mở tài khoản. | Đ |
| (3) | DANH SÁCH CÁC ĐỐI TƯỢNG ĐƯỢC HỖ TRỢ KINH PHÍ HUẤN LUYỆN AN TOÀN, VỆ SINH LAO ĐỘNG(3) (Kèm … | Tùy theo yêu cầu quản lý, Sở Lao động - Thương binh và Xã hội có thể bổ sung thêm các cột thông tin khác trong bảng danh… | Đ |
- Mơ hồ (ghi chú vào ghi chú chung): (1)
- Ghi chú chung (đầu): (1) Ghi đầy đủ tên cơ sở.

## 11. 88/2020/NĐ-CP — Mẫu số 05 — I. THÔNG TIN VỀ CƠ SỞ
`chunk_id` 7f76566d-4591-5654-8705-ce7511e7288e · mảnh: không · ghép 6, mơ hồ 1, không hướng dẫn 0, ghi chú chung 1

| Ô | Dòng chứa ô (gốc) | Ghi chú đã ghép (gốc) | Tự kiểm |
|---|---|---|---|
| (1) | Kính gửi: Sở Lao động - Thương binh và Xã hội (1) | Ghi tên tỉnh, thành phố trực thuộc trung ương nơi người sử dụng lao động đóng bảo hiểm xã hội cho người lao động. | Đ |
| (3) | 2. Địa chỉ trụ sở(3): | Ghi đầy đủ địa chỉ nơi cơ sở đóng trụ sở: số nhà, ngõ (ngách, hẻm), đường phố, tổ (thôn, xóm, ấp), xã (phường, thị trấn)… | Đ |
| (4) | 3. Điện thoại cố định: ........................... Điện thoại di động: (4) | Ghi rõ số điện thoại của cơ sở; số điện thoại di động của cá nhân liên hệ giải quyết hỗ trợ người lao động của cơ sở. | Đ |
| (5) | 5. Người đại diện(5): Chức vụ . | Ghi đầy đủ họ và tên người đại diện của cơ sở. | Đ |
| (6) | c) Tài khoản nhận tiền hỗ trợ của cơ sở(6): | Điền đầy đủ thông tin về tên chủ tài khoản; số tài khoản; ngân hàng, kho bạc nhà nước nơi cơ sở mở tài khoản. | Đ |
| (7) | 2. Đăng ký nhận thông báo kết quả giải quyết thủ tục hành chính bằng:(7) | Chỉ được lựa chọn một hình thức và đánh dấu X vào ô trống □ | Đ |
- Mơ hồ (ghi chú vào ghi chú chung): (2)
- Ghi chú chung (đầu): (2) Ghi đầy đủ tên cơ sở,

## 12. 09/2020/TT-BLĐTBXH — Mẫu số 04 — Văn bản đồng ý việc sử dụng người chưa đủ 13 tuổi làm việc
`chunk_id` 366bfe2e-3ddb-55e7-bbf4-82b816666efe · mảnh: không · ghép 0, mơ hồ 1, không hướng dẫn 0, ghi chú chung 1

- Mơ hồ (ghi chú vào ghi chú chung): (1)
- Ghi chú chung (đầu): (1) Tên doanh nghiệp, cơ quan, tổ chức, hợp tác xã, hộ gia đình, cá nhân

## 13. 188/2025/NĐ-CP — Mẫu số 3
`chunk_id` 59ac25ec-6986-51aa-8b80-30dcc1037ae3 · mảnh: có · ghép 0, mơ hồ 0, không hướng dẫn 2, ghi chú chung 0

- Không có hướng dẫn: (1), (2)

## 14. 11/2022/TT-BLĐTBXH — Mẫu số 02 — PHIẾU THÔNG TIN VỀ NGƯỜI LAO ĐỘNG
`chunk_id` 780eeb82-3ea9-59f0-a6c3-be1f67ed5074 · mảnh: có · ghép 0, mơ hồ 2, không hướng dẫn 8, ghi chú chung 2

- Mơ hồ (ghi chú vào ghi chú chung): (1), (2)
- Không có hướng dẫn: (3), (4), (5), (6), (7), (8), (9), (10)
- Ghi chú chung (đầu): Thông tin thu thập sẽ được sử dụng trong việc xây dựng cơ sở dữ liệu việc tìm người - người tìm việc, phục vụ kết nối cung - cầu lao động của cơ quan nhà nước có thẩm quyền. / - (1) Ghi số CCCD, trườn…

## 15. 145/2020/NĐ-CP — Mẫu số 01/PLIII — GIẤY CHỨNG NHẬN TIỀN KÝ QUỸ HOẠT ĐỘNG CHO THUÊ LẠI LAO ĐỘNG
`chunk_id` 50acf2a0-b797-5586-a32a-333c2e8d1392 · mảnh: không · ghép 2, mơ hồ 0, không hướng dẫn 0, ghi chú chung 0

| Ô | Dòng chứa ô (gốc) | Ghi chú đã ghép (gốc) | Tự kiểm |
|---|---|---|---|
| (1) | Chủ tài khoản: (1) | Chủ tài khoản ký quỹ là người đại diện theo pháp luật của doanh nghiệp theo giấy chứng nhận đăng ký kinh doanh. | Đ |
| (2) | Chức danh của chủ tài khoản: (2) | Chức danh của người đại diện theo pháp luật của doanh nghiệp theo giấy chứng nhận đăng ký kinh doanh. | Đ |

