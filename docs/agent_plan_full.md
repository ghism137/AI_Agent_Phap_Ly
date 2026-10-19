# Kế hoạch đầy đủ: Pha 3 đến Pha 7 và Pha 2b (sửa rule)

File này là kế hoạch gốc. Lưu tại `docs/agent_plan_full.md`.

## 0. Cách dùng

- Mỗi lần chỉ làm MỘT phần (B, C, D, E, F, G, H). Đọc file này và `docs/progress.md`, tuân thủ mục 1 đến 3,
  làm đúng phần được giao, cập nhật `progress.md`, báo cáo rồi DỪNG. Không tự sang phần tiếp theo.
- Định dạng báo cáo: (1) đã làm gì (danh sách commit), (2) kết quả test và so sánh trước/sau,
  (3) chưa làm được, rủi ro, điểm cần tôi quyết, (4) bước tiếp theo.
- Phần cần duyệt pháp lý không chặn các phần khác (xem mục 3).

## 1. Bối cảnh và quy tắc chung

- Đồ án môn học, không có người dùng thật, không ngân sách trả phí. Thời gian thoải mái: ưu tiên làm ĐÚNG,
  ĐỦ và có kiểm chứng. LangGraph là yêu cầu BẮT BUỘC của đồ án.
- Git: chỉ commit ở máy, KHÔNG push. Mỗi bước một commit. Nhánh: `phase-3` (nhánh hiện tại), `phase-4`,
  `phase-5`, `phase-7`, `phase-2b-rules`, `phase-6-<tên lĩnh vực>`; mỗi nhánh tách từ nhánh trước đã xong.
  Gắn tag khi pha xong (`phase3-ok`, `phase4-ok`, ...) để có điểm quay lại chạy được. Không merge vào
  `mainV3`, không force push, không đổi remote.
- Giữ endpoint và model hiện tại (`ModelMismatchError`, dấu vân tay chạy trước mỗi lượt eval). Ghi
  `served_models` vào mọi file kết quả.
- Không sửa cách chấm cũ trong `run_eval.py` (chỉ thêm chỉ số mới, giữ số cũ). Không sửa trường `question`
  của bất kỳ bộ câu hỏi vàng nào. Mỗi file dưới 300 dòng. Không dùng LLM làm người chấm.
- Mọi trích dẫn luật là NGUYÊN VĂN từ `be/ingestion_output.json`. Không điền điều luật, tên văn bản hay
  con số từ trí nhớ. Thiếu dữ liệu thì ghi danh sách văn bản cần bổ sung vào `docs/future_work.md`.
- Mọi kết luận pháp lý mới chỉ được đối chiếu sơ bộ bằng nguồn thứ cấp, CHƯA có chuyên gia pháp lý xác nhận.
  Ghi đúng như vậy trong `docs/decisions.md` và `docs/final_report_notes.md`.
- Không commit `.env`, khóa API hay dữ liệu người dùng. Import module không được tự kết nối dịch vụ (AGENTS.md).
- Chỉ dừng giữa chừng khi: test hỏng không tự sửa được, hoặc thiếu dữ liệu không thể suy ra.

## 2. Quyết định đã chốt (không cần hỏi lại)

- Validator: khi phát hiện lỗi dùng cách (c): trả lời "chưa đủ căn cứ" kèm các trích dẫn hợp lệ, không gọi
  thêm LLM. Trích dẫn sai thì bỏ từng cái. Có thêm chỉ số `numbers_grounded_v2`.
- Agent: dùng LangGraph (phương án B). Không cần so sánh với phương án viết tay; chỉ ghi một đoạn lý do vào
  `decisions.md`. Tối đa 4 bước và có timeout. Hiển thị trace cho người dùng.
- Pha 5: lưu tin nhắn, trace, trạng thái hỏi lại; không lưu khóa API. Không có đăng nhập: mỗi trình duyệt một
  mã định danh ngẫu nhiên. Tự xóa sau 30 ngày (cấu hình được) và có nút xóa hội thoại.
- Frontend: làm streaming (SSE) kèm phương án dự phòng (hiển thị sau khi xong).
- Hình sự: chỉ tra cứu khung hình phạt, KHÔNG "tính án" (đó là kết luận thuộc thẩm quyền Tòa án).

## 3. Cơ chế duyệt pháp lý (`docs/approvals.md`)

- Tạo bảng: ID | Nội dung | Căn cứ nguyên văn | Ví dụ số | Trạng thái | Người duyệt | Ngày | Ghi chú.
  Mục mới để `PENDING`. Chỉ TÔI đổi trạng thái; không bao giờ tự đổi.
- Mục ban đầu (lấy từ `docs/phase2b_backlog.md`): B1 (tăng ca ban đêm, NĐ 145 Điều 57), B2 (phép năm chưa đủ
  12 tháng, Điều 66 K1, kèm quy tắc tháng chưa đủ và nghỉ không lương Điều 65), B3b (lãi vay có lãi, phần (b)
  Điều 466 K5), B5 (điều kiện hưởng trợ cấp, kèm ngoại lệ Điều 40, 41, 46 K2), B6 (trần lãi suất thành bảng
  cấu hình có ngày hiệu lực), B7 (nhập lương 6 tháng để code tính bình quân).
  B3a và B4: không làm (ghi lý do). Mỗi mục kèm ca test mà rule phải đạt (từ ví dụ số).
- Trước khi viết bất kỳ rule hay tool pháp lý nào, đọc lại `approvals.md`: chỉ hiện thực mục `APPROVED`.
  `PENDING`: không viết, giữ đề xuất và test mô tả. `REJECTED`: bỏ.
- Thay đổi rule làm các ca chặn (H19, H20, golden_tools) hết đúng được phép, nhưng phải ghi vào `decisions.md`
  (ngày, ca nào, trước/sau, lý do) và tạo held-out MỚI cho phần rule đó TRƯỚC khi chạy
  (`be/eval/golden_heldout_rules.json`, diễn đạt khác các bộ cũ, mỗi câu có căn cứ, chỉ để ĐO).

## PHẦN B: Pha 3, Legal Validator (nhánh `phase-3`)

Mục tiêu: câu trả lời chỉ được gửi khi có căn cứ đúng; sai thì nói rõ thiếu gì, không đoán. Giảm
`invalid_grounding`.

- B1. Kiểm tra từng trích dẫn trong `render_answer`: trích dẫn sai (sai `chunk_id`, câu trích không có nguyên
  văn trong đoạn) thì bỏ trích dẫn đó, giữ phần đúng. Chỉ trả `invalid_grounding` khi không còn trích dẫn hợp
  lệ nào. Ghi các trích dẫn bị bỏ vào `dropped_evidence`.
- B2. Module `be/validator/` (theo `kientruc.md`), chỉ dùng luật đơn giản bằng code:
  - Con số: mọi số và mốc thời gian trong phần giải thích phải có trong đoạn được trích hoặc trong kết quả tool.
  - Chuẩn hóa dùng chung một hàm: "12 tháng" = "1 năm", "15 triệu" = "15.000.000", số viết bằng chữ; ký hiệu
    liệt kê "(3)" không tính là con số; số Điều/Khoản và số trong tên văn bản chính thức được kiểm tra riêng.
  - Tên văn bản: phải thuộc bảng `doc_names` hoặc là `doc_name` của chunk được trích (bắt lỗi kiểu
    "Nghị định 52/2026"); sai thì xử lý theo mục 2 (cách c), không sửa chữ do LLM viết.
  - Hiệu lực: chunk có `status` khác "còn hiệu lực" thì cảnh báo; xung đột giữa chunk: làm nếu dữ liệu có đủ
    trường, nếu không ghi vào `future_work.md`.
  - Có ít nhất một nguồn hợp lệ.
- B3. Xử lý khi validator báo lỗi: theo mục 2 (cách c). Validator chạy trước mỗi câu trả lời của cả nhánh RAG
  lẫn nhánh tool. Không qua thì trả lời nêu rõ thiếu gì (đúng AGENTS.md).
- B4. Chỉ số mới (giữ nguyên chỉ số cũ): `validator_false_block` (câu đúng bị chặn nhầm), `validator_miss`
  (câu sai lọt qua), `doc_name_valid`, `numbers_grounded_v2` (tính cả số trong tên văn bản chính thức và số
  Điều/Khoản trích dẫn hợp lệ; ghi song song số cũ).
- B5. Test offline cả hai chiều (chặn nhầm và bỏ sót) cùng các ca thật: L04 "120 ngày", FU04, H03, ví dụ
  "10 triệu ra 8,5 triệu", tên văn bản bịa, số trong tên văn bản (2019, 2015), số Điều.
- B6. Đo: chạy tập con liên quan khi phát triển; cuối phần chạy đầy đủ cả bốn bộ một lần. Báo riêng in-sample
  và held-out, nhóm `needs_review` tách riêng.
- Mục tiêu: `citation_valid`/`citation_correct` tăng rõ, `numbers_grounded` tiến tới 100%, L04 đạt. Không được
  làm giảm các chỉ số tool.

## PHẦN C: Pha 4, agent bằng LangGraph (nhánh `phase-4`)

Mục tiêu: trả lời câu cần nhiều bước, ví dụ "Tôi nghỉ việc sau 6 năm, lương 15 triệu, tôi được những gì?":
hỏi lại, tính trợ cấp, tra điều kiện, tra thời hạn báo trước, gộp thành một câu.

- C0. Cài LangGraph, ghim phiên bản trong `requirements.txt`. TRƯỚC KHI viết code: đọc tài liệu chính thức của
  đúng phiên bản đã cài (`StateGraph`, conditional edges, `interrupt`, checkpointer, `recursion_limit`),
  không dựa vào trí nhớ. Ghi phiên bản và các API sẽ dùng vào `decisions.md`.
- C1. Module `be/agent/`. Mỗi node là hàm Python bọc code đã có: reflection (Pha 1), tool_router + rule engine
  (Pha 2), retrieve/RAG, explain, validator (Phần B). KHÔNG viết lại logic, KHÔNG dùng wrapper LLM của
  LangChain; gọi adapter hiện tại để giữ `ModelMismatchError` và ghi token.
- C2. State: history/messages, câu đã viết lại, kế hoạch (planner), tool chọn, tham số, dữ kiện thiếu, kết quả
  tool, chunk căn cứ, kết quả validator, số bước, `steps` (nhật ký).
- C3. Planner là một node: LLM lập danh sách bước theo JSON schema với bước thuộc danh sách đóng
  (`retrieve`, `tool`, `retrieve_again`, `ask_user`, `answer`); code kiểm tra từng bước hợp lệ, bước không hợp lệ
  thì loại. Việc chọn nhánh (rẽ, lặp, kết thúc) do conditional edge bằng code, không do LLM.
- C4. Luồng: reflection -> planner -> (thiếu dữ kiện: `ask_user` dùng `interrupt` / đủ: `run_tool` /
  tra cứu: `retrieve`) -> explain -> validate -> (đạt: kết thúc / cần thêm bước: quay lại planner, tối đa 4 bước
  / không đạt: trả lời nêu rõ thiếu gì). Thiết kế để thêm lĩnh vực mới ở Phần G bằng bảng đăng ký tool.
- C5. Checkpointer theo `thread_id` (bộ nhớ trong hoặc SQLite; kiểm tra tài liệu gói tương ứng); `recursion_limit`
  và timeout toàn cục. Vượt giới hạn thì trả phần đã có kèm lời nói rõ còn thiếu gì.
- C6. Cờ `USE_GRAPH`: bật thì `/api/chat` chạy đồ thị, tắt thì chạy pipeline cũ; hai đường cho cùng định dạng phản
  hồi (kể cả `steps`). Chỉ bật mặc định khi test qua và eval không tệ hơn pipeline cũ.
- C7. Ghi từng bước vào `steps` (tên node, tool, tham số, kết quả tóm tắt, thời gian) từ sự kiện của đồ thị.
- C8. Bộ `be/eval/golden_multistep.json` (8 đến 10 câu, tạo TRƯỚC khi chạy) và chỉ số: số bước, hoàn thành
  đúng, vượt giới hạn, tỷ lệ hỏi lại đúng. Test offline (mock LLM): đủ dữ kiện, thiếu dữ kiện + interrupt + tiếp
  tục, vượt giới hạn, tool lỗi, timeout, `USE_GRAPH` bật/tắt cho cùng đầu ra.
- C9. **ĐÃ XONG** ở commit `75c5356` (nhánh `phase-2`, `phase-3` chứa commit này). Ở Phần C chỉ giữ hành vi trong
  đồ thị (node tool không đi qua node tìm kiếm) và đo lại một lần để xác nhận. Nội dung gốc: tối ưu độ trễ (bỏ tìm
  kiếm/rerank cho câu đã chọn tool) ở MỘT commit riêng, đo trước/sau: chỉ số tool giữ
  nguyên, `tool_not_misused` giữ 100%, câu "không cần tool" vẫn cho cùng Top 5, ghi latency từng ca.
- C10. `docs/graph.md`: sơ đồ mermaid (`get_graph().draw_mermaid()` nếu phiên bản hỗ trợ), mô tả node/edge/điều
  kiện, lý do chọn cấu trúc, các điểm LangGraph mang lại.
- Rủi ro cần ghi nhận: mỗi câu nhiều bước tốn gấp 2 đến 4 lần token và thời gian; kết quả dao động nhiều hơn.

## PHẦN D: Pha 5, lưu hội thoại và trace (MongoDB; nhánh `phase-5`)

- D1. MongoDB chạy bằng Docker (ghi lệnh vào `docs/run.md`). Chuỗi kết nối từ `.env`. MongoDB chỉ dùng cho dữ
  liệu ứng dụng, KHÔNG dùng cho vector search. Adapter `be/database/`.
- D2. Trước khi code, ghi đề xuất vào `decisions.md`: dữ liệu được lưu, schema collection, chính sách xóa, cách
  định danh (theo mục 2). Rồi làm tiếp, không cần chờ.
- D3. Lưu hội thoại và trace (steps, tool, tham số, kết quả, thời gian, model thật) theo `thread_id`. Nếu
  LangGraph có checkpointer MongoDB thì đọc tài liệu chính thức rồi dùng; nếu không, tự lưu và ghi lý do.
- D4. API: tạo, liệt kê, tải, xóa hội thoại; `/api/chat` nhận `conversation_id` và lấy lịch sử từ server.
- D5. Chính sách dữ liệu: tự xóa theo thời hạn cấu hình, không log nội dung hội thoại ra nơi khác, ghi rõ nội
  dung người dùng là dữ liệu nhạy cảm.
- D6. Nếu MongoDB không khả dụng: hệ thống vẫn chạy (không lưu), ghi cảnh báo, không làm hỏng request.
- D7. Test với mock database, thêm bộ test tích hợp chạy khi có Docker. Frontend dùng API, giữ `localStorage`
  làm phương án dự phòng.

## PHẦN E: Pha 7, frontend cho agent (nhánh `phase-7`)

- E1. Hiển thị theo trạng thái: `tool_result` (bảng tham số đã dùng và căn cứ), `need_more_info` (biểu mẫu cho
  dữ kiện thiếu: ô số, danh sách chọn lấy từ `specs.py`, gửi lại để đồ thị tiếp tục), `tool_declined` (lý do
  và căn cứ). Hiển thị tên văn bản chính thức (`doc_title`).
- E2. Tiến trình "Đang tra Điều 35...", "Đang tính trợ cấp..." lấy từ trace, qua SSE; có dự phòng khi SSE lỗi.
- E3. API: thêm `tool_call`, `missing`, `steps` vào phản hồi `/api/chat`, giữ tương thích với frontend cũ.
- E4. Danh sách hội thoại đã lưu, tải lại, xóa (cần Phần D; nếu bỏ D thì bỏ mục này). Cảnh báo "bản thử
  nghiệm, đừng nhập thông tin cá nhân".
- E5. Kiểm tra tay: tra cứu, tính đủ dữ kiện, thiếu dữ kiện, ca "chưa hỗ trợ", đa bước, lỗi mạng, ngắt SSE giữa
  chừng, tải lại trang, câu trả lời rất chậm. Ghi `docs/demo_script.md` 6 đến 8 câu demo cố định, kết quả mong
  đợi và thời gian quan sát được.

## PHẦN F: Pha 2b, sửa rule (CHỈ mục `APPROVED`; nhánh `phase-2b-rules`)

- F1. Với từng mục `APPROVED`: viết rule theo đúng đề xuất đã duyệt, kèm trích dẫn `LAW_SOURCE` nguyên văn, test
  theo ví dụ số, cập nhật schema tool và các bước hỏi lại (ví dụ B1 thêm câu hỏi "có tăng ca ban ngày trước đó
  không", chỉ cho ngày thường).
- F2. Sửa các test cũ đang khóa giá trị sai (ví dụ `test_annual_leave_is_prorated_and_includes_seniority` khóa
  8 thay vì 7) CHỈ khi mục tương ứng `APPROVED`, ghi rõ vào `decisions.md`.
- F3. Tạo `golden_heldout_rules.json` (mục 3) TRƯỚC khi chạy; chạy một lần, báo cáo cả nhóm held-out.
- F4. Mục `PENDING`: không viết, giữ trong `future_work.md`. Cập nhật `golden_tools.json` cho các ca đổi hành
  vi, giữ số cũ.

## PHẦN G: Pha 6, mở rộng lĩnh vực (mỗi lĩnh vực một nhánh `phase-6-<tên>`)

- G1. Lĩnh vực: Hình sự, Hàng hải và hai lĩnh vực tố tụng (tố tụng dân sự, tố tụng hình sự, nếu đúng là hai
  lĩnh vực tôi đã nêu; không chắc thì hỏi tôi). Với mỗi lĩnh vực, kiểm kê văn bản có trong `DATA/`. Thiếu văn bản
  thì ghi danh sách cần bổ sung, KHÔNG điền từ trí nhớ và KHÔNG viết tool.
- G2. Với lĩnh vực đủ dữ liệu: tìm các Điều có tính toán xác định được (thời hạn, thời hiệu, khung hình phạt),
  rồi đề xuất danh sách tool, mỗi tool gồm công thức, căn cứ nguyên văn, ví dụ số, dữ kiện cần hỏi, ca bị chặn.
  Ghi thành mục `PENDING` trong `approvals.md`. Ứng viên gợi ý (chưa đối chiếu): thời hạn kháng cáo, thời hiệu
  khởi kiện (BLDS Điều 429 có trong dữ liệu); Hình sự chỉ tra cứu khung hình phạt.
- G3. Chỉ viết tool cho mục `APPROVED`, theo khuôn Pha 2 (schema, kiểm tra bằng code, hỏi lại, kết quả có điều
  kiện nếu thiếu rule điều kiện), qua validator, đăng ký vào đồ thị theo bảng.
- G4. Mỗi lĩnh vực có bộ golden và held-out riêng, tạo TRƯỚC khi chạy; ghi router có nhận ra đúng lĩnh vực không.
- G5. Mục `PENDING` hoặc thiếu dữ liệu: ghi `future_work.md`, không chặn các phần khác.

## PHẦN 3b: Hỗ trợ điền biểu mẫu (thêm 2026-10-20; sau Phần G, trước Phần H)

- Chờ file `chunk.json` (mẫu số luật lao động) của chủ dự án. Đọc toàn bộ file, đề xuất ánh xạ trường, CHƯA index; chờ duyệt.
- Sửa lỗi file đệm vector dùng chung (`embeddings_output/embeddings.npy`) trước khi index; index vào collection RIÊNG
  (ví dụ `legal_forms`) để không đổi kết quả tìm kiếm của các bộ câu hỏi cũ.
- Tool "tra biểu mẫu" trong bảng đăng ký tool của agent; hướng dẫn điền chỉ lấy từ chữ trong mẫu, qua validator.
- Bộ câu hỏi và held-out riêng, tạo trước khi chạy. Không có file kịp thì chuyển sau Phần H (ghi `future_work.md`).

## PHẦN H: Kết thúc

- H1. DỪNG sửa code. Chạy đánh giá đầy đủ ĐÚNG MỘT LẦN cho mọi bộ (cũ và mới). Báo bảng so sánh với Pha 1,
  `numbers_grounded` cũ và v2, `doc_name_valid`, in-sample so với held-out, nhóm `needs_review` tách riêng,
  model thật, token, thời gian. Không sửa code theo kết quả; nếu phải sửa, ghi rõ và tạo held-out mới.
- H2. Tạo lại bundle sao lưu (`git bundle create`, chỉ ở máy), gắn tag final, nhắc tôi copy sang ổ khác.
- H3. Viết `docs/final_report_notes.md`: đã làm gì (theo từng pha), số liệu chính, hạn chế (model qua endpoint
  trung gian, kết quả dao động giữa các lượt, rule chưa có chuyên gia pháp lý xác nhận, các ca "chưa hỗ trợ",
  tên văn bản chưa đối chiếu nguồn chính thức), danh sách mục `PENDING`/`REJECTED`, hướng phát triển.
- H4. Hỏi tôi có push nhánh nào lên remote không.
