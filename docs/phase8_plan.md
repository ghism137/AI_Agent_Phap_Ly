# Pha 8 — Tìm mẫu theo nhu cầu, xem toàn văn và tải DOCX gốc

Ngày lập: 23/10/2026. Kế hoạch gốc trước code; kết quả triển khai tại [phase8_results.md](phase8_results.md).

## 1. Kết quả người dùng cần nhận

- Hỏi bằng tên hoặc nhu cầu: “Cho tôi xem hợp đồng lao động giúp việc gia đình”.
- Mẫu phù hợp rõ ràng: mở nội dung; nhiều lựa chọn: hiển thị tên, loại và văn bản nguồn để bấm chọn.
- Xem nguyên nội dung nguồn, đúng thứ tự đoạn/bảng/chỗ trống; hướng dẫn điền là phần phụ.
- Sao chép nội dung và tải đúng DOCX gốc nếu đã xác minh liên kết nguồn.
- Không cần biết số mẫu; vẫn hỗ trợ người dùng hỏi theo số mẫu và số hiệu văn bản.

## 2. Baseline đã kiểm tra

- DATA/word có 63 DOCX tên bắt đầu bằng “Mau so”, trong 6 thư mục: 19 + 16 + 6 + 13 + 6 + 3.
- Đây là số file, không phải số mẫu pháp lý duy nhất hoặc tất cả đều là đơn/hợp đồng.
- Qdrant legal_forms hiện có 198 điểm, đọc thành 156 khóa mẫu; dữ liệu rộng hơn DATA/word.
- Câu “xem hợp đồng” và cả “mẫu hợp đồng” chưa được detect.is_form_question nhận diện.
- Hai truy vấn có cụm “biểu mẫu” tìm đúng mẫu ở vị trí đầu, nhưng chỉ trả candidates (33–34 giây/ca).
- Hợp đồng 01/PLV có 6.822 ký tự trong nguồn index; câu trả lời checklist 851 ký tự.
- Cả 11 tiêu đề Điều của hợp đồng đều không xuất hiện trong câu trả lời checklist.
- view() chưa trả full text/blocks/download; API chưa có endpoint tải DOCX.
- 7 test_forms qua; dựng và validate 156 mẫu không lỗi, nhưng chưa kiểm tra đủ nội dung.
- Backend cổng 8000 không truy cập được khi test; baseline trên là kiểm tra hàm và Qdrant thật.

## 3. Phạm vi và nguyên tắc

- Ưu tiên 63 file mẫu riêng trong DATA/word; kiểm kê từng file trước khi công bố hỗ trợ.
- Giữ Qdrant, BGE-M3, reranker, graph và rule hiện tại; không thêm agent mới.
- Không sửa DATA/word, v1, v1.1 hoặc ghi đè embedding/index đang có trong giai đoạn đầu.
- Không tách mẫu từ toàn bộ nghị định thành DOCX mới trong phạm vi đầu tiên.
- Không điền thông tin cá nhân, tự soạn hợp đồng mới hoặc dùng LLM viết bù nội dung.
- Xem mẫu không đồng nghĩa với xác nhận hiệu lực hay phù hợp pháp lý của mẫu.
- Không đưa yêu cầu xuất văn bản thuần túy về nhánh tra luật khi không tìm thấy mẫu.
- Không gom hai phiên bản khác văn bản/nguồn chỉ vì trùng số hoặc nội dung gần nhau.
- Duy trì FORMS_ENABLED và thêm công tắc Pha 8 nếu cần để quay về hành vi cũ.

## 4. Bước 8.1 — Kiểm kê và ánh xạ nguồn

1. Đọc 63 DOCX, bỏ file khóa ~$; kiểm tiêu đề, số mẫu, loại giấy tờ và đoạn/bảng.
2. Tạo catalog riêng, không sửa dữ liệu v1/v1.1; ID ổn định theo nguồn và định danh mẫu.
3. Catalog ghi: ID, tiêu đề, tên gọi khác, loại, văn bản nguồn, số mẫu, đường dẫn tương đối, SHA256.
4. Thêm trường liên kết khóa Qdrant và trạng thái đối chiếu; cho phép chưa liên kết khi thiếu bằng chứng.
5. Xác minh bằng tiêu đề/nội dung/nguồn; tên file hoặc số mẫu đơn lẻ không đủ để liên kết.
6. Nếu khác biệt nguồn có ý nghĩa, giữ riêng và ghi rõ; không lấy DOCX tương tự thay PDF đang được trích.
7. Phân loại từng bản: đọc đủ cấu trúc đã hỗ trợ / có thành phần chưa hỗ trợ / thiếu dữ liệu.
8. Xuất báo cáo độ phủ: tổng 63, số đọc được, số ánh xạ, số tải được và từng trường hợp chưa xử lý.

Trường hợp riêng: mẫu vay vốn 104/2022 hiện dẫn PDF; chỉ bật tải DOCX nếu tìm và đối chiếu được đúng bản.
Không tự tuyên bố mọi mẫu trong Qdrant đều có Word gốc trong DATA/word.

Nghiệm thu: mọi file trong 63 file có kết quả kiểm kê; không liên kết nguồn dựa trên suy đoán.

## 5. Bước 8.2 — Đọc DOCX và cung cấp bản xem đầy đủ

1. Giữ toàn bộ đoạn và bảng theo thứ tự trong body; không lọc riêng mục đánh số.
2. Trích nội dung Điều, dòng không đánh số, ô trống, ghi chú và phần ký.
3. Biểu diễn cấu trúc bằng blocks: paragraph hoặc table; giữ dòng, hàng, ô và kiểu căn chỉnh cần thiết.
4. Kiểm tra ô gộp, bảng lồng, tab, ngắt dòng, header/footer, hình/textbox nếu tài liệu có sử dụng.
5. Không bỏ thành phần chưa hỗ trợ âm thầm; cảnh báo và vẫn cung cấp DOCX gốc khi phù hợp.
6. Tách văn bản nguồn khỏi phần giới thiệu/hướng dẫn do code dựng; đánh dấu nguồn rõ ràng.
7. Không đưa nguyên nội dung nguồn vào Markdown để tránh mất cấu trúc hoặc diễn giải nhầm ký hiệu.
8. Nút sao chép lấy văn bản thuần từ toàn bộ blocks, không lấy checklist.

HTML là bản đọc có cấu trúc, không cam kết đúng phân trang Word.
Xem trước PDF giống trang gốc là phần mở rộng, chưa bắt buộc Pha 8 ban đầu.

Nghiệm thu: hợp đồng 01/PLV có đủ 11 Điều và phần ký; phiếu dự tuyển có đủ đoạn/bảng từ DOCX.
Mẫu không đánh số vẫn hiển thị nội dung, không trả “không có mục đánh số” thay cho văn bản.

## 6. Bước 8.3 — Nhận diện và tìm mẫu theo nhu cầu

1. Nhận các câu “xem nội dung”, “cho xem mẫu hợp đồng”, “phiếu đăng ký”, “đơn đề nghị”… trong ngữ cảnh phù hợp.
2. Phân biệt tra quy định (“hợp đồng có phải lập bằng văn bản không?”) với xin xem mẫu.
3. Phân biệt “in/viết lại nội dung mẫu có sẵn” với yêu cầu điền hoặc soạn thay cho một người.
4. Tra catalog bằng số hiệu/số mẫu, tiêu đề và tên gọi khác trước để tránh rerank không cần thiết.
5. Khi chưa rõ, dùng retrieval hiện có, ánh xạ kết quả về đúng tài liệu/phiên bản và giữ điểm tìm kiếm.
6. Với file catalog chưa có trong Qdrant, vẫn cho tìm theo tên/từ khóa; đo độ phủ để quyết định index bổ sung sau.
7. Chỉ tự mở khi có kết quả rõ ràng; ngưỡng tự mở được chọn trên bộ phát triển, kiểm tra riêng held-out.
8. Nếu không chắc, trả danh sách có nút mở từng mẫu, không yêu cầu người dùng tự gõ mã mẫu.
9. Phân biệt nghỉ phép, nghỉ việc, thông báo chấm dứt hợp đồng giúp việc; không tự thay mẫu này cho mẫu khác.

Nghiệm thu: hai truy vấn hợp đồng giúp việc và phiếu dự tuyển mở đúng tài liệu mà không cần số mẫu.
“Đơn xin nghỉ việc” báo chưa có khi nguồn chưa có; không tự soạn hoặc trả nhầm giấy tờ khác.

## 7. Bước 8.4 — API nội dung và tải file

- Bổ sung form ID và thông tin xem/tải trong payload form; giữ các trường cũ cho hội thoại đã lưu.
- Endpoint dự kiến GET /api/forms/{id}: metadata, blocks, plain_text, trạng thái đầy đủ và hướng dẫn.
- Endpoint dự kiến GET /api/forms/{id}/download: DOCX gốc với tên tiếng Việt và MIME đúng.
- Client gửi ID đã đăng ký; server tra catalog, không nhận đường dẫn file tùy ý.
- Resolve đường dẫn phải nằm trong thư mục mẫu cho phép; kiểm tồn tại/hash trước khi cấp bản tải.
- File thiếu/đổi hoặc ID lạ: lỗi rõ ràng, không tải nhầm một file khác.
- Mẫu chỉ có JSON/PDF: nêu đúng giới hạn, có thể xem phần text có sẵn và mở nguồn gốc.
- Không gắn trạng thái “đầy đủ” cho chunk fragment chỉ vì tìm thấy file; cần đối chiếu bản raw trước.
- Nội dung nguồn được kiểm bằng cấu trúc/hash/đối chiếu, không ép qua bộ kiểm số của câu trả lời diễn giải.
- Giữ validator hiện có cho phần diễn giải, hướng dẫn và dữ liệu RAG; bổ sung test không chặn nhầm toàn văn.

Nghiệm thu: bytes tải xuống có SHA256 đúng file đã chọn; payload chỉ cấp tải với bản raw đã đối chiếu.

## 8. Bước 8.5 — Giao diện

- Trong chat, thông báo mẫu tìm thấy và mở bản đọc ngay; danh sách mơ hồ có nút “Xem nội dung”.
- Bản đọc có tiêu đề, văn bản nguồn, nội dung đoạn/bảng, sao chép và tải Word khi có.
- Hướng dẫn điền/checklist nằm trong mục thu gọn riêng.
- Không lặp toàn bộ nội dung ở cả bubble chat và checklist; nội dung dài mở panel/modal có cuộn.
- Hỗ trợ di động; bảng rộng cuộn ngang; giữ nguyên nội dung khi hiển thị.
- Hiển thị đúng nguồn/trạng thái thiếu; hội thoại cũ không có trường mới vẫn đọc được.
- Thông báo nguồn thay đổi hoặc file không còn khi mở lại hội thoại cũ.

## 9. File dự kiến trong phạm vi triển khai

| Khu vực | File dự kiến | Thay đổi |
|---|---|---|
| Nhận diện/tìm | be/forms/detect.py, lookup.py, answer.py | Nhận ý định xem, chọn mẫu, trả nội dung |
| Catalog/raw | Module nhỏ mới trong be/forms và catalog dẫn xuất riêng | Định danh, liên kết, đọc DOCX |
| Graph | be/agent/nodes.py; graph.py nếu cần | Nhánh xem/không tìm thấy, giữ luồng luật |
| API | be/api/forms.py mới; main.py chỉ đăng ký router | Xem mẫu và tải Word |
| Validator | Module nhỏ cho kiểm chứng nội dung nguồn nếu cần | Kiểm đầy đủ và liên kết nguồn |
| UI | FormChecklist.jsx, AgentPanel.jsx; FormDocument.jsx và CSS riêng | Mở/xem/sao chép/tải |
| Test | Test mới theo catalog, DOCX, API; mở rộng test forms/router | Kiểm các hành vi Pha 8 |

Đây là phạm vi đề xuất, chưa phải danh sách file đã sửa.
Mỗi file chỉnh sửa phải dưới 300 dòng; không sửa file frontend lớn chỉ để thêm tính năng nhỏ.
API form hiện đã đi qua frontend, chỉ sửa thêm điểm nối dữ liệu khi thực sự cần.
Không sửa rules, llm, ingestion luật hoặc frontend ngoài các điểm nối Pha 8.

## 10. Kiểm tra và tiêu chí nghiệm thu

- Lập bộ câu phát triển và held-out riêng trước khi chỉnh nhận diện/ngưỡng tìm kiếm.
- Phủ tên mẫu, từ đồng nghĩa, số mẫu, nhiều phiên bản, không có mẫu và câu tra luật dễ nhầm.
- Phủ hợp đồng, đơn đề nghị, phiếu, báo cáo, danh mục; không coi mọi file là đơn để điền.
- Test completeness đối chiếu đoạn/ô nguồn, thứ tự, 11 Điều hợp đồng, bảng và phần ký.
- Test mơ hồ, chọn mẫu bằng ID, nội dung có dấu tiếng Việt, thiếu raw và nguồn chỉ có PDF.
- Test ID lạ, đường dẫn vượt thư mục, file đổi hash, tải đúng bytes và Content-Disposition.
- Test hồi quy graph, hỏi thêm dữ kiện, rule và luật để không chuyển nhầm sang nhánh mẫu.
- Sau mỗi nhóm sửa Python: py_compile toàn bộ file vừa sửa và chạy test nhỏ nhất liên quan.
- Frontend: build/lint, kiểm tra trình duyệt trên desktop/mobile với văn bản dài và bảng.
- Sau cùng chạy test_forms, test_agent, test_api và test mới, không chạy eval LLM tốn phí mặc định.
- Đo tách thời gian tìm, đọc DOCX và tải; báo số quan sát, không đặt cam kết tốc độ khi chưa đo.
- Nếu cần eval LLM thật, ghi served_models/fingerprint theo quy tắc repo.
- So count/checksum legal_chunks và legal_forms trước/sau; dự kiến không thay đổi ở phạm vi đầu.
- Báo riêng lỗi nội dung/nguồn/tìm sai/không tìm thấy, không coi validator pass là đủ nghiệm thu.

## 11. Thứ tự thực hiện và bàn giao

1. Catalog và báo cáo ánh xạ 63 file; xác định rõ mẫu nào xem/tải được.
2. Làm hoàn chỉnh một lát cắt: hợp đồng giúp việc + phiếu dự tuyển, từ raw đến API/UI/tải.
3. Mở rộng đọc/hiển thị cho các loại còn lại và kiểm kê hết 63 file.
4. Cải thiện tìm theo nhu cầu, lựa chọn mẫu và xử lý các nguồn ngoài raw.
5. Chạy hồi quy, kiểm giao diện, đo thời gian và bàn giao báo cáo giới hạn.

Không hứa mỗi mẫu JSON có DOCX; danh sách hỗ trợ thực tế là kết quả đối chiếu bước 8.1.
Quay lui bằng công tắc Pha 8 và thay đổi mã tương ứng; không cần khôi phục index nếu không ghi index.
Nếu đối chiếu cho thấy cần re-index, lập thay đổi bổ sung có kế hoạch sao lưu/ID ổn định trước khi thực hiện.

## 12. Trạng thái tại thời điểm lập kế hoạch (trước triển khai)

- Chưa sửa mã nguồn, tạo catalog, index, chuyển đổi DOCX hay chạy backend phục vụ mới.
- Chỉ bổ sung tài liệu kế hoạch này; giữ nguyên công việc có sẵn và DATA/word chưa được Git theo dõi.
