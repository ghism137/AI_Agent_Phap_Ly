# FORM-MAP: Phần I (hỗ trợ biểu mẫu) — APPROVED

Trạng thái: **APPROVED** — người duyệt: chủ dự án, ngày 2026-10-21 (`docs/approvals.md`, mục FM1), đồng ý cả 7 điểm ở mục 7
kèm các điều kiện ở mục 8. Đề xuất ban đầu viết 2026-10-21 trên nhánh `post-final`. Dữ liệu: `DATA/legal_forms`
(commit `e71c0c8`). Số liệu dưới đây đo bằng bản chạy thử ngoại tuyến trên `v1/form_chunks.jsonl` (không LLM).

## 1. Phạm vi chức năng (đã thống nhất với chủ dự án)
Làm: (1) tìm đúng mẫu theo nhu cầu; (2) liệt kê các mục cần điền, chép nguyên văn; (3) hướng dẫn từng ô bằng chính ghi
chú của mẫu (ghép ký hiệu "(n)" bằng code); (4) nối mẫu với điều luật liên quan (dòng "Căn cứ …" + collection luật);
(5) xử lý số mẫu trùng giữa văn bản, mẫu bị cắt mảnh, mẫu trùng nội dung.
**Không làm:** sinh văn bản đã điền / file Word; kết luận mẫu còn hiệu lực; nhận và lưu thông tin cá nhân vào mẫu.

## 2. Dữ liệu
| Mục | Số lượng |
|---|---|
| Đoạn biểu mẫu (`form_chunks.jsonl`) | 212 đoạn, 185 mẫu logic (`provision_id`), 15 văn bản |
| Đoạn phụ lục (`annex_chunks.jsonl`) | 131 đoạn, 21 văn bản (23 phụ lục `NEEDS_REVIEW`) |
| Mẫu bị cắt mảnh (`is_fragment`) | 35 |
| Nhóm trùng nội dung (`v1.1/duplicate_content_groups.jsonl`) | 37 |
| Metadata hiệu lực (`v1.1/metadata_overlay.jsonl`) | toàn bộ `PENDING_REVIEW`, `generation_ready=false`, `TEXT_ONLY` |

Kết quả bản chạy thử (bộ tách bằng code):
| Trích được | Kết quả |
|---|---|
| Số mẫu (`form_no`) từ dòng đầu "Mẫu số 09/PLIII" | 211/212 (thiếu 1: phiếu không ghi "Mẫu số") |
| Tên mẫu (dòng chữ in hoa sau tiêu đề, hoặc phần sau "Mẫu số 01.") | 157/212 |
| Mục cần điền ("Phần I", "1.", "a)" đầu dòng) | 108/212 mẫu |
| Mẫu có ghi chú (sau "Ghi chú:" hoặc dòng "(n) …" sau phần chữ ký) | 111/212 |
| Ghi chú đánh số ghép được với ký hiệu "(n)" trong thân mẫu | 219/321 |

Số mẫu **dùng chung giữa nhiều văn bản** (01, 02, 01/PLI, 07/PLI…): khóa phải là (văn bản, số mẫu), không chỉ số mẫu.

## 3. Đề xuất lưu trữ (collection RIÊNG `legal_forms`)
- Không đụng `legal_chunks` (13.196 điểm). Trước khi index: sao lưu, ghi checksum vector luật; sau mỗi bước kiểm lại.
- Mỗi đoạn biểu mẫu = một điểm, ID ổn định từ `chunk_id` (index lặp lại không nhân đôi). Vector BGE-M3 của
  "Mẫu số X — tên mẫu — văn bản — các mục cần điền" (không nhúng nguyên mẫu dài: trung vị 2.115 ký tự).
- Payload (đề xuất):

| Trường | Lấy từ | Ghi chú |
|---|---|---|
| `form_key` | `doc_number` + `form_no` | khóa tra cứu, ví dụ `145/2020/NĐ-CP#09/PLIII` |
| `form_no` | dòng đầu "Mẫu số …" | **không** nhét vào trường `article` |
| `title` | dòng in hoa / sau "Mẫu số 01." | thiếu → "Mẫu số X kèm theo <văn bản>" |
| `doc_number`, `doc_type` | nguyên bản | |
| `content` | nguyên bản (bytes giữ nguyên) | dùng để trích nguyên văn |
| `sections` | dòng mục đầu dòng | danh sách, chép nguyên văn |
| `notes` | {"1": "...", "chung": "..."} | ghi chú của mẫu, nguyên văn |
| `markers` | {"1": "dòng chứa (1)"} | chỗ trống tương ứng |
| `is_fragment` | nguyên bản | true → luôn kèm cảnh báo "mẫu trong dữ liệu không đầy đủ" |
| `content_hash`, `dup_group` | nguyên bản + v1.1 | trả lời gộp mẫu trùng, liệt kê mọi nguồn |
| `source_refs`, `provision_id`, `chunk_id` | nguyên bản | nguồn và truy vết |
| `legal_metadata_status` | v1.1 | luôn `PENDING_REVIEW` → không kết luận hiệu lực |

- Sửa trước: `ingestion/indexer.py` ghi **một** file đệm `embeddings_output/embeddings.npy` cho mọi dữ liệu → index biểu
  mẫu sẽ ghi đè bản đệm vector luật, và nếu số đoạn tình cờ trùng thì dùng nhầm vector. Đổi: mỗi bộ dữ liệu một file đệm,
  kèm checksum nội dung; test bằng thư mục tạm.

## 4. Trả lời (agent)
- Nhận câu hỏi về biểu mẫu **bằng code**: có "mẫu số", "biểu mẫu", "tờ khai", "giấy đề nghị", "văn bản đề nghị", "phiếu",
  "hồ sơ … gồm"… → node `form_lookup` (bước trong đồ thị); còn lại đi đường luật như cũ.
- Loại câu hỏi và nội dung trả lời (mọi câu chữ hướng dẫn trích nguyên văn từ mẫu; code ghép, không LLM viết lại):

| Hỏi | Trả lời |
|---|---|
| "Tôi cần mẫu nào để …?" | Tối đa 3 mẫu phù hợp: số mẫu, tên, văn bản, nguồn; mẫu trùng nội dung gộp một dòng |
| "Mẫu số 01 gồm những gì?" (một văn bản) | Danh sách mục cần điền + ghi chú chung |
| "Mẫu số 01" có ở nhiều văn bản | Liệt kê các văn bản có mẫu đó, hỏi lại muốn mẫu của văn bản nào |
| "Ô (3) ghi gì?" | Ghi chú (3) nguyên văn + dòng chứa ô (3); không có → "mẫu không có hướng dẫn cho ô này" |
| Mẫu bị cắt mảnh | Phần có được + "mẫu trong dữ liệu không đầy đủ, xem bản gốc tại <nguồn>" |

- Luôn kèm: "Mẫu chỉ để tham khảo; hiệu lực của mẫu chưa được kiểm tra pháp lý; tải mẫu gốc từ nguồn chính thức."
- Validator mở rộng: mọi đoạn đặt trong dấu trích dẫn của phần biểu mẫu phải là chuỗi con của `content` của mẫu được nêu.

## 5. Đo
- `golden_forms.json` (~12 câu) và `golden_forms_heldout.json` (~8 câu) tạo **trước khi chạy**, câu hỏi do tôi viết từ
  danh mục mẫu (không chép tiêu đề nguyên văn vào câu hỏi). Chỉ số: đúng mẫu trong top 3; trích ghi chú đúng nguyên văn;
  hỏi lại khi số mẫu trùng; không bịa ô không có ghi chú.
- Chạy lại tập con tra cứu luật (golden lookup) để chứng minh truy xuất luật không đổi.

## 6. Ví dụ đầu ra của bản chạy thử (dữ liệu thật)
```
== Mẫu số 09/PLIII — BÁO CÁO TÌNH HÌNH HOẠT ĐỘNG CHO THUÊ LẠI LAO ĐỘNG   (Nghị định 145/2020/NĐ-CP)
CÁC MỤC CẦN ĐIỀN:
  - 1. Tình hình sử dụng lao động của doanh nghiệp cho thuê lại
  - 2. Tình hình hoạt động cho thuê lại lao động
HƯỚNG DẪN TỪNG Ô:
  (1) «TÊN DOANH NGHIỆP (1)»                 → Tên doanh nghiệp thực hiện báo cáo.
  (2) «Loại hình chủ sở hữu: (2) …»          → Đánh dấu X vào ô tương ứng với loại hình chủ sở hữu của doanh nghiệp thực hiện báo cáo.
  (5) «Công việc cho thuê lại (5)»           → Liệt kê công việc cho thuê lại lao động.
  (8) «ĐẠI DIỆN CỦA DOANH NGHIỆP (8)»        → Chức danh người đại diện theo pháp luật của doanh nghiệp theo giấy chứng nhận đăng ký doanh nghiệp.
```
Chưa tốt: Mẫu 01 Thông tư 09/2020 có ghi chú "(1)" nhưng thân mẫu không có ký hiệu tương ứng → hiện như ghi chú chung;
Nghị định 219/2025 dùng chỉ số trên dính chữ ("động10/Type") → không ghép được, trả "mẫu không có hướng dẫn cho ô này";
55 mẫu chưa lấy được tên → dùng tên dự phòng.

## 7. Cần chủ dự án quyết (đánh dấu ĐỒNG Ý / KHÁC)
1. Phạm vi mục 1 (chỉ tra cứu + hướng dẫn, không sinh văn bản).
2. Chỉ index 212 đoạn **biểu mẫu**; 131 đoạn **phụ lục** để sau (23 đoạn còn `NEEDS_REVIEW`).
3. Mẫu bị cắt mảnh: **index kèm cảnh báo** (thay vì bỏ).
4. Mẫu trùng nội dung: giữ mọi đoạn, **gộp khi trả lời** theo `content_hash`, liệt kê mọi nguồn.
5. Payload mục 3 và khóa `form_key` = văn bản + số mẫu.
6. Nhận câu hỏi biểu mẫu bằng từ khóa (mục 4); câu không có từ khóa đi đường luật như cũ.
7. Bộ đo mục 5 (~12 + ~8 câu, tạo trước khi chạy).

## 8. Điều kiện khi duyệt (chủ dự án, 2026-10-21)
1. Không sinh văn bản. Yêu cầu "điền giúp tôi" bị từ chối; có cảnh báo không nhập thông tin cá nhân.
2. Chỉ index 212 biểu mẫu. Hỏi về phụ lục thì nói chưa hỗ trợ.
3. Mẫu bị cắt mảnh: index kèm cảnh báo ở ĐẦU câu trả lời; không được nói "đây là toàn bộ các mục".
4. Mẫu trùng: gộp CHỈ khi văn bản sau chuẩn hóa giống hệt (so bằng hash); gần giống thì liệt kê riêng kèm tên văn bản.
5. Collection riêng `legal_forms`; khóa = văn bản + (phụ lục nếu có) + số mẫu. Trùng khóa lúc index thì DỪNG và báo.
6. Nhận câu hỏi biểu mẫu bằng từ khóa; `form_not_misused`: 0 câu luật bị chuyển nhầm trên cả 8 bộ golden cũ (đo offline,
   không gọi LLM, liệt kê câu bị chuyển nhầm nếu có). Có từ khóa mà không tìm thấy mẫu: quay về đường luật, nói rõ không
   tìm thấy mẫu.
7. `golden_forms.json` (12) + `golden_forms_heldout.json` (8) tạo TRƯỚC khi chạy, căn cứ nguyên văn từ chính mẫu, có ca bẫy
   (mẫu không tồn tại, số mẫu trùng giữa văn bản, mẫu cắt mảnh, mẫu không có hướng dẫn, yêu cầu điền hộ). Held-out chỉ để đo.
- Ghép ô ↔ ghi chú theo quy tắc chặt (mục 0a): chỉ khi "(n)" xuất hiện đúng một lần ở thân mẫu và đúng một ghi chú; còn lại
  vào ghi chú chung. Kiểm tra 15 mẫu: `docs/form_samples_check.md`.
