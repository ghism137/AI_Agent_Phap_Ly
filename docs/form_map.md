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

## 9. Quyết định A + B2 (chủ dự án, 2026-10-21)

**A — 14 đoạn "mục lục danh sách mẫu" bị loại khỏi `legal_forms`** (vẫn giữ nguyên trong dữ liệu nguồn): mỗi đoạn mang nhãn "Mẫu số N" nhưng chỉ là một mảnh danh sách tên mẫu, trùng khóa với mẫu thật bên dưới. Danh sách trong code: `be/forms/index.py` `EXCLUDED`; test `tests/test_forms.py`. Toàn văn viết trên một dòng, ⏎ = xuống dòng trong nguồn, không cắt bớt.

### 9.1. 146/2018/NĐ-CP#1 — loại `cfe4c611-9fb1-528b-9981-b9790f59be81`
Đoạn bị loại (225 ký tự, `doc:146/2018/NĐ-CP:form/item:2`):
```text
Mẫu số 1 ⏎ đóng, hỗ trợ đóng bảo hiểm y tế ⏎ Mẫu số 2 Danh sách đối tượng tham gia bảo hiểm y tế ⏎ Mẫu số 3 Danh sách thành viên hộ gia đình tham gia bảo hiểm y tế ⏎ Giấy tiếp nhận hồ sơ và hẹn trả kết quả cấp, cấp lại và đổi thẻ bảo
```
Mẫu thật mà nó trùng (1299 ký tự, 1 đoạn, `doc:146/2018/NĐ-CP:form/item:5`):
```text
Mẫu số 1 ⏎ BHXH........................ CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ Độc lập - Tự do - Hạnh phúc ⏎ BẢNG TỔNG HỢP ⏎ ĐỐI TƯỢNG VÀ KINH PHÍ DO NGÂN SÁCH NHÀ NƯỚC ĐÓNG, ⏎ HỖ TRỢ ĐÓNG BẢO HIỂM Y TẾ ⏎ Năm 20... ⏎ (Đơn vị tính: Thẻ; Đồng) ⏎ Số tiền Số Số tiền Số tiền ⏎ Số tiền cơ ⏎ đóng tiền ngân cơ quan ⏎ Đối tượng tham gia bảo Số thẻ quan tài ⏎ BHYT do sách tài ⏎ Số hiểm y tế (BHYT) được BHYT chính, lao tính theo người nhà chính, ⏎ TT ngân sách nhà nước đã phát động còn ⏎ mức tham nước lao động ⏎ đóng, hỗ trợ hành phải ⏎ đóng quy gia đóng, đã ⏎ chuyển định đóng hỗ trợ chuyển ⏎ A B 1 2 3 4=2-3 5 6=4-5 ⏎ Tổng số ⏎ 1 Trẻ em dưới 6 tuổi ⏎ 2 Người thuộc hộ gia đình ⏎ nghèo ⏎ 3 Người thuộc hộ gia đình ⏎ cận nghèo ⏎ - Đối tượng được NSNN ⏎ hỗ trợ 100% mức đóng ⏎ - Đối tượng được NSNN ⏎ hỗ trợ ...% mức đóng ⏎ 4 Học sinh, sinh viên ⏎ 5 Người thuộc hộ gia đình ⏎ làm nông nghiệp, lâm ⏎ nghiệp, ngư nghiệp và ⏎ diêm nghiệp có mức ⏎ sống trung bình ⏎ 6 ............ ⏎ ... ngày.... tháng.... năm 20... ⏎ NGƯỜI LẬP BIỂU PHỤ TRÁCH KẾ TOÁN GIÁM ĐỐC ⏎ (Ký, ghi rõ họ và tên) (Ký, ghi rõ họ và tên) (Ký, ghi rõ họ, tên và đóng dấu) ⏎ Ghi chú: Trường hợp cá nhân, tổ chức trong hoặc ngoài nước hỗ trợ thêm mức đóng cho người ⏎ tham gia được NSNN hỗ trợ một phần mức đóng BHYT, thì phần kinh phí hỗ trợ của cá nhân, tổ ⏎ chức được tổng hợp vào cột 3 "Số tiền do người tham gia BHYT đóng".
```

### 9.2. 146/2018/NĐ-CP#4 — loại `354a65ba-86a9-5f96-b2a2-95d1d2f3faa9`
Đoạn bị loại (218 ký tự, `doc:146/2018/NĐ-CP:form/item:3`):
```text
Mẫu số 4 ⏎ hiểm y tế ⏎ Mẫu số 5 Giấy hẹn khám lại ⏎ Mẫu số 6 Giấy chuyển tuyến khám bệnh, chữa bệnh bảo hiểm y tế ⏎ Mẫu số 7 Hợp đồng khám bệnh, chữa bệnh bảo hiểm y tế ⏎ Danh sách người tham gia bảo hiểm y tế đăng ký khám bệnh,
```
Mẫu thật mà nó trùng (4805 ký tự, 2 đoạn, `doc:146/2018/NĐ-CP:form/item:8`):
```text
Mẫu số 4 ⏎ BẢO HIỂM XÃ HỘI TỈNH..... CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ PHÒNG..../BHXH HUYỆN.... Độc lập - Tự do - Hạnh phúc ⏎ Số:...../TNHS ........., ngày...... tháng...... năm.... ⏎ GIẤY TIẾP NHẬN HỒ SƠ VÀ HẸN TRẢ KẾT QUẢ CẤP, CẤP LẠI ⏎ VÀ ĐỔI THẺ BẢO HIỂM Y TẾ ⏎ Người nộp hồ sơ:......................................................................................................... ⏎ Tên đơn vị (nếu là đại diện cho đơn vị nộp hồ sơ):....................... Mã đơn vị:........... ⏎ Họ và tên người tham gia bảo hiểm y tế:.................................................................... ⏎ Mã thẻ bảo hiểm y tế:.................................................................................................. ⏎ Nơi đăng ký khám bệnh, chữa bệnh bảo hiểm y tế ban đầu:...................................... ⏎ Địa chỉ:........................................................................................................................ ⏎ Số điện thoại liên hệ:................................................................................................... ⏎ Email (nếu có)............................................................................................................. ⏎ Nội dung yêu cầu giải quyết:...................................................................................... ⏎ 1. Thành phần hồ sơ nộp gồm: ⏎ TT Tên giấy tờ Số lượng Ghi chú ⏎ 2. Thời hạn giải quyết hồ sơ theo quy định:...................... ngày ⏎ 3. Thời gian nhận hồ sơ: ngày......... tháng.......... năm............... ⏎ 4. Thời gian trả kết quả giải quyết hồ sơ: ngày............. tháng................ năm............ ⏎ 5. Đăng ký nhận kết quả tại: ⏎ - Bộ phận tiếp nhận hồ sơ và trả kết quả □ ⏎ - Qua dịch vụ bưu chính □ ⏎ Địa chỉ nhận kết quả:.................................................................................................. ⏎ 6. Đối với kết quả là tiền giải quyết chế độ, đề nghị nhận tại: ⏎ - Cơ quan BHXH □ ⏎ - Nhận qua tài khoản □ ⏎ Số tài khoản:.................................................. Ngân hàng........................................... ⏎ Tên chủ tài khoản:....................................................................................................... ⏎ NGƯỜI NỘP HỒ SƠ NGƯỜI TIẾP NHẬN HỒ SƠ ⏎ Đã nhận kết quả giải quyết vào ngày........ tháng....... năm........... ⏎ NGƯỜI NHẬN ⏎ (Ký và ghi rõ họ tên) ⏎ Hướng dẫn: ⏎ 1. Giấy tiếp nhận hồ sơ và hẹn trả kết quả được lập thành 02 liên, một liên giao cho cá nhân, ⏎ tổ chức nộp hồ sơ, một liên chuyển cùng hồ sơ cho Bộ phận nghiệp vụ sau đó lưu tại Bộ phận ⏎ tiếp nhận và trả kết quả. ⏎ 2. Giấy tiếp nhận hồ sơ và hẹn trả kết quả được lập cho từng loại hồ sơ theo từng thủ tục ⏎ hành chính (ví dụ: một đơn vị nộp 3 loại hồ sơ khác nhau thì sẽ có 3 giấy tiếp nhận hồ sơ và hẹn ⏎ trả kết quả). ⏎ 3. Tại phần nội dung yêu cầu giải quyết: Ghi tóm tắt yêu cầu giải quyết thủ tục hành chính. ⏎ Một số trường hợp cần lưu ý: ⏎ a) Trường hợp cá nhân yêu cầu cấp lại, gộp, đổi, điều chỉnh thông tin đã ghi trên thẻ bảo ⏎ hiểm y tế: viên chức Bộ phận tiếp nhận hồ sơ và trả kết quả ghi đầy đủ nội dung mà cá nhân yêu ⏎ cầu giải quyết; đồng thời ghi mã thẻ bảo hiểm y tế cũ để sử dụng Phiếu hẹn thay thế thẻ bảo ⏎ hiểm y tế khi đi khám bệnh, chữa bệnh; ⏎ b) Trường hợp đơn vị yêu cầu cấp lại, gộp, đổi, điều chỉnh thông tin đã ghi trên thẻ bảo ⏎ hiểm y tế: viên chức Bộ phận tiếp nhận hồ sơ và trả kết quả kiểm tra tính đầy đủ, hợp lệ của hồ ⏎ sơ kèm theo Tờ khai cung cấp và thay đổi thông tin người tham gia bảo hiểm y tế. ⏎ c) Trường hợp người tham gia bảo hiểm y tế đề nghị cấp Giấy chứng nhận không cùng chi ⏎ trả trong năm có thời gian tham gia bảo hiểm y tế ở nhiều nơi khác nhau ghi cụ thể tên đơn vị ⏎ tham gia bảo hiểm y tế, bảo hiểm xã hội tỉnh/thành phố nơi đã đóng bảo hiểm y tế. ⏎ 4. Cá nhân đăng ký nhận kết quả trực tiếp tại cơ quan bảo hiểm xã hội, khi đến nhận kết quả ⏎ là tiền giải quyết chế độ bảo hiểm y tế, viên chức bộ phận tiếp nhận hồ sơ và trả kết quả hướng ⏎ dẫn cá nhân như sau: ⏎ a) Người hưởng chế độ trực tiếp nhận: cung cấp giấy hẹn và chứng minh nhân dân. ⏎ b) Người khác nhận thay: ⏎ Mẫu số 4 ⏎ - Nếu là thân nhân của người hưởng chế độ: cung cấp giấy hẹn, chứng minh nhân dân, giấy ⏎ tờ chứng minh là thân nhân của người hưởng bảo hiểm y tế (bản sao sổ hộ khẩu hoặc giấy khai ⏎ sinh hoặc giấy chứng sinh hoặc giấy đăng ký kết hôn...) ⏎ - Nếu là người giám hộ: cung cấp giấy hẹn, chứng minh nhân dân, giấy tờ chứng minh là ⏎ giám hộ đương nhiên của người hưởng bảo hiểm y tế (bản sao sổ hộ khẩu hoặc giấy khai sinh ⏎ hoặc giấy chứng sinh hoặc giấy đăng ký kết hôn...). Trong trường hợp không có người giám hộ ⏎ đương nhiên theo quy định của pháp luật thì cung cấp giấy hẹn, chứng minh nhân dân, quyết ⏎ định công nhận việc giám hộ của cấp có thẩm quyền. ⏎ - Nếu không phải là thân nhân hoặc người giám hộ nêu trên: cung cấp giấy hẹn, chứng minh ⏎ nhân dân, giấy ủy quyền theo quy định của pháp luật hiện hành./.
```

### 9.3. 146/2018/NĐ-CP#8 — loại `ff5375f1-2392-5b9e-8428-eeb709a05497`
Đoạn bị loại (26 ký tự, `doc:146/2018/NĐ-CP:form/item:4`):
```text
Mẫu số 8 ⏎ chữa bệnh ban đầu
```
Mẫu thật mà nó trùng (453 ký tự, 1 đoạn, `doc:146/2018/NĐ-CP:form/item:12`):
```text
Mẫu số 8 ⏎ BẢO HIỂM XÃ HỘI VIỆT NAM ⏎ BẢO HIỂM XÃ HỘI tỉnh/huyện... ⏎ DANH SÁCH NGƯỜI THAM GIA BẢO HIỂM Y TẾ ĐĂNG KÝ ⏎ KHÁM BỆNH, CHỮA BỆNH BAN ĐẦU TẠI.... (Tên cơ sở khám chữa bệnh) ⏎ Tuổi Địa Mã thẻ ⏎ STT Họ và tên Ghi chú ⏎ chỉ BHYT Nam Nữ ⏎ 1 ⏎ 2 ⏎ 3 ⏎ 4 ⏎ 5 ⏎ 6 ⏎ ... ⏎ Ngày............ tháng......... năm........ ⏎ (Ký, họ và tên, đóng dấu) ⏎ Ghi chú: Danh sách theo mẫu này được chuyển đến cơ sở khám bệnh, chữa bệnh bằng file ⏎ điện tử hoặc bản có ký tên đóng dấu của cơ quan BHXH.
```

### 9.4. 374/2025/NĐ-CP#05 — loại `3c25c781-c6f0-5071-9f5f-a62f4f721d77`
Đoạn bị loại (77 ký tự, `doc:374/2025/NĐ-CP:form/item:2`):
```text
Mẫu số 05 ⏎ nghề ⏎ Thông báo về việc không được hỗ trợ đào tạo, nâng cao trình độ
```
Mẫu thật mà nó trùng (2754 ký tự, 1 đoạn, `doc:374/2025/NĐ-CP:form/item:17`):
```text
Mẫu số 05 ⏎ ỦY BAN NHÂN DÂN TỈNH/TP … CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ SỞ NỘI VỤ … Độc lập - Tự do - Hạnh phúc ⏎ _____________ _______________________________________ ⏎ Số: … …, ngày … tháng … năm … ⏎ QUYẾT ĐỊNH ⏎ Về việc hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề ⏎ ______________ ⏎ GIÁM ĐỐC SỞ NỘI VỤ TỈNH/THÀNH PHỐ … ⏎ Căn cứ Luật Việc làm ngày 16 tháng 6 năm 2025; ⏎ Căn cứ Nghị định số … / … /NĐ-CP ngày … / … / … của Chính phủ quy định ⏎ chi tiết một số điều của Luật Việc làm về bảo hiểm thất nghiệp; ⏎ Căn cứ ..................................................................................... (văn bản quy định ⏎ chức năng, nhiệm vụ, quyền hạn và cơ cấu tổ chức của Sở Nội vụ); ⏎ Căn cứ Quyết định số ............................ ngày … / … / … của Giám đốc Sở Nội ⏎ vụ về việc hưởng trợ cấp thất nghiệp (nếu có); ⏎ Căn cứ Đề nghị hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề của ông/bà ⏎ ............................................................... ; ⏎ Theo đề nghị của Giám đốc Tổ chức Dịch vụ việc làm công ............................. ⏎ QUYẾT ĐỊNH: ⏎ Điều 1. Hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề ........................ đối với: ⏎ Ông/bà .............................................................................. Sinh ngày … / … / … ⏎ Số định danh cá nhân: ...................................................... Ngày cấp: … / … / … ⏎ Số tháng được hỗ trợ: … tháng. ⏎ Thời gian dự kiến đào tạo: Từ ngày … / … / … đến ngày … / … / … ⏎ Thời gian người lao động được hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề: ⏎ từ ngày … / … / … đến ngày … / … / … ⏎ Mức hỗ trợ học phí: ............................ đồng/tháng ⏎ (Bằng chữ ........................................................................................................... ) ⏎ Tại (tên, địa chỉ cơ sở đào tạo nghề nghiệp): ...................................................... ⏎ ............................................................................................................................. ⏎ Mức hỗ trợ tiền ăn: 50.000 đồng/người/ngày thực học ⏎ Nhận hỗ trợ tiền ăn qua tài khoản ngân hàng: ⏎ - Tên chủ tài khoản: ............................................Số tài khoản: .......................... ⏎ - Tại ngân hàng: .................................................................................................. ⏎ Trường hợp không có tài khoản, nhận tiền mặt tại BHXH cấp cơ sở: ............... ⏎ Điều 2. Quyết định này có hiệu lực kể từ ngày ký. ⏎ Điều 3. Giám đốc Bảo hiểm xã hội tỉnh/thành phố …………………, Giám đốc ⏎ Tổ chức Dịch vụ việc làm công …………………, Thủ trưởng (tên cơ sở đào tạo ⏎ nghề nghiệp) ………………… và ông/bà có tên trên chịu trách nhiệm thi hành ⏎ Quyết định này. ⏎ Nơi nhận: GIÁM ĐỐC ⏎ - Như Điều 3; (Ký, đóng dấu và ghi rõ họ tên) ⏎ - Lưu: VT, … ⏎ Ghi chú: Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.
```

### 9.5. 374/2025/NĐ-CP#06 — loại `fd723365-1214-5378-a678-d2633b3c7335`
Đoạn bị loại (104 ký tự, `doc:374/2025/NĐ-CP:form/item:3`):
```text
Mẫu số 06 ⏎ kỹ năng nghề/trợ cấp thất nghiệp ⏎ Đề nghị không hưởng hỗ trợ đào tạo, nâng cao trình độ kỹ năng
```
Mẫu thật mà nó trùng (1555 ký tự, 1 đoạn, `doc:374/2025/NĐ-CP:form/item:18`):
```text
Mẫu số 06 ⏎ SỞ NỘI VỤ CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ TỈNH/THÀNH PHỐ … Độc lập - Tự do - Hạnh phúc ⏎ TỔ CHỨC DỊCH VỤ VIỆC LÀM CÔNG … ______________________________________ ⏎ _____________ …, ngày … tháng … năm … ⏎ Số: … ⏎ THÔNG BÁO ⏎ Về việc không được hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề/ ⏎ trợ cấp thất nghiệp ⏎ ____________ ⏎ Kính gửi: Ông/bà………….. ⏎ Số định danh cá nhân: ................................................... Ngày cấp … / … / … ⏎ Nơi thường trú: ................................................................................................ ⏎ Nơi ở hiện nay: ................................................................................................ ⏎ Ngày … / … / …, Tổ chức Dịch vụ việc làm công …………… nhận được ⏎ hồ sơ đề nghị hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề/trợ cấp thất nghiệp ⏎ của ông/bà. ⏎ Căn cứ quy định của pháp luật về điều kiện hỗ trợ đào tạo, nâng cao trình độ ⏎ kỹ năng nghề/trợ cấp thất nghiệp, Tổ chức Dịch vụ việc làm công thông báo ⏎ trường hợp của ông/bà không được hỗ trợ đào tạo, nâng cao trình độ kỹ năng ⏎ nghề/trợ cấp thất nghiệp, lý do: ............................................................................... ⏎ ................................................................................................................................. ⏎ ................................................................................................................................. ⏎ Nơi nhận: GIÁM ĐỐC ⏎ - Như trên; (Ký, đóng dấu và ghi rõ họ tên) ⏎ - Lưu: VT, … ⏎ Ghi chú: Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.
```

### 9.6. 374/2025/NĐ-CP#07 — loại `75effede-ab2a-502f-97f6-edf3c7d17988`
Đoạn bị loại (79 ký tự, `doc:374/2025/NĐ-CP:form/item:4`):
```text
Mẫu số 07 ⏎ nghề ⏎ Quyết định về việc hủy quyết định hỗ trợ đào tạo, nâng cao trình
```
Mẫu thật mà nó trùng (1193 ký tự, 1 đoạn, `doc:374/2025/NĐ-CP:form/item:19`):
```text
Mẫu số 07 ⏎ CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ Độc lập - Tự do - Hạnh phúc ⏎ _____________________________________ ⏎ ĐỀ NGHỊ KHÔNG HƯỞNG HỖ TRỢ ⏎ ĐÀO TẠO, NÂNG CAO TRÌNH ĐỘ KỸ NĂNG NGHỀ ⏎ Kính gửi: Tổ chức Dịch vụ việc làm công ................... ⏎ Tên tôi là: ..................................................................... Sinh ngày … / … / … ⏎ Số định danh cá nhân: ................................................. Ngày cấp: … / … / … ⏎ Tôi đã nộp hồ sơ đề nghị hưởng trợ cấp thất nghiệp ngày … / … / … nhưng ⏎ hiện nay, tôi không có nhu cầu hưởng hỗ trợ đào tạo, nâng cao trình độ kỹ năng ⏎ nghề vì: .................................................................................................................... ⏎ ................................................................................................................................. ⏎ ................................................................................................................................. ⏎ Do đó, tôi đề nghị không hưởng hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề. ⏎ Tôi xin trân trọng cám ơn. ⏎ …, ngày … tháng … năm … ⏎ Người đề nghị ⏎ (Ký và ghi rõ họ tên) ⏎ Ghi chú: Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.
```

### 9.7. 374/2025/NĐ-CP#08 — loại `7bc23dba-8f96-58c9-bf63-72e13b896d3c`
Đoạn bị loại (111 ký tự, `doc:374/2025/NĐ-CP:form/item:5`):
```text
Mẫu số 08 ⏎ độ kỹ năng nghề/trợ cấp thất nghiệp ⏎ Quyết định về việc thu hồi tiền hỗ trợ đào tạo, nâng cao trình độ
```
Mẫu thật mà nó trùng (1687 ký tự, 1 đoạn, `doc:374/2025/NĐ-CP:form/item:20`):
```text
Mẫu số 08 ⏎ ỦY BAN NHÂN DÂN TỈNH/TP … CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ SỞ NỘI VỤ … Độc lập - Tự do - Hạnh phúc ⏎ ___________ __________________________________________ ⏎ Số: … …., ngày … tháng … năm … ⏎ QUYẾT ĐỊNH ⏎ Về việc hủy Quyết định hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề/ ⏎ trợ cấp thất nghiệp ⏎ ___________ ⏎ GIÁM ĐỐC SỞ NỘI VỤ TỈNH/THÀNH PHỐ … ⏎ Căn cứ Luật Việc làm ngày 16 tháng 6 năm 2025; ⏎ Căn cứ Nghị định số … / … /NĐ-CP ngày … / … / … của Chính phủ quy ⏎ định chi tiết một số điều của Luật Việc làm về bảo hiểm thất nghiệp; ⏎ Căn cứ ..................................................................................... (văn bản quy ⏎ định chức năng, nhiệm vụ, quyền hạn và cơ cấu tổ chức của Sở Nội vụ); ⏎ Căn cứ Quyết định số ............................. ngày … / … / … của Giám đốc Sở ⏎ Nội vụ về việc hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề/trợ cấp thất nghiệp; ⏎ Theo đề nghị của Giám đốc Tổ chức Dịch vụ việc làm công ........................ . ⏎ QUYẾT ĐỊNH: ⏎ Điều 1. Hủy Quyết định về việc hỗ trợ đào tạo, nâng cao trình độ kỹ năng ⏎ nghề/trợ cấp thất nghiệp số ………………… ngày … / … / … của Giám đốc Sở ⏎ Nội vụ đối với ông/bà ………………… vì trong 03 ngày làm việc ghi trên phiếu ⏎ hẹn trả kết quả, ông/bà không đến nhận Quyết định nêu trên và cũng không thông ⏎ báo cho Tổ chức Dịch vụ việc làm công về lý do không thể đến nhận Quyết định. ⏎ Điều 2. Quyết định này có hiệu lực kể từ ngày ký. ⏎ Điều 3. Giám đốc Bảo hiểm xã hội tỉnh/thành phố …………………; Giám ⏎ đốc Tổ chức Dịch vụ việc làm công ………………… và ông/bà có tên trên chịu ⏎ trách nhiệm thi hành Quyết định này. ⏎ Nơi nhận: GIÁM ĐỐC ⏎ - Như Điều 3; (Ký, đóng dấu và ghi rõ họ tên) ⏎ - Lưu: VT, … ⏎ Ghi chú: Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.
```

### 9.8. 374/2025/NĐ-CP#09 — loại `53cc5d40-590e-55bf-a0c2-e9f2cbbc05fa`
Đoạn bị loại (252 ký tự, `doc:374/2025/NĐ-CP:form/item:6`):
```text
Mẫu số 09 ⏎ kỹ năng nghề/trợ cấp thất nghiệp ⏎ Mẫu số 10 Đề nghị hưởng trợ cấp thất nghiệp ⏎ Mẫu số 11 Đề nghị không hưởng trợ cấp thất nghiệp ⏎ Mẫu số 12 Quyết định về việc hưởng trợ cấp thất nghiệp ⏎ Thông báo về việc người lao động không đến nhận tiền trợ cấp
```
Mẫu thật mà nó trùng (3059 ký tự, 1 đoạn, `doc:374/2025/NĐ-CP:form/item:21`):
```text
Mẫu số 09 ⏎ ỦY BAN NHÂN DÂN TỈNH/TP … CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ SỞ NỘI VỤ … Độc lập - Tự do - Hạnh phúc ⏎ ___________ ___________________________________________ ⏎ Số: … …., ngày … tháng … năm … ⏎ QUYẾT ĐỊNH ⏎ Về việc thu hồi tiền hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề/ ⏎ trợ cấp thất nghiệp ⏎ ___________ ⏎ GIÁM ĐỐC SỞ NỘI VỤ TỈNH, THÀNH PHỐ … ⏎ Căn cứ Luật Việc làm ngày 16 tháng 6 năm 2025; ⏎ Căn cứ Nghị định số … /… /NĐ-CP ngày … / … / … của Chính phủ quy định ⏎ chi tiết một số điều của Luật Việc làm về bảo hiểm thất nghiệp; ⏎ Căn cứ ..................................................................................... (văn bản quy ⏎ định chức năng, nhiệm vụ, quyền hạn và cơ cấu tổ chức của Sở Nội vụ); ⏎ Căn cứ ..................................................................................... (văn bản của ⏎ cơ quan Nhà nước có thẩm quyền về việc thu hồi/xử lý vi phạm…); ⏎ Căn cứ Quyết định số ............................. ngày … / … / … của Giám đốc Sở ⏎ Nội vụ về việc hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề/trợ cấp thất nghiệp; ⏎ Theo đề nghị của Giám đốc Tổ chức Dịch vụ việc làm công ......................... ⏎ QUYẾT ĐỊNH: ⏎ Điều 1. Thu hồi tiền hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề/trợ cấp ⏎ thất nghiệp đối với: ⏎ Ông/bà .......................................................................... Sinh ngày … / … / … ⏎ Số định danh cá nhân: .................................................. Ngày cấp: … / … / … ⏎ Tổng số tiền hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề/trợ cấp thất ⏎ nghiệp theo Quyết định số ...... ngày … / … / … là: ........................ đồng ⏎ (Bằng chữ: ...................................................................................................... ) ⏎ Số tiền hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề/trợ cấp thất nghiệp bị ⏎ thu hồi: ........................ đồng ⏎ (Bằng chữ: ...................................................................................................... ) ⏎ Trong đó: ⏎ - Số tiền hỗ trợ học phí bị thu hồi: ......................................... đồng. ⏎ - Số tiền hỗ trợ tiền ăn bị thu hồi: .......................................... đồng. ⏎ Lý do: .............................................................................................................. ⏎ ......................................................................................................................... ⏎ Điều 2. Ông/bà ……… ; cơ sở đào tạo nghề nghiệp …………….. có trách ⏎ nhiệm hoàn trả số tiền bị thu hồi cho cơ quan bảo hiểm xã hội trong thời hạn 10 ⏎ ngày làm việc kể từ ngày nhận được Quyết định này. ⏎ Điều 3. Giám đốc Tổ chức Dịch vụ việc làm công ………………… và Giám ⏎ đốc Bảo hiểm xã hội tỉnh/thành phố ………………… thực hiện thu hồi tiền nêu ⏎ trên đã chi cho ông/bà ………………… ⏎ Điều 4. Quyết định này có hiệu lực kể từ ngày ký. ⏎ Điều 5. Giám đốc Tổ chức Dịch vụ việc làm công …………………, Giám ⏎ đốc Bảo hiểm xã hội tỉnh/thành phố ………………… và ông/bà ………………… ⏎ chịu trách nhiệm thi hành Quyết định này. ⏎ Nơi nhận: GIÁM ĐỐC ⏎ - Như Điều 5; (Ký, đóng dấu và ghi rõ họ tên) ⏎ - Lưu: VT, … ⏎ Ghi chú: Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.
```

### 9.9. 374/2025/NĐ-CP#13 — loại `1c8d82a3-9596-52c3-9732-b8cb8b2a74c1`
Đoạn bị loại (773 ký tự, `doc:374/2025/NĐ-CP:form/item:7`):
```text
Mẫu số 13 ⏎ thất nghiệp ⏎ Mẫu số 14 Quyết định về việc bảo lưu thời gian đóng bảo hiểm thất nghiệp ⏎ Mẫu số 15 Quyết định về việc tạm dừng hưởng trợ cấp thất nghiệp ⏎ Mẫu số 16 Quyết định về việc tiếp tục hưởng trợ cấp thất nghiệp ⏎ Mẫu số 17 Thông báo về việc chấm dứt hưởng trợ cấp thất nghiệp ⏎ Mẫu số 18 Quyết định về việc chấm dứt hưởng trợ cấp thất nghiệp ⏎ Mẫu số 19 Đề nghị chuyển nơi hưởng trợ cấp thất nghiệp ⏎ Mẫu số 20 Thông báo về việc dừng chi trả trợ cấp thất nghiệp ⏎ Mẫu số 21 Giấy giới thiệu về việc chuyển nơi hưởng trợ cấp thất nghiệp ⏎ Mẫu số 22 Thông báo về việc tiếp tục chi trả trợ cấp thất nghiệp ⏎ Mẫu số 23 Đề nghị rút hồ sơ chuyển nơi hưởng trợ cấp thất nghiệp ⏎ Mẫu số 24 Thông báo về việc tìm kiếm việc làm ⏎ Phương án đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng nghề
```
Mẫu thật mà nó trùng (1475 ký tự, 1 đoạn, `doc:374/2025/NĐ-CP:form/item:26`):
```text
Mẫu số 13 ⏎ BẢO HIỂM XÃ HỘI VIỆT NAM CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ BẢO HIỂM XÃ HỘI … Độc lập - Tự do - Hạnh phúc ⏎ ___________ _________________________________________ ⏎ Số: … …, ngày … tháng … năm … ⏎ V/v người lao động không đến nhận ⏎ tiền trợ cấp thất nghiệp ⏎ Kính gửi: Tổ chức Dịch vụ việc làm công……… ⏎ Theo Quyết định số ………………… ngày … / … / … của Giám đốc Sở ⏎ Nội vụ tỉnh/thành phố ………………… về việc hưởng trợ cấp thất nghiệp, Bảo ⏎ hiểm xã hội tỉnh/thành phố ………………… đã tổ chức chi trả trợ cấp thất nghiệp ⏎ cho ông/bà ………………… như sau: ⏎ Số tháng ông/bà ………………… đã nhận tiền trợ cấp thất nghiệp là: … ⏎ tháng, với tổng số tiền tương ứng là: ………………… đồng ⏎ (Bằng chữ: .............................................. ). ⏎ Số tháng ông/bà ………………… chưa đến nhận tiền trợ cấp thất nghiệp là: ⏎ … tháng, với tổng số tiền tương ứng là: ………………… đồng ⏎ (Bằng chữ: .............................................. ). ⏎ Hiện nay, đã quá thời hạn nhận tiền trợ cấp thất nghiệp theo quy định nhưng ⏎ ông/bà vẫn chưa đến nhận tiền trợ cấp thất nghiệp của tháng hưởng trợ cấp thất ⏎ nghiệp thứ …, …, … với tổng số tiền là ………………… đồng ⏎ (Bằng chữ: ............................................................ đồng). ⏎ Đề nghị quý đơn vị thực hiện các thủ tục để bảo lưu thời gian đóng bảo hiểm ⏎ thất nghiệp tương ứng với thời gian hưởng trợ cấp thất nghiệp mà ông/bà chưa ⏎ đến nhận tiền. ⏎ Nơi nhận: GIÁM ĐỐC ⏎ - Như trên; (Ký, đóng dấu và ghi rõ họ tên) ⏎ - Lưu: VT, … ⏎ Ghi chú: Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.
```

### 9.10. 374/2025/NĐ-CP#25 — loại `f965c3ae-dc02-5081-9375-c60d65cdd5cd`
Đoạn bị loại (109 ký tự, `doc:374/2025/NĐ-CP:form/item:8`):
```text
Mẫu số 25 ⏎ và duy trì việc làm cho người lao động ⏎ Đề nghị hỗ trợ đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng
```
Mẫu thật mà nó trùng (2124 ký tự, 1 đoạn, `doc:374/2025/NĐ-CP:form/item:38`):
```text
Mẫu số 25 ⏎ ĐƠN VỊ ĐỀ NGHỊ HỖ TRỢ CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ ____________ Độc lập - Tự do - Hạnh phúc ⏎ _____________________________________ ⏎ …, ngày ... tháng ... năm … ⏎ PHƯƠNG ÁN ĐÀO TẠO, BỒI DƯỠNG, NÂNG CAO TRÌNH ĐỘ ⏎ KỸ NĂNG NGHỀ VÀ DUY TRÌ VIỆC LÀM CHO NGƯỜI LAO ĐỘNG ⏎ Kính gửi: Tổ chức Dịch vụ việc làm công .............................. ⏎ 1. Thông tin chung về đơn vị: Tên; địa chỉ trụ sở; ngày thành lập; mã đơn vị ⏎ (nếu có); ngành, nghề hoặc lĩnh vực sản xuất kinh doanh, người đại diện. ⏎ 2. Danh sách lao động đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng nghề ⏎ để duy trì việc làm tại đơn vị trong đó nêu rõ các thông tin: Ngày, tháng, năm ⏎ sinh; số sổ bảo hiểm xã hội; ngành, nghề đào tạo; thời gian đào tạo; địa điểm đào ⏎ tạo của từng người lao động,… (Phụ lục I kèm theo). ⏎ 3. Cơ sở đào tạo (ghi rõ cơ sở đào tạo thuộc đơn vị hay liên kết đào tạo, nếu ⏎ liên kết đào tạo đề nghị kèm theo hợp đồng liên kết đào tạo; cơ sở đào tạo phải có ⏎ Giấy chứng nhận đăng ký hoạt động giáo dục nghề nghiệp). Mẫu hợp đồng liên ⏎ kết theo mẫu (Phụ lục II kèm theo). ⏎ 4. Hình thức tổ chức đào tạo và dự kiến thời gian khai giảng và bế giảng của ⏎ từng khóa học. ⏎ 5. Phương án duy trì việc làm cho người lao động theo đúng ngành nghề đã ⏎ được đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng nghề với thời gian tối thiểu ⏎ 12 tháng sau khi đào tạo bao gồm các nội dung sau: ⏎ a) Số lao động được tiếp tục làm việc; ⏎ b) Cam kết của người sử dụng lao động về việc sử dụng lao động theo đúng ⏎ phương án. Nếu người lao động không được bố trí và được duy trì việc làm đúng ⏎ theo quy định Điều 25 Nghị định …/2026/NĐ-CP thì người sử dụng lao động sẽ ⏎ phải hoàn trả toàn bộ kinh phí hỗ trợ đào tạo, bồi dưỡng, nâng cao trình độ kỹ ⏎ năng nghề đối với người lao động đó. ⏎ 6. Dự toán chi tiết kinh phí thực hiện. ⏎ ĐẠI DIỆN ĐƠN VỊ ⏎ (Người đại diện ký, đóng dấu) ⏎ Ghi chú: ⏎ - Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công. ⏎ - Đối với các cơ sở đào tạo là trường cao đẳng nếu đào tạo trình độ sơ cấp đối với những ⏎ nghề chưa có trong giấy đăng ký hoạt động giáo dục nghề nghiệp thì có báo cáo gửi Cục Giáo ⏎ dục nghề nghiệp và Giáo dục thường xuyên trước khi tổ chức đào tạo.
```

### 9.11. 374/2025/NĐ-CP#26 — loại `2fdbcbda-342d-56eb-b5d1-c0d3a1a08ece`
Đoạn bị loại (117 ký tự, `doc:374/2025/NĐ-CP:form/item:9`):
```text
Mẫu số 26 ⏎ nghề để duy trì việc làm cho người lao động ⏎ Quyết định về việc hỗ trợ đào tạo, bồi dưỡng, nâng cao trình độ
```
Mẫu thật mà nó trùng (2486 ký tự, 1 đoạn, `doc:374/2025/NĐ-CP:form/item:41`):
```text
Mẫu số 26 ⏎ ĐƠN VỊ ĐỀ NGHỊ HỖ TRỢ CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ ___________ Độc lập - Tự do - Hạnh phúc ⏎ _____________________________________ ⏎ …, ngày ... tháng ... năm … ⏎ ĐỀ NGHỊ HỖ TRỢ ĐÀO TẠO, BỒI DƯỠNG, NÂNG CAO TRÌNH ĐỘ ⏎ KỸ NĂNG NGHỀ ĐỂ DUY TRÌ VIỆC LÀM CHO NGƯỜI LAO ĐỘNG ⏎ Kính gửi: Tổ chức dịch vụ việc làm công… ⏎ I. Thông tin đơn vị sử dụng lao động ⏎ Tên đơn vị: ............................................. Tên viết tắt: .................................... ⏎ Tên giao dịch quốc tế (nếu có): .............. Mã số kinh doanh: .......................... ⏎ Trụ sở chính: ................................................................................................... ⏎ Điện thoại: .............................................. Fax: ................................................. ⏎ Người đại diện: ................................................................................................ ⏎ Số tài khoản: ........................................... Tại Ngân hàng: ............................... ⏎ Ngành nghề hoặc lĩnh vực sản xuất kinh doanh: ............................................ ⏎ ......................................................................................................................... ⏎ Tổng số lao động của đơn vị tại thời điểm đề nghị hỗ trợ:…………………... ⏎ Số lao động tham gia bảo hiểm thất nghiệp phải cắt giảm hoặc có nguy cơ ⏎ phải cắt giảm tại thời điểm đề nghị hỗ trợ: …………………….. ⏎ Lý do đề nghị hỗ trợ: ....................................................................................... ⏎ II. Nhu cầu hỗ trợ đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng nghề ⏎ để duy trì việc làm cho người lao động ⏎ - Số lao động tham gia bảo hiểm thất nghiệp đề nghị được hỗ trợ cần đào tạo, ⏎ bồi dưỡng, nâng cao trình độ kỹ năng nghề để duy trì việc làm: ……………… ⏎ - Nhu cầu kinh phí để thực hiện đào tạo, bồi dưỡng, nâng cao trình độ kỹ ⏎ năng nghề để duy trì việc làm cho người lao động: ................ đồng ⏎ (Bằng chữ: ...................................................................................... ) ⏎ ........................................................ (tên đơn vị sử dụng lao động) cam đoan ⏎ nội dung ghi trên là hoàn toàn đúng sự thật. Trường hợp được hỗ trợ kinh phí, đơn ⏎ vị sẽ thực hiện đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng nghề để duy trì việc ⏎ làm cho người lao động theo đúng phương án đã xây dựng trong hồ sơ đề nghị ⏎ của đơn vị. ⏎ CHỨC DANH NGƯỜI ĐỀ NGHỊ ⏎ (Người đại diện ký tên, đóng dấu) ⏎ Ghi chú: Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.
```

### 9.12. 374/2025/NĐ-CP#27 — loại `42b49bdc-26f0-5429-8786-d42a8dc6cd0f`
Đoạn bị loại (547 ký tự, `doc:374/2025/NĐ-CP:form/item:10`):
```text
Mẫu số 27 ⏎ kỹ năng nghề để duy trì việc làm cho người lao động ⏎ Thông báo về việc không được hỗ trợ đào tạo, bồi dưỡng, nâng ⏎ Mẫu số 28 cao trình độ kỹ năng nghề để duy trì việc làm cho người lao ⏎ động ⏎ Quyết định về việc thu hồi kinh phí hỗ trợ đào tạo, bồi dưỡng, ⏎ Mẫu số 29 nâng cao trình độ kỹ năng nghề để duy trì việc làm cho người ⏎ lao động ⏎ Thông báo về việc không có nhu cầu hỗ trợ đào tạo, bồi dưỡng, ⏎ Mẫu số 30 nâng cao trình độ kỹ năng nghề để duy trì việc làm cho người ⏎ lao động ⏎ Quyết định về việc hủy hỗ trợ đào tạo, nâng cao trình độ kỹ năng
```
Mẫu thật mà nó trùng (2196 ký tự, 1 đoạn, `doc:374/2025/NĐ-CP:form/item:42`):
```text
Mẫu số 27 ⏎ UBND TỈNH/THÀNH PHỐ … CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ SỞ NỘI VỤ … Độc lập - Tự do - Hạnh phúc ⏎ ____________ _____________________________________ ⏎ Số: … …, ngày ... tháng ... năm … ⏎ QUYẾT ĐỊNH ⏎ Về việc hỗ trợ đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng nghề ⏎ để duy trì việc làm cho người lao động ⏎ ___________ ⏎ GIÁM ĐỐC SỞ NỘI VỤ … ⏎ Căn cứ Luật Việc làm ngày 16 tháng 6 năm 2025; ⏎ Căn cứ Nghị định số… / … /NĐ-CP ngày … / … / … của Chính phủ quy định ⏎ chi tiết một số điều của Luật Việc làm về bảo hiểm thất nghiệp; ⏎ Căn cứ ............................................................................ (văn bản quy định ⏎ chức năng, nhiệm vụ, quyền hạn và cơ cấu tổ chức của Sở Nội vụ; ⏎ Căn cứ Đề nghị hỗ trợ kinh phí đào tạo, bồi dưỡng, nâng cao trình độ kỹ ⏎ năng nghề để duy trì việc làm cho người lao động ngày … / … / … của (tên đơn ⏎ vị đề nghị hỗ trợ) ...................; ⏎ Theo đề nghị của Giám đốc tổ chức dịch vụ việc làm công … ⏎ QUYẾT ĐỊNH: ⏎ Điều 1. Hỗ trợ (đơn vị đề nghị hỗ trợ) ............................ để thực hiện đào tạo, ⏎ bồi dưỡng, nâng cao trình độ kỹ năng nghề để duy trì việc làm cho người lao động, ⏎ cụ thể như sau: ⏎ 1. Phê duyệt Phương án hỗ trợ đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng ⏎ nghề và duy trì việc làm cho người lao động (kèm theo). ⏎ 2. Tổng số người lao động được hỗ trợ: … người; ⏎ 3. Tổng số tiền được hỗ trợ: ...........................đồng. ⏎ (Bằng chữ ............................................................. ). ⏎ Số tài khoản: ........................................... Tại ngân hàng: ................................ ⏎ Điều 2. .................................... (đơn vị đề nghị hỗ trợ) có trách nhiệm tổ chức ⏎ thực hiện đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng nghề và duy trì việc làm ⏎ cho người lao động theo phương án được phê duyệt. ⏎ Điều 3. Quyết định này có hiệu lực kể từ ngày ký. ⏎ Điều 4. Giám đốc tổ chức dịch vụ việc làm công …………………; Giám ⏎ đốc Bảo hiểm xã hội tỉnh/thành phố …………………; Thủ trưởng cơ sở giáo dục ⏎ nghề nghiệp (nếu có) và ………………… (đơn vị đề nghị hỗ trợ) chịu trách ⏎ nhiệm thi hành Quyết định này. ⏎ Nơi nhận: GIÁM ĐỐC ⏎ - Như Điều 4; (Ký, đóng dấu và ghi rõ họ tên) ⏎ - Lưu: VT, … ⏎ Ghi chú: Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.
```

### 9.13. 374/2025/NĐ-CP#31 — loại `3ff39903-445a-51d0-be6d-abc5bb97e299`
Đoạn bị loại (380 ký tự, `doc:374/2025/NĐ-CP:form/item:11`):
```text
Mẫu số 31 ⏎ nghề để duy trì việc làm cho người lao động ⏎ Thông báo về việc hoàn trả kinh phí hỗ trợ đào tạo, bồi dưỡng, ⏎ Mẫu số 32 nâng cao trình độ kỹ năng nghề để duy trì việc làm cho người ⏎ lao động ⏎ Mẫu số 33 Thông báo về tình hình biến động lao động ⏎ Mẫu số 34 Báo cáo tình hình thực hiện bảo hiểm thất nghiệp hằng tháng ⏎ Báo cáo tình hình thực hiện bảo hiểm thất nghiệp 06 tháng đầu
```
Mẫu thật mà nó trùng (1615 ký tự, 1 đoạn, `doc:374/2025/NĐ-CP:form/item:46`):
```text
Mẫu số 31 ⏎ ỦY BAN NHÂN DÂN TỈNH/TP … CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ SỞ NỘI VỤ … Độc lập - Tự do - Hạnh phúc ⏎ ____________ __________________________________________ ⏎ Số: … …., ngày … tháng … năm … ⏎ QUYẾT ĐỊNH ⏎ Về việc hủy hỗ trợ đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng nghề ⏎ để duy trì việc làm cho người lao động ⏎ _____________ ⏎ GIÁM ĐỐC SỞ NỘI VỤ TỈNH/THÀNH PHỐ … ⏎ Căn cứ Luật Việc làm ngày 16 tháng 6 năm 2025; ⏎ Căn cứ Nghị định số … / … /NĐ-CP ngày … / … / … của Chính phủ quy ⏎ định chi tiết một số điều của Luật Việc làm về bảo hiểm thất nghiệp; ⏎ Căn cứ ..................................................................................... (văn bản quy ⏎ định chức năng, nhiệm vụ, quyền hạn và cơ cấu tổ chức của Sở Nội vụ); ⏎ Căn cứ Quyết định số ............................. ngày … / … / … của Giám đốc Sở ⏎ Nội vụ về việc hỗ trợ đào tạo, bồi dưỡng, nâng cao trình độ kỹ năng nghề để duy ⏎ trì việc làm cho người lao động; ⏎ Theo đề nghị của Giám đốc Tổ chức Dịch vụ việc làm công ........................ . ⏎ QUYẾT ĐỊNH: ⏎ Điều 1. Hủy Quyết định về việc hỗ trợ đào tạo, bồi dưỡng, nâng cao trình độ ⏎ kỹ năng nghề để duy trì việc làm cho người lao động số ………………… ngày… ⏎ / … / … của Giám đốc Sở Nội vụ đối với (tên đơn vị được hỗ trợ) ……………… ⏎ vì ……………………(tên đơn vị được hỗ trợ) không có nhu cầu hỗ trợ nữa. ⏎ Điều 2. Quyết định này có hiệu lực kể từ ngày ký. ⏎ Điều 3. Giám đốc Tổ chức Dịch vụ việc làm công ………………… và ⏎ ……………..(tên đơn vị được hỗ trợ) chịu trách nhiệm thi hành Quyết định này. ⏎ Nơi nhận: GIÁM ĐỐC ⏎ - Như Điều 3; (Ký, đóng dấu và ghi rõ họ tên) ⏎ - Lưu: VT, … ⏎ Ghi chú: Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.
```

### 9.14. 374/2025/NĐ-CP#35 — loại `d2d7998a-3505-5539-ae37-19eabd32739a`
Đoạn bị loại (27 ký tự, `doc:374/2025/NĐ-CP:form/item:12`):
```text
Mẫu số 35 ⏎ năm (hoặc năm...)
```
Mẫu thật mà nó trùng (5047 ký tự, 2 đoạn, `doc:374/2025/NĐ-CP:form/item:50`):
```text
Mẫu số 35 ⏎ SỞ NỘI VỤ CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM ⏎ TỈNH/THÀNH PHỐ … Độc lập - Tự do - Hạnh phúc ⏎ TỔ CHỨC DỊCH VỤ VIỆC LÀM CÔNG … ______________________________________ ⏎ ____________ …, ngày … tháng … năm … ⏎ Số: … ⏎ BÁO CÁO TÌNH HÌNH THỰC HIỆN BẢO HIỂM THẤT NGHIỆP ⏎ 06 THÁNG ĐẦU NĂM … (HOẶC NĂM …) ⏎ Kính gửi: ⏎ - Cục Việc làm (Bộ Nội vụ); ⏎ - Sở Nội vụ tỉnh/thành phố … ⏎ Thực hiện Nghị định ...................... , Tổ chức Dịch vụ việc làm công báo cáo ⏎ tình hình thực hiện bảo hiểm thất nghiệp 06 tháng đầu năm … (hoặc năm …) như ⏎ sau: ⏎ I. TỔNG SỐ DOANH NGHIỆP, CƠ QUAN, TỔ CHỨC TRÊN ĐỊA BÀN: ⏎ … Đơn vị ⏎ Trong đó: ⏎ - Số doanh nghiệp, cơ quan, tổ chức trên địa bàn thuộc đối tượng tham gia bảo ⏎ hiểm thất nghiệp: … đơn vị. ⏎ - Số doanh nghiệp, cơ quan, tổ chức trên địa bàn đã tham gia bảo hiểm thất ⏎ nghiệp: … đơn vị. ⏎ II. TỔNG SỐ NGƯỜI GIAO KẾT HỢP ĐỒNG LAO ĐỘNG, HỢP ⏎ ĐỒNG LÀM VIỆC: … người. ⏎ Trong đó: ⏎ 1. Số người giao kết hợp đồng lao động, hợp đồng làm việc trên địa bàn thuộc ⏎ đối tượng tham gia bảo hiểm thất nghiệp: … người. ⏎ 2. Số người giao kết hợp đồng lao động, hợp đồng làm việc trên địa bàn đã ⏎ tham gia bảo hiểm thất nghiệp: … người. ⏎ III. THỰC HIỆN CHÍNH SÁCH BẢO HIỂM THẤT NGHIỆP ⏎ 1. Số người nộp hồ sơ đề nghị hưởng trợ cấp thất nghiệp: … người. ⏎ 2. Số người nộp hồ sơ nhưng không đủ điều kiện hưởng trợ cấp thất nghiệp: … ⏎ người. ⏎ 3. Số người đã có quyết định hưởng trợ cấp thất nghiệp: … người. ⏎ 4. Số người bị hủy quyết định hưởng trợ cấp thất nghiệp: … người. ⏎ 5. Số người chuyển nơi hưởng trợ cấp thất nghiệp đi địa phương khác: … người ⏎ 6. Số người tạm dừng hưởng trợ cấp thất nghiệp: … người. ⏎ 7. Số người tiếp tục hưởng trợ cấp thất nghiệp: … người. ⏎ 8. Số người chấm dứt hưởng trợ cấp thất nghiệp: … người. ⏎ 9. Số người có quyết định hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề: … ⏎ người. ⏎ Trong đó: Số người đang hưởng trợ cấp thất nghiệp được hỗ trợ đào tạo, nâng ⏎ cao trình độ kỹ năng nghề là: … người ⏎ 10. Số người được tư vấn, giới thiệu việc làm: … người ⏎ 11. Số tiền chi trả trợ cấp thất nghiệp: … đồng ⏎ Trong đó: số tiền hỗ trợ hỗ trợ đào tạo, nâng cao trình độ kỹ năng nghề cho ⏎ người đang hưởng trợ cấp thất nghiệp là: … đồng ⏎ 12. Số người sử dụng lao động được hỗ trợ đào tạo, bồi dưỡng, nâng cao trình ⏎ độ kỹ năng nghề để duy trì việc làm cho người lao động theo quyết định hỗ trợ của ⏎ Giám đốc Sở Nội vụ: … người ⏎ Trong đó số người lao động được hỗ trợ đào đào tạo, bồi dưỡng, nâng cao trình ⏎ độ kỹ năng nghề: … người ⏎ 13. Số người sử dụng lao động hủy quyết định hỗ trợ đào tạo, bồi dưỡng, nâng ⏎ cao trình độ kỹ năng nghề để duy trì việc làm cho người lao động: … người ⏎ Trong đó số người lao động được người sử dụng lao động đề nghị hỗ trợ bị hủy ⏎ hỗ trợ: … người ⏎ 14. Số người sử dụng lao động bị thu hồi kinh phí hỗ trợ đào tạo, bồi dưỡng, ⏎ nâng cao trình độ kỹ năng nghề để duy trì việc làm cho người lao động do người sử ⏎ dụng lao động không có nhu cầu hỗ trợ: … người ⏎ Trong đó số người lao động không được hỗ trợ do người sử dụng lao động bị ⏎ thu hồi kinh phí do không có nhu cầu hỗ trợ: … người ⏎ 15. Số người sử dụng lao động bị thu hồi kinh phí hỗ trợ đào tạo, bồi dưỡng, ⏎ nâng cao trình độ kỹ năng nghề để duy trì việc làm cho người lao động do không thể ⏎ bố trí và duy trì việc làm cho người lao động theo phương án đã được phê duyệt: … ⏎ người ⏎ Trong đó số người lao động không được người sử dụng lao động bố trí và duy ⏎ trì việc làm theo phương án đã được phê duyệt: … người ⏎ 16. Số tiền chi hỗ trợ người sử dụng lao động đào tạo, bồi dưỡng, nâng cao ⏎ trình độ kỹ năng nghề để duy trì việc làm cho người lao động theo quyết định hỗ trợ ⏎ của Giám đốc Sở Nội vụ: ……………… triệu đồng ⏎ Trong đó số tiền theo quyết định hủy quyết định hỗ trợ: ………… triệu đồng ⏎ 17. Số tiền bị thu hồi kinh phí hỗ trợ đào tạo, bồi dưỡng, nâng cao trình độ kỹ ⏎ năng nghề để duy trì việc làm cho người lao động của người sử dụng lao do: ⏎ - Do người sử dụng lao động không có nhu cầu hỗ trợ: …………… triệu đồng ⏎ - Do người sử dụng lao động không thể bố trí và duy trì việc làm cho người lao ⏎ Mẫu số 35 ⏎ động theo phương án đã được phê duyệt: …………………… triệu đồng ⏎ 18. Vấn đề tổ chức triển khai thực hiện: ⏎ - Bố trí các địa điểm tiếp nhận và giải quyết hưởng BHTN: ⏎ - Số lượng cán bộ và công tác đào tạo, bồi dưỡng cán bộ: ⏎ - Trang bị cơ sở vật chất: ⏎ - Tổ chức thực hiện công tác tuyên truyền, hướng dẫn BHTN: ⏎ - Tổ chức thu thập, phân tích, đánh giá thực hiện BHTN. ⏎ - Sự phối hợp với các cơ quan có liên quan: Bảo hiểm xã hội, Liên đoàn Lao ⏎ động tỉnh/thành phố, các doanh nghiệp, tổ chức trên địa bàn ..................................... ⏎ Cần tập trung đánh giá những mặt, chưa được và nguyên nhân. ⏎ IV. ĐÁNH GIÁ TÌNH HÌNH THỰC HIỆN BẢO HIỂM THẤT NGHIỆP, ⏎ CÁC GIẢI PHÁP VÀ KIẾN NGHỊ ⏎ (Phân tích, đánh giá tình hình thực hiện bảo hiểm thất nghiệp trên địa bàn. ⏎ Những vấn đề phát sinh, nguyên nhân và các kiến nghị, đề xuất). ⏎ Trên đây là báo cáo 06 tháng đầu năm … (hoặc năm …) của Tổ chức Dịch vụ ⏎ việc làm công về tình hình thực hiện bảo hiểm thất nghiệp trên địa bàn. ⏎ Nơi nhận: GIÁM ĐỐC ⏎ - Như trên; (Ký, đóng dấu và ghi rõ họ tên) ⏎ - Lưu: VT, … ⏎ Ghi chú: Ghi cụ thể tên của Tổ chức Dịch vụ việc làm công.
```

**B2 — Thông tư 11/2022/TT-BLĐTBXH Mẫu số 02 (phiếu thông tin người tìm việc):** giữ cả hai nguồn dưới khóa `11/2022/TT-BLĐTBXH#02@<nguồn>` (`5c10d6e2`, `full`; `full` = mẫu trong toàn văn văn bản, mã hex = tệp mẫu riêng). Cả hai mang cảnh báo mẫu cắt mảnh ở đầu câu trả lời; khi hỏi, liệt kê riêng từng nguồn; không nói đây là toàn bộ mẫu. Khóa trùng nào khác vẫn làm `forms.index` dừng.

**Số điểm kỳ vọng của `legal_forms`:** 212 − 14 = **198** điểm (một điểm mỗi đoạn; bản giống hệt từ nguồn khác vẫn là điểm riêng và chỉ được gộp khi trả lời, theo hash). 156 khóa mẫu.
