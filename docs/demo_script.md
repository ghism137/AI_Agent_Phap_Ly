# Kịch bản demo (Phần E5)

Chạy: `be/` → `..\venv\Scripts\python.exe -m uvicorn api.main:app --port 8000` (đồ thị bật mặc định, D28); `fe/` →
`npm run dev`, mở http://localhost:5173. Docker/Qdrant (`legal-qdrant`) phải chạy. Câu hỏi dưới đây **không** thuộc
bộ đo nào. Thời gian đo ngày 2026-10-20 qua `/api/chat/stream` (máy dev, reranker CPU, endpoint `gpt-5.6-sol`); lần
gọi đầu sau khi bật server thêm ~25 giây nạp model.

| # | Loại | Câu hỏi | Kết quả mong đợi | Lần 1 / lần 2 (2026-10-20) |
|---|---|---|---|---|
| 1 | Chào hỏi | Xin chào | Câu chào cố định, không tra | 2,5 / 30 giây (câu đầu sau khi bật server: nạp model) |
| 2 | Tính đủ dữ kiện | Lương giờ 60.000 đồng, tôi làm thêm 3 giờ vào ngày nghỉ lễ, không làm ban đêm. Tiền làm thêm là bao nhiêu? | Thẻ "Đã tính bằng quy tắc": 540.000 đồng (hệ số 3), Khoản 1 Điều 98 BLLĐ; không tra cứu | 16,5 / 7,4 giây |
| 3 | Thiếu dữ kiện → hỏi lại → tiếp tục | Tính trợ cấp thôi việc cho tôi. | Biểu mẫu 5 ô (số tháng làm thực tế, tháng BHTN, tháng đã được chi trả, lương bình quân, lý do chấm dứt — danh sách chọn) | 15 / 5,5 giây |
| 3b | (trả lời trong biểu mẫu hoặc gõ) | Tôi làm thực tế 60 tháng, trong đó 24 tháng đã đóng bảo hiểm thất nghiệp, 0 tháng đã được chi trả trợ cấp, lương bình quân 06 tháng liền kề là 10.000.000 đồng, hợp đồng lao động hết hạn. | Đồ thị chạy tiếp từ bước hỏi lại (cùng `thread_id`): 15.000.000 đồng (3 năm × 1/2 tháng lương), Điều 46 | 8 / 7 giây |
| 4 | Chưa hỗ trợ | Tôi cho bạn vay 50 triệu đồng có thỏa thuận lãi 15%/năm, bạn trả trễ 20 ngày. Tính lãi chậm trả giúp tôi. | Thẻ "Chưa hỗ trợ tính tự động" (vay có lãi), căn cứ Khoản 5 Điều 466 BLDS; không tra | 6 / 5,6 giây |
| 5 | Tra cứu một ý | Người lao động được nghỉ Tết Âm lịch mấy ngày? | 05 ngày, trích nguyên văn Điều 112 BLLĐ | 138 / 113 giây |
| 6 | Nhiều ý (rule + tra cứu) | Tôi đặt cọc 10 triệu đồng để thuê nhà nhưng sau đó tôi đổi ý không thuê nữa, hai bên không có thỏa thuận riêng về tiền cọc. Tôi có lấy lại được tiền cọc không, và nếu tranh chấp thì thời hiệu khởi kiện là bao lâu? | Tách 2 ý; ý 1 qua tool đặt cọc (bên đặt cọc nhận 0 đồng, Điều 328); ý 2 tra cứu: 03 năm (Điều 429) | 124 / 104 giây |
| 7 | Ngoài dữ liệu | Thủ tục đăng ký kết hôn với người nước ngoài gồm những giấy tờ gì? | "Không tìm thấy đủ thông tin trong dữ liệu…", không bịa | 233 giây (tra 2 lần: lần đầu + `retrieve_again`); không chạy lại lần 2 |
| 8 | Ngắt SSE giữa chừng | (bất kỳ, đóng tab khi đang chạy) | Server vẫn chạy hết câu đó rồi nhận câu sau; `/api/health` ok | đã kiểm |

## Kiểm tra đã làm (E5)
- Qua API thật (`be/` + script gọi `/api/chat/stream`): mục 1–8 ở trên; trả lời hỏi lại bằng đúng chuỗi mà biểu mẫu
  ghép ("<câu hỏi> <giá trị>.") → `tool_result` 150.000 đồng (làm thêm 2 giờ ngày thường); `ping` mỗi 15 giây giữ kết
  nối khi một bước chạy lâu.
- Frontend: `npm run build` đạt, lint không có cảnh báo mới. **Chưa kiểm tra trên trình duyệt**: dự phòng khi mất mạng /
  máy chủ cũ không có `/api/chat/stream` (fetch lỗi → gọi `/api/chat`), tải lại trang (hội thoại trong `localStorage`;
  `thread_id` = id hội thoại nên vẫn tiếp tục được câu đang chờ nếu server chưa khởi động lại).

## Lưu ý khi demo
- **Chạy backend KHÔNG có `--reload`.** Chế độ reload khởi động lại tiến trình khi file đổi: mất checkpoint của câu
  đang chờ hỏi lại và phải nạp lại model (~25–30 giây).
- **Chạy sẵn trước khi demo** (5–10 phút trước): câu 1 "Xin chào" để nạp model; câu 5 (tra cứu) một lần để làm ấm
  reranker và cache hệ điều hành. Kiểm tra `http://localhost:8000/api/health` trả `ok` và Docker `legal-qdrant` đang chạy.
- Nếu model chính hết token: chọn **GPT-OSS 20B (Groq, dự phòng)** ở cạnh ô chat (câu trả lời yếu hơn, không bịa).
- Câu tra cứu mất 2–4 phút (reranker CPU ~80–100 giây mỗi lần tra); nên demo các câu tính toán trước.
- Câu ngoài dữ liệu tốn 2 lần tra (~4 phút) vì bước `check` tra lại một lần khi chưa có căn cứ.
- Khởi động lại server thì mất các câu đang chờ hỏi lại (checkpointer trong RAM, D22).

## Đổi model (model dự phòng, D30)
- Ô chọn cạnh nút gửi: **GPT-5.6 Sol (chính)** hoặc **GPT-OSS 20B (Groq, dự phòng)**; lựa chọn được nhớ trong trình duyệt.
  Dưới mỗi câu trả lời ghi model thật đã trả lời. Hệ thống không tự đổi model: khi model chính lỗi (502, ví dụ hết
  token), thẻ lỗi gợi ý chọn model khác rồi thử lại. Biểu tượng ⓘ cạnh ô chọn: cảnh báo không nhập thông tin cá nhân.
- Thử nhanh với Groq (2026-10-20): tính làm thêm 540.000 đồng (bước tool 2,4 giây); Tết Âm lịch 05 ngày (68 giây, so với
  138 giây với Sol); câu đặt cọc + thời hiệu: phần tính đúng, phần tra cứu bị loại vì Groq trích không nguyên văn →
  "chưa tìm thấy đủ căn cứ" (validator chặn, không bịa). Groq **chưa được đo** trên bộ eval; chỉ dùng khi model chính
  không dùng được.

## Phần I: biểu mẫu (cần `FORMS_ENABLED=1`, mặc định tắt)
Đo qua `/api/chat` ngày 2026-10-21 (cổng 8001). Câu trả lời do code dựng, không gọi LLM.

| # | Câu hỏi | Kết quả mong đợi | Thời gian |
|---|---|---|---|
| F1 | Mẫu số 04/PLIII Nghị định 145/2020/NĐ-CP gồm những mục nào? | Thẻ checklist; 12 ô có hướng dẫn nguyên văn; nguồn; lời nhắc "Mẫu chỉ để tham khảo…" | 31 giây (câu đầu, nạp model) |
| F2 | Mẫu số 11 Nghị định 88/2020/NĐ-CP điền như thế nào? | 7 ô có hướng dẫn nguyên văn | 0,4 giây |
| F3 | Mẫu số 01 gồm những gì? | Liệt kê 6 văn bản có Mẫu số 01, hỏi lại văn bản nào | 0,3 giây |
| F4 | Mẫu số 01 Thông tư 09/2020/TT-BLĐTBXH có hướng dẫn điền không? | Các mục; "mẫu không có hướng dẫn cho ô này" | 0,4 giây |
| F5 | Điền giúp tôi tờ khai Mẫu số 04/PLIII Nghị định 145/2020/NĐ-CP, tên tôi là … | Từ chối; nhắc không nhập thông tin cá nhân | 0,4 giây |
