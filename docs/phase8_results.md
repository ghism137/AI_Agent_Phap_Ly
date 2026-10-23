# Pha 8 — Kết quả triển khai và cách dùng

Ngày: 23/10/2026. Kế hoạch: [phase8_plan.md](phase8_plan.md).

## Hành vi đã triển khai

- Hỏi tên/nhu cầu để tìm mẫu, không bắt buộc số mẫu.
- Tên hoặc tên gọi tương đương khớp rõ một mẫu: mở bản đọc; chưa rõ thì đưa lựa chọn có nút xem.
- Toàn văn đọc từ DOCX đã đối chiếu; giữ thứ tự đoạn, bảng, dòng trống, nội dung Điều và phần ký.
- Có bản đọc trong dialog, sao chép toàn văn, tải Word gốc và hướng dẫn có sẵn trong mẫu.
- Mẫu chỉ có text/PDF vẫn hiển thị nguyên text đã lưu, nêu rõ giới hạn và không cấp DOCX thay thế.
- Không có mẫu thì báo rõ; không chạy tra luật để tự viết bù cho yêu cầu xem mẫu thuần túy.
- Không điền hộ, tự soạn hợp đồng mới hoặc xác nhận hiệu lực pháp lý.

## Nguồn và độ phủ

- Catalog: [be/config/phase8_forms.json](../be/config/phase8_forms.json).
- 63 file “Mau so...” trong DATA/word, tất cả khớp SHA256 với source_registry.json v1.
- Liên kết khóa truy xuất bằng source_id thực sự của raw, không chỉ bằng tên hoặc số mẫu.
- 62 bản đọc dạng đoạn/bảng; 1 bản GIẤY PHÉP LAO ĐỘNG WORK PERMIT có thành phần hình/hộp chữ đặc biệt.
- Bản có thành phần đặc biệt hiển thị cảnh báo và vẫn cho tải nguyên DOCX gốc đã xác minh.
- structured_text chỉ mô tả cách đọc, không chứng nhận giữ nguyên mọi kiểu chữ/phân trang của Word.
- Các file mẫu có thể cùng số nhưng khác văn bản/nguồn/phiên bản; không gộp thành một mẫu mặc định.
- v1/v1.1, raw DOCX và hai collection Qdrant không bị sửa hoặc index lại.

## Cách thử

1. Bật FORMS_ENABLED=1 trong cấu hình backend. Pha 8 mặc định bật khi FORMS_PHASE8 không được đặt.
2. Khởi động backend như README; frontend đặt VITE_USE_MOCK=false và trỏ đúng VITE_API_URL.
3. Hỏi: “Tôi muốn xem nội dung hợp đồng lao động giúp việc gia đình.”
4. Kiểm tra đủ Điều 1–11, phần ký; sao chép hoặc tải Word gốc.
5. Hỏi: “Cho tôi xem phiếu đăng ký dự tuyển lao động.”
6. Hỏi: “Cho tôi xem nội dung Mẫu số 1 Nghị định 104/2022/NĐ-CP.”
7. Với mẫu vay vốn: xem đầy đủ text đang lưu và nguồn PDF; không có nút Word vì chưa có raw tương ứng.
8. Hỏi: “Cho tôi xem đơn xin nghỉ việc.” Hiện báo chưa tìm thấy đúng mẫu trong dữ liệu.
9. Hỏi số mẫu không kèm văn bản: nếu có nhiều nguồn, chọn bằng nút Xem nội dung.

API thêm:

- GET /api/forms/{id}: lấy nội dung theo ID catalog hoặc ID bản text đã đăng ký.
- GET /api/forms/{id}/download: chỉ tải DOCX allowlist, kiểm SHA256 mỗi lần, không nhận đường dẫn tùy ý.
- ID lạ: 404. File thiếu/đổi/hash sai: 409. Tắt tính năng: 404.
- GET raw và tải DOCX không khởi tạo LLM/embedding; xem bản text dùng index ứng dụng hiện có.
- API chat giữ các trường cũ, bổ sung payload form với kind document/candidates/not_found và phase8=true.

## Kiểm tra đã chạy

Lệnh từ repo root:

```powershell
venv\Scripts\python.exe -m py_compile be/forms/docx_reader.py be/forms/catalog.py be/forms/build_catalog.py be/forms/documents.py be/forms/detect.py be/forms/answer.py be/api/forms.py be/api/main.py be/agent/nodes.py be/tests/test_phase8.py be/tests/test_forms.py be/tests/test_api.py
$env:PYTHONPATH = 'be;be/tests'
venv\Scripts\python.exe -B -m unittest test_phase8 test_forms test_agent test_api
```

- Compile: qua. 38 test: qua (13 Pha 8 + 7 biểu mẫu cũ + 16 agent + 2 API).
- Mỗi raw DOCX được kiểm hash, nội dung text nguồn trong body, catalog tái lập và định danh duy nhất.
- Kiểm bảng gộp và thứ tự đoạn/bảng; hợp đồng có đủ 11 Điều và người làm chứng.
- 139 câu luật cũ không bị bắt nhầm sang biểu mẫu. Đây là hồi quy đã xem, không phải held-out độc lập.
- Kiểm ID lạ, đường dẫn vượt thư mục, file thiếu/đổi hash, tắt công tắc và file tải đúng bytes.
- npm run build: qua. npm run lint: exit 0, còn warning cũ ngoài phạm vi.
- Lint riêng FormDocument.jsx, FormChecklist.jsx, AgentPanel.jsx: không có warning.
- UI Chrome headless, profile tạm: 1440×1000 và 390×844; đã kiểm bằng ảnh chụp.
- UI hợp đồng có đủ 11 tiêu đề Điều và bảng; dialog căn giữa, nút đóng hoạt động, sao chép thành công.
- Tải từ UI thành công; SHA256 khớp file gốc, không phải DOCX được tạo lại.
- UI mẫu vay vốn có 3.504 ký tự, cảnh báo text-only, không có nút Word.

Smoke API thật (không yêu cầu LLM sinh câu trả lời):

| Câu | HTTP/status | Nội dung | Thời gian quan sát |
|---|---|---|---|
| Hợp đồng giúp việc | 200/form_document | 6.963 ký tự từ raw, có Word | 26,67 s, gồm khởi tạo model |
| Mẫu 1 NĐ 104/2022 | 200/form_document | 3.504 ký tự text nguồn, không Word | 0,78 s sau khởi tạo |
| Đơn xin nghỉ việc | 200/form_not_found | Báo không có mẫu | 0,69 s sau khởi tạo |

Đây là quan sát đơn lẻ, không phải cam kết P50/P95. Chưa đánh giá độ chính xác tìm kiếm trên bộ mới độc lập.
Không chạy eval LLM trả phí hoặc thử điền dữ kiện cá nhân.
Test cũ có ResourceWarning mở file chưa đóng; không sửa ngoài phạm vi.

## Bảo toàn index

Checksum gồm ID, vector và payload; ghi nhận trước và kiểm lại sau triển khai:

| Collection | Điểm | SHA256 |
|---|---:|---|
| legal_forms | 198 | 7059fe4d4213a2d8b7467382a6f63e631d29c91c6e4c92b35637a385f3ba4a5d |
| legal_chunks | 13.196 | 46dc7fb2bd06f6cbc42b8b869373c5aa70f42fdcb9cae975c271da779d0dc2e7 |

## Tắt và hoàn tác

- Đặt FORMS_PHASE8=0 trong be/.env rồi khởi động lại backend: nhận diện/câu trả lời mới trở về nhánh cũ.
- Tắt Pha 8 cũng vô hiệu API xem/tải mới; bản hội thoại Pha 8 đã lưu có thể báo chức năng chưa bật khi mở lại.
- FORMS_ENABLED=0 tắt toàn bộ nhánh biểu mẫu như trước.
- Snapshot file trước sửa và danh sách file mới được giữ trong before.zip ở thư mục tạm của lượt triển khai.
- Khi hoàn tác code, đối chiếu snapshot/diff, chỉ gỡ phần Pha 8; không reset toàn repo hay xóa DATA/word.
- Không cần khôi phục index vì chưa có thao tác ghi index.

## Giới hạn còn lại

- Bản đọc HTML không phải bản render Word/PDF giống từng trang; ảnh/hộp chữ đặc biệt cần xem Word.
- Nguồn text fragment vẫn giữ cảnh báo; không chứng nhận toàn văn khi nguồn chỉ có mảnh.
- Hướng dẫn điền được giữ từ nguồn; Pha 8 không suy diễn hướng dẫn còn thiếu.
- Các nhu cầu chưa có tên/alias rõ vẫn dùng retrieval/reranker cũ và có thể chậm hoặc phải chọn lại.
- Chưa có DOCX đối chiếu cho mọi mẫu trong Qdrant, đặc biệt mẫu vay vốn 104/2022.
- Chưa tạo đơn xin nghỉ việc hoặc tách thêm mẫu từ nghị định nguyên khối.
- DATA/word đang là dữ liệu chưa được Git theo dõi; cần đóng gói cùng catalog khi chuyển máy.
- Không thay đổi rules, adapter LLM, ingestion luật hoặc dữ liệu pháp lý gốc.

## Cập nhật và đóng Pha 8 (24/10/2026)

### Bổ sung sau bản 23/10
| Thay đổi | Nội dung | Commit |
|---|---|---|
| Sửa tên mẫu | Bộ tách tên nhận "QUYẾT ĐỊNH Về việc …", tên xuống dòng, tên trong ô tiêu đề, cột tab của DOCX: 65 tên trong `legal_forms`, 17 tên trong catalog; mẫu không có tên 10 → 1 | `6f35ace` |
| Trợ lý mẫu (phương án A) | `be/forms/guide.py`: mẫu khớp rõ thì mở luôn (không rerank); câu trả lời có "Gửi tới", thông tin cần chuẩn bị (ô "Nhãn: ......" hoặc mục đánh số), ghi chú của mẫu, mẫu liên quan, lưu ý chủ đề ngoài dữ liệu; câu nhờ soạn hộ bị từ chối nhưng vẫn kèm mẫu | `95c4b1e` |
| Mẫu bổ sung | 1 mẫu chính thức (Đơn khởi kiện, Mẫu 23-DS, NQ 01/2017/NQ-HĐTP) + 9 mẫu tham khảo LuatVietnam; sổ nguồn `DATA/legal_forms/extra/sources.json`; nhãn "mẫu tham khảo của bên thứ ba" ở mọi câu trả lời và bản đọc; catalog 72 file Word; `legal_forms` 208 điểm | `7974673` |
| Đóng pha | Danh sách gợi ý nêu tên mẫu + văn bản và đặt cảnh báo cắt mảnh ở đầu khi có mẫu cắt mảnh (điều kiện 3); trợ lý mẫu đặt cảnh báo cắt mảnh ở đầu; bộ chấm `eval/run_forms.py` nhận các kiểu trả lời của Pha 8 | commit đóng pha |

### Đo nghiệm thu (24/10, `FORMS_ENABLED=1`, `QU_ENABLED=1`, `HYBRID_ENABLED=0`)
Dấu vân tay khớp, model thật `gpt-5.6-sol`. File: `be/eval/results/p8close_*.json`.

| Bộ | Loại | Đúng loại | Đúng mẫu | Validator | Kiểm tra riêng |
|---|---|---|---|---|---|
| `golden_forms.json` (12) | in-sample (Phần I) | 12/12 | 8/8 | 12/12 | ghi chú nguyên văn 3/3; nêu văn bản 1/1; không hướng dẫn 1/1; từ chối kèm riêng tư 1/1; GF07 mở Word đầy đủ nên không còn cảnh báo cắt mảnh (1/1) |
| `golden_forms_heldout.json` (8) | held-out (Phần I) | 8/8 | 5/5 | 8/8 | cảnh báo cắt mảnh ở đầu 1/1 (HF06 — sửa sau khi đã xem, xem dưới) |
| `golden_forms_phase8.json` (12) | dev Pha 8 (đã xem) | 12/12 | 9/9 | 12/12 | nội dung trợ lý mẫu 2/2; nhãn mẫu tham khảo 3/3; câu luật không rẽ sang biểu mẫu 1/1 |

Câu hỏi luật cũ bị bắt nhầm sang biểu mẫu: 0/139. Test offline: 160/160. API xem/tải 9 mẫu bổ sung: 9/9 HTTP 200, SHA256 khớp.

### Cách chấm thay đổi (ghi rõ để không hiểu nhầm)
- Kỳ vọng trong `golden_forms*.json` **không sửa**. Bộ chấm chấp nhận kiểu trả lời mới cho cùng ý định: nhu cầu rõ → mở mẫu (`document`) thay vì liệt kê; mẫu có số → bản đọc; số mẫu trùng → danh sách có nút (`candidates`); không có mẫu → `form_not_found` (không chạy tra luật).
- "Cảnh báo cắt mảnh ở đầu" chỉ được đòi khi mẫu hiển thị thật sự là bản cắt mảnh; khi Pha 8 mở file Word gốc đã đối chiếu (GF07), cảnh báo đó sẽ sai nên kiểm "không nói toàn bộ" thay thế.
- **HF06 (held-out)** trượt ở lượt đầu (danh sách thiếu cảnh báo cắt mảnh) và đạt sau khi sửa theo điều kiện 3 đã duyệt; vì sửa sau khi xem, HF06 không còn là held-out độc lập. HF02 cũng đã bị xem từ 23/10.

### Giới hạn còn lại khi đóng pha
Xem `docs/han_che.md` mục 6: chưa có mẫu hòa giải tranh chấp lao động, hợp đồng thử việc riêng; mẫu tham khảo chưa đối chiếu pháp lý; danh sách ô lấy nguyên văn nhãn nên có nhiễu; ngưỡng tự mở (khớp tên ≥ 0,8, hơn mẫu thứ hai ≥ 0,2) chọn trên ít câu; `FORMS_ENABLED` mặc định trong code vẫn 0 (bật qua `.env`).
