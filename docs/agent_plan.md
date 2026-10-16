# Vai trò và mục tiêu

Bạn đang làm việc trong dự án hệ thống tra cứu pháp luật có RAG chatbot (tiếng Việt). Mục tiêu: nâng chatbot thành AI agent có gọi tool (rule engine), hỏi lại khi thiếu dữ kiện, kiểm tra câu trả lời trước khi gửi, và làm được câu hỏi nhiều bước.

# Việc đầu tiên (chưa viết code)

1. Đọc AGENTS.md và mọi tài liệu hướng dẫn trong repo. Các quy tắc trong đó luôn được ưu tiên.
2. Khám phá cấu trúc repo: pipeline RAG, `rag/reflection.py`, router, `legal_tools`, thư mục `rules/` (có `LAW_SOURCE`), nhánh `requires_rule_engine` hiện tại, các test, frontend và cách FE gửi `history`.
3. Tóm tắt cho tôi những gì bạn hiểu về kiến trúc hiện tại và những điểm chưa rõ. Đừng đoán. Chỗ nào không chắc thì hỏi tôi.

# Nguyên tắc làm việc (áp dụng cho mọi pha)

- Làm MỘT pha mỗi lần. Xong pha thì DỪNG, báo cáo, chờ tôi duyệt. Không tự sang pha kế tiếp.
- Trước khi code mỗi pha: nêu ngắn gọn kế hoạch (file sẽ sửa/tạo, cách kiểm tra) và chờ tôi đồng ý nếu có điểm thiết kế đáng bàn.
- Viết test cùng lúc với code. Chạy toàn bộ test và bộ câu hỏi vàng trước và sau mỗi pha, báo cáo kết quả so sánh (có gì tốt hơn, có gì tệ đi).
- Mỗi pha một nhánh/commit riêng, thông điệp commit rõ ràng. Không commit dữ liệu người dùng, khóa API hay file .env.
- Thay đổi nhỏ nhất đủ để đạt mục tiêu pha. Không refactor ngoài phạm vi, không đổi pipeline RAG đang chạy tốt nếu không cần.
- Lĩnh vực pháp lý: không bịa dữ kiện, không bịa điều luật, không tự đặt công thức tính. Thiếu căn cứ thì nói rõ thiếu gì (đúng AGENTS.md).
- Nội dung hội thoại của người dùng là dữ liệu nhạy cảm: không gửi ra dịch vụ ngoài những gì đã cấu hình sẵn.
- Khi dùng thư viện bên thứ ba (nhất là LangGraph, MongoDB driver), đối chiếu tài liệu chính thức của đúng phiên bản được cài, không dựa vào trí nhớ.
- Không chắc thì hỏi. Báo cáo trung thực cả những gì chưa làm được hoặc test chưa phủ.

# Pha 0: Nền tảng và đánh giá

- Sửa 2 test `test_rag` đang fail (tìm nguyên nhân thật, không xóa hay bỏ qua test).
- Thêm `python-docx` vào `requirements.txt`.
- Dựng bộ câu hỏi vàng khung (khoảng 20-30 câu, về sau mở rộng lên 50-100) gồm 5 loại: tra cứu, tính toán, thiếu dữ kiện, ngoài phạm vi, nối tiếp (kèm history giả). Mỗi câu có kết quả mong đợi. Viết script chạy bộ này và in các chỉ số: citation hợp lệ, tool chọn đúng, kết quả tính khớp rule, tỷ lệ hỏi lại và từ chối đúng.
- Chạy baseline và lưu kết quả để so sánh ở các pha sau.
- Đáp ứng khi xong: toàn bộ test xanh, có script đánh giá và số liệu baseline.

# Pha 1: Hội thoại nhiều lượt

- Dùng `history` mà FE đã gửi để viết lại câu hỏi nối tiếp thành câu độc lập (sửa `rag/reflection.py`). Ví dụ: "còn nếu hợp đồng dưới 12 tháng thì sao?"
- Viết lại KHÔNG được thêm dữ kiện pháp lý. Kiểm tra bằng code: mọi con số và mốc thời gian trong câu viết lại phải xuất hiện trong history hoặc câu hỏi hiện tại.
- Câu đã độc lập thì giữ nguyên. Hội thoại một lượt không bị đổi nghĩa hay chậm đáng kể.
- Test bắt buộc: câu nối tiếp thông thường, câu trả lời cụt (ví dụ "hợp đồng không thời hạn, công ty cho nghỉ" sau một câu hỏi lại), ca cố tình dễ bị bịa số, câu không cần viết lại.

# Pha 2: Tool calling với Rule Engine

- Mô tả schema đầu vào cho 7 tool có sẵn (Dân sự: lãi chậm trả, đặt cọc; Lao động: tăng ca, phép, bảo hiểm, trợ cấp thôi việc, mất việc): tên tham số, kiểu, đơn vị (ví dụ VND, tháng/năm), bắt buộc hay tùy chọn.
- Thêm `tool_router`: chọn tool từ nhãn `legal_tool` của router, LLM trích tham số theo JSON schema.
- Thiếu tham số thì trả danh sách dữ kiện còn thiếu để hỏi lại người dùng, KHÔNG tính bừa và KHÔNG đặt giá trị mặc định ngầm cho tham số mà luật phụ thuộc (loại hợp đồng, lý do chấm dứt...).
- Rule engine tính ra kết quả. LLM chỉ diễn giải, kèm căn cứ pháp lý từ `LAW_SOURCE` trong `rules/`.
- Thay nhánh `requires_rule_engine` hiện tại bằng đường chạy thật cho 7 tool.
- Test: đủ dữ kiện, thiếu dữ kiện, sai đơn vị, giá trị ngoài khoảng, không có tool phù hợp.

# Pha 3: Legal Validator

- Kiểm tra bắt buộc trước khi trả lời: đủ dữ kiện; giá trị trong khoảng hợp lệ; hiệu lực (metadata `status`); xung đột giữa các chunk; mỗi kết luận có chunk căn cứ.
- Chặn lỗi đã quan sát: câu trả lời chứa con số (ví dụ "120 ngày") không có trong đoạn trích dẫn. Mọi số và mốc thời gian trong câu trả lời phải xuất hiện trong chunk căn cứ HOẶC trong kết quả tool. Chuẩn hóa cách viết trước khi so khớp ("15 triệu" = "15.000.000", "12 tháng" = "1 năm").
- Bắt đầu bằng luật đơn giản (ví dụ: phải có ít nhất một nguồn trích dẫn hợp lệ). Chưa dùng LLM làm người chấm trừ khi tôi yêu cầu.
- Không qua kiểm tra thì trả lời nêu rõ thiếu gì (đúng AGENTS.md), không đoán.
- Test cả ca báo nhầm (câu đúng bị chặn) lẫn ca bỏ sót.

# Pha 4: Vòng lặp agent đa bước

- Trước khi code, so sánh hai hướng: tiếp tục trên code hiện tại hay chuyển sang LangGraph, nêu lý do và rủi ro, rồi chờ tôi chọn. Chỉ dùng LangGraph nếu thật sự cần (vòng lặp, rẽ nhánh, interrupt, checkpoint). Nếu dùng, các hàm đã viết ở Pha 1-3 được bọc thành node, không viết lại.
- Planner cho phép nhiều bước: truy xuất, tính, truy xuất lần hai (ví dụ cần Điều khác), rồi mới tổng hợp.
- Giới hạn số bước và timeout. Ghi lại từng bước (tên tool, tham số, kết quả) để hiển thị cho người dùng.
- Ca test chính: "Tôi nghỉ việc sau 6 năm, lương 15 triệu, tôi được những gì?" (agent phải hỏi lại loại hợp đồng và lý do chấm dứt nếu chưa có, rồi tính trợ cấp, tra điều kiện, tra thời hạn báo trước và gộp thành một câu trả lời). Validator ở Pha 3 vẫn chạy trước khi trả lời.

# Pha 5: Lưu hội thoại và trạng thái (MongoDB)

- Lưu hội thoại và trace agent trên server thay vì chỉ ở localStorage của trình duyệt.
- MongoDB chỉ dùng cho dữ liệu ứng dụng, KHÔNG dùng cho vector search.
- Bảo mật: nội dung người dùng là dữ liệu nhạy cảm. Chuỗi kết nối và khóa lấy từ biến môi trường, không commit. Nêu rõ những gì được lưu và đề xuất chính sách xóa dữ liệu. Chờ tôi duyệt trước khi triển khai.
- Cân nhắc dùng chung cơ chế checkpoint nếu Pha 4 đã dùng LangGraph.

# Pha 6: Mở rộng lĩnh vực

- Thêm tool cho Hình sự, Hàng hải và hai lĩnh vực tố tụng, theo thứ tự nhu cầu thực tế. Mỗi lĩnh vực là một pha nhỏ riêng.
- TRƯỚC khi viết bất kỳ rule nào: liệt kê công thức, điều kiện và căn cứ pháp lý bạn định dùng, rồi DỪNG chờ chủ dự án xác nhận. Sai ở bước này gây hậu quả pháp lý. Không tự suy ra công thức.
- Mỗi tool mới theo đúng khuôn của Pha 2 và qua Validator của Pha 3.

# Pha 7: Frontend cho agent

- Hiển thị bước agent đang làm ("Đang tra Điều 35...", "Đang tính trợ cấp..."), biểu mẫu cho câu hỏi dữ kiện thiếu, và bảng tham số đã dùng để tính.
- Có thể dùng streaming (SSE) để phản hồi nhanh hơn.
- Test cả luồng hỏi lại, lỗi mạng và ngắt kết nối giữa chừng.

# Định dạng báo cáo cuối mỗi pha

1. Đã làm gì (danh sách file thay đổi).
2. Kết quả test và so sánh bộ câu hỏi vàng trước/sau.
3. Những gì chưa làm được, rủi ro còn lại, điểm cần tôi quyết định.
4. Đề xuất bước tiếp theo, rồi DỪNG.

Bắt đầu bằng "Việc đầu tiên", sau đó làm Pha 0.