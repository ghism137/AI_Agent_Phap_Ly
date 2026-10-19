# Quyết định của chủ dự án

Ghi lại các quyết định đã chốt để các phiên làm việc sau không phải hỏi lại.
Kế hoạch tổng thể: `docs/agent_plan.md`. Quy tắc chung: `AGENTS.md` (luôn ưu tiên).
Cách chạy và vận hành: `docs/run.md`.

## 2026-10-16 — Trước Pha 0

### D1. LLM chính thức là Groq
- Code chạy Groq (`be/llm/groq.py`), nên coi Groq là chính thức.
- Xóa `tests/test_gemini.py` mồ côi, không khôi phục `llm/gemini.py`.
- AGENTS.md và `rag/README.md` được cập nhật trong một commit chỉ sửa tài liệu, để chủ dự án duyệt.

### D2. Sửa `test_rag` bằng cách cập nhật test, giữ nguyên hành vi
- Mock thiếu trường `answer` (schema đổi ở commit `b727c2d`). Thêm vào mock, không đổi `render_answer`.
- Phần `answer` do LLM viết hiện chưa được kiểm chứng. Lỗi "120 ngày" (con số không có trong trích đoạn)
  được đưa vào bộ câu hỏi vàng (ca `L04`) như một ca **đã biết là sai ở baseline**, không giấu khỏi số liệu.
  **Pha 3 phải làm ca này chuyển sang đạt.**

### D3. Bộ câu hỏi vàng chạy với dịch vụ thật, có điều kiện
- Chỉ dùng câu hỏi mẫu tự soạn, không dùng dữ liệu người dùng thật.
- Chạy baseline đầy đủ **một lần**, lưu kết quả vào file để so sánh.
- Có retry/backoff khi chạm giới hạn Groq; temperature thấp nhất có thể (hiện là 0).
- Có chế độ chạy tập con (`--ids`, `--category`) để kiểm tra nhanh khi phát triển.
- Báo cáo số lần gọi API đã dùng.

### D4. Trợ cấp thôi việc / mất việc, bảo hiểm, phép năm
**Pha 2 (làm ngay):**
- Bỏ mọi giá trị mặc định ngầm. `years_with_employer` của phép năm thành tham số bắt buộc, thiếu thì hỏi lại.
- Dữ kiện **thực tế** (thâm niên, lương, loại hợp đồng, lý do chấm dứt chọn từ danh sách đóng):
  agent hỏi thẳng người dùng.
- Không hỏi người dùng **kết luận pháp lý** ("bạn có được trợ cấp không?") và không để LLM tự quyết `eligible`.
- Khi chưa có rule xác định điều kiện hưởng: tool trả kết quả **có điều kiện** — số tiền "nếu đủ điều kiện
  theo Điều 46/47", `eligible` ở trạng thái chưa xác định; câu trả lời nói rõ điều đó, trích căn cứ từ RAG,
  không khẳng định đã được hưởng.
- Tỷ lệ đóng bảo hiểm: không bắt người dùng nhập. Đưa vào bảng cấu hình có nguồn luật và ngày hiệu lực,
  chờ xác nhận ở Pha 2b.

**Pha 2b (tách riêng, trước khi viết code):**
- Rule xác định `eligible` (ánh xạ lý do chấm dứt → điều kiện hưởng) và bảng tỷ lệ bảo hiểm:
  chỉ liệt kê đề xuất kèm Điều/Khoản căn cứ để chủ dự án duyệt. **Chưa duyệt thì không viết rule.**

### D5. Quy trình Git
- Mỗi pha một nhánh tách từ `mainV3` (`phase-0`, `phase-1`, ...).
- Được push **nhánh** lên remote `dacs` (https://github.com/tupeueong/Dacs) để duyệt.
- Không push thẳng vào `mainV3`, không force push, không tự merge.
- Trước khi push: kiểm tra `.gitignore`, bảo đảm không có `.env`, khóa API hay dữ liệu người dùng trong commit.

### D6. Tách `rag/prompt.py` (đang 452 dòng, vượt giới hạn 300)
- Chỉ tách `SYSTEM_INSTRUCTION` ra file riêng **khi pha đó thật sự phải sửa prompt**.
- Làm thành một commit refactor thuần, không đổi nội dung, kèm test chứng minh chuỗi prompt giống hệt trước.
- Thay đổi hành vi làm ở commit khác. Pha không cần sửa `prompt.py` thì không đụng vào.

## 2026-10-16 — Sau khi duyệt Pha 0

### D7. `tool_router` xét cả câu `legal_question`
- Baseline: router chỉ gán `legal_tool` cho 3/10 câu cần tính toán, nên nhãn này không đủ làm cổng.
- `tool_router` xét cả câu `legal_question`. LLM chọn tool theo JSON schema, có phương án "không cần tool".
- Nhãn `legal_tool` của router chỉ còn là tín hiệu tham khảo, không phải cổng duy nhất.
- Bộ câu hỏi vàng đo thêm tỷ lệ gọi tool **nhầm** trên câu tra cứu (chỉ số `tool_not_misused`),
  đo cùng với "chọn đúng tool". Tra cứu thuần không được bị đẩy vào tool.

### D8. Tên văn bản chính thức: bảng ánh xạ, không đổi schema
- `doc_name` trong metadata là tên file (ví dụ `VBPLHN2026`), khiến LLM suy diễn sai
  ("Bộ luật Lao động năm 2026", "Nghị định 52/2026/NĐ-CP").
- **Không** đổi schema, **không** index lại. Làm bảng ánh xạ `doc_name` → tên văn bản chính thức,
  áp dụng khi dựng prompt và khi Validator kiểm tra tên văn bản.
- Chỉ **đề xuất** tên chính thức kèm bằng chứng trích từ dòng tiêu đề trong chính file dữ liệu, rồi chờ
  chủ dự án xác nhận **từng dòng**. Không tự suy diễn hay điền tên từ trí nhớ.
- Làm ở **đầu Pha 3** (Validator cần danh sách tên hợp lệ).
- Thêm chỉ số mới bắt lỗi bịa tên văn bản: tên văn bản nêu trong câu trả lời phải thuộc bảng ánh xạ.
  Đây là chỉ số **mới**; không sửa lại baseline cũ.

### D9. Đóng băng script đánh giá
- `be/eval/run_eval.py` đóng băng: không sửa cách chấm trừ khi chủ dự án đồng ý. So sánh giữa các pha
  phải dùng đúng cách chấm đã dùng cho baseline.
- Nếu buộc phải sửa: giữ cả số cũ và số mới trong file kết quả (như `summary_before_rescore`).
- Từ lần chạy sau, file kết quả lưu nội dung chunk Top 5 để `citation_valid` chấm lại được offline.
  Không chạy lại baseline chỉ vì việc này.
- "12 tháng = 1 năm" và chuẩn hóa số đầy đủ thuộc Pha 3.
- Các thay đổi đã được duyệt sau baseline (không đổi cách chấm của chỉ số cũ): lưu nội dung chunk,
  thêm chỉ số `tool_not_misused` (D7). Chỉ số tên văn bản (D8) thêm ở Pha 3.

### D10. Tài liệu
- `agent_plan.md` được đưa vào `docs/` trong một commit riêng.
- Lệnh bật Qdrant (`docker start legal-qdrant`) được ghi trong `docs/run.md`.

### D11. Bản an toàn và nhánh (2026-10-16, chờ xác nhận một phần)
- Nhánh `phase-0` trên GitHub đã bị xóa theo yêu cầu (mức (a)); nhánh ở máy giữ nguyên.
- Bản an toàn là `mainV3` / `dacs/main` tại commit `d2a8d36`; quay về bằng `git checkout mainV3`.
- Chủ dự án muốn làm xong 7 pha rồi mới gộp. Vì vậy các nhánh **xếp chồng**: `phase-1` tách từ `phase-0`, ...
  (thay cho "mỗi pha tách từ `mainV3`" ở D5). **Đã xác nhận (2026-10-17): không push lên GitHub.** Chưa xác nhận:
  có gắn tag `stable-before-agent` vào `d2a8d36` không.

## 2026-10-16 — Duyệt kế hoạch Pha 1

### D12. Viết lại câu nối tiếp
- Kiểm tra "có căn cứ" cho con số và mốc thời gian chỉ tính tin của **người dùng** (câu hiện tại và tin user
  trong history). Số chỉ có trong tin assistant là không có căn cứ (assistant có thể từng nêu sai).
- `rejected_ungrounded` hoặc `llm_error`: dùng nguyên văn "câu user trước đó + câu hiện tại"; không có tin user
  trước đó thì dùng câu hiện tại. Trường `fallback` ghi rõ cách nào đã dùng.
- Câu nối tiếp và câu trả lời cụt bổ sung nằm ở file riêng `be/eval/golden_followup.json`; không sửa
  `golden.json`. Báo cáo hai file tách biệt.
- Gửi history tới Groq: tối đa 6 tin, đã cắt khối căn cứ, giới hạn độ dài mỗi tin; không ghi history vào log
  hay file kết quả eval, ngoài các câu hỏi mẫu của bộ câu hỏi vàng.
- Kiểm tra từ ngữ: bỏ qua từ nối và từ chức năng; ngưỡng ban đầu 90%, chỉnh dựa trên `golden_followup.json`.
  Báo cáo tỷ lệ bị chặn và liệt kê ca bị chặn nhầm để chủ dự án xem trước khi chốt ngưỡng.
- Chạy đánh giá đầy đủ cuối Pha 1; trong lúc phát triển chỉ chạy tập con.
- Thay đổi script đánh giá đi kèm (không đổi cách chấm, đã kiểm chứng số baseline giữ nguyên): tùy chọn
  `--golden`, lưu thông tin viết lại của câu mẫu, và `eval/rewrite_report.py` (phân tích ngưỡng offline).

## 2026-10-17 — Đổi LLM chính

### D13. LLM chính là `gpt-5.6-sol` qua endpoint tương thích OpenAI (thay D1)
- Lý do: Groq gói miễn phí giới hạn 200.000 token/ngày (khoảng 40 lần gọi), làm hỏng vòng đánh giá thứ hai của
  Pha 1 và làm chatbot tạm lỗi; trên Groq, `gpt-oss-20b` coi phần lớn câu cụt là câu độc lập.
- Chủ dự án chọn model `gpt-5.6-sol`, cấu hình `BASE_URL`, `API_KEY`, `MODEL` trong `be/.env`. Adapter
  `be/llm/openai_compat.py`; `be/llm/groq.py` được giữ để quay lại.
- Endpoint là dịch vụ trung gian của bên thứ ba (không phải máy chủ chính thức của nhà cung cấp model). Câu hỏi,
  lịch sử hội thoại và đoạn luật truy xuất được gửi tới đó; chủ dự án đã yêu cầu rõ việc này.
- Baseline trong `be/eval/results/baseline.json` được đo trên Groq; số đo trên model mới không so trực tiếp được.
- Chưa push lên GitHub (giữ theo D11: không push cho tới khi chủ dự án nói khác).

## 2026-10-17 — Đóng Pha 1

### D14. Ngưỡng phủ từ của câu viết lại: 0.75 (thay 0.9 ở D12)
- Đo trên `golden_followup.json` với `gpt-5.6-sol`: ở 0.9 có 2/12 câu bị chặn, cả 2 đều chặn nhầm (FU01, FU08);
  ở 0.75 không chặn câu nào. Chỉ có 12 mẫu, FU01 nằm sát biên (0.75).
- Kiểm tra con số (chỉ lấy từ tin người dùng) vẫn là lớp chặn chính; kiểm tra từ ngữ là lớp phụ.
- Chạy lại FU01, FU08 sau khi đổi: cả hai được viết lại và chấp nhận; FU01 trích đúng Điều 26.
  Lỗi còn lại không thuộc bước viết lại: LLM tự đặt ví dụ số tiền trong phần giải thích (FU01),
  `invalid_grounding` khi một trích đoạn lệch (FU08) — chuyển sang Pha 3.

## 2026-10-17 — Duyệt Pha 2

### D15. Tool calling với Rule Engine
- Git: không push gì (kể cả tag) cho tới khi xong 7 pha. Tag ở máy `stable-before-agent` = `d2a8d36`.
  Nhánh `phase-2` tách từ `phase-1`, mỗi bước một commit.
- Không sửa công thức rule trong Pha 2. Các lệch đã tìm (`docs/phase2_rule_audit.md`) được tool **chặn** kèm căn cứ
  và đưa vào `docs/phase2b_backlog.md`: tăng ca ban đêm (NĐ 145 Điều 57), phép năm < 12 tháng có thâm niên ≥ 5 năm
  (NĐ 145 Điều 66 K1), vay có lãi (BLDS Điều 466 K5), bảo hiểm (chưa có bảng tỷ lệ).
- Bỏ mặc định ngầm: `years_with_employer`, `night` bắt buộc; `annual_rate` chỉ dùng khi người dùng nói có thỏa thuận.
- Lãi chậm trả: hỏi khoản vay có lãi không và có thỏa thuận lãi suất không. Lãi suất "15%"/"15" được code chuẩn hóa
  thành 0.15; "0.15" hoặc lãi theo tháng là mơ hồ, phải hỏi lại. Vượt trần: cảnh báo bằng %/năm, không tính.
  Ghi "quy ước 365 ngày" trong kết quả. Thêm lựa chọn "không phải khoản vay" (Điều 357 áp dụng cho mọi nghĩa vụ trả tiền).
- Đặt cọc: hỏi có thỏa thuận riêng không; có thì không tính, chỉ trả căn cứ Điều 328.
- Trợ cấp thôi việc / mất việc: kết quả có điều kiện, `eligible` = chưa xác định; lý do chấm dứt là dữ kiện chọn từ
  13 khoản Điều 34; lương phải là lương bình quân 06 tháng liền kề.
- `tool_router` xét cả `legal_question` và `legal_tool`; LLM chỉ chọn tool và chép nguyên văn dữ kiện; code kiểm tra
  và thử lại một lần khi LLM chép sai/mơ hồ; lỗi đơn vị/khoảng giá trị thì hỏi người dùng ngay.
  `reasoning_effort` = `none` (mức thấp nhất endpoint nhận), temperature 0.
- Câu trả lời của tool do code dựng (không gọi LLM để diễn giải), căn cứ lấy từ `legal_bases` của rule.
- Bộ câu hỏi riêng `be/eval/golden_tools.json`; `golden.json` và cách chấm cũ giữ nguyên; thêm chỉ số `decline_correct`.

## 2026-10-18 — Kiểm soát model

### D16. Model được yêu cầu và model thật
- Nhà cung cấp: dịch vụ trung gian của bên thứ ba, endpoint tương thích OpenAI tại host `gpt.teamsoclo.site`
  (không phải máy chủ chính thức của nhà phát triển model). Khóa API chỉ nằm trong `be/.env`.
- Model yêu cầu trong cấu hình (`MODEL`): `gpt-5.6-sol`.
- Model thật quan sát được:
  - 2026-10-17: gửi `reasoning_effort="minimal"` bị từ chối với thông báo nhắc tới model **`gpt-5.6-luna`**
    → ít nhất lúc đó yêu cầu `gpt-5.6-sol` được chuyển sang một model khác.
  - 2026-10-18: cùng yêu cầu được chấp nhận; trường `model` trong phản hồi là `gpt-5.6-sol`.
    Danh sách `/models` cũng đổi (thêm `gpt-6-luna`, `gpt-6-astra`).
  - Kết luận: dịch vụ đổi định tuyến theo thời gian; trường `model` có thể chỉ lặp lại tên được yêu cầu, nên
    **không chứng minh được model thật phía sau**.
- File kết quả cũ: mọi file trong `be/eval/results/` chỉ ghi tên model **cấu hình** (`model`), không file nào ghi model
  trả về. Baseline và các lần chạy ngày 16/10 là Groq `openai/gpt-oss-20b`; Pha 1 và Pha 2 cấu hình `gpt-5.6-sol`.
- So sánh bị ảnh hưởng: baseline (Groq) với Pha 1/2 khác model (đã biết, D13); Pha 1 (17/10) với Pha 2 (18/10)
  **không bảo đảm** cùng model thật, nên chênh lệch có thể một phần do model chứ không chỉ do code.
- Từ nay: adapter ghi trường `model` của mọi phản hồi (`served_models` trong file kết quả) và dừng cả lượt eval
  (`ModelMismatchError`, không retry, không fallback) nếu khác `MODEL`. Giới hạn: chỉ bắt được khi dịch vụ báo đúng.

### D17. Đồ án học tập: giữ endpoint trung gian, ghi rõ model của từng số liệu (2026-10-19)
- Đây là đồ án môn học: không có người dùng thật, không có dữ liệu người dùng thật, không có ngân sách trả phí.
  Dùng endpoint trung gian hiện tại (host `gpt.teamsoclo.site`, model cấu hình `gpt-5.6-sol`) đến hết đồ án.
- Model thật phía sau có thể thay đổi (D16), nên mọi file kết quả eval ghi `model` (cấu hình), `served_models`
  (trường `model` trong phản hồi) và `fingerprint` (dấu vân tay), để báo cáo đồ án nêu được từng số liệu do model
  nào tạo ra. `ModelMismatchError` giữ nguyên.
- Dấu vân tay: `be/eval/fingerprint.json`, 6 câu rõ ràng có đáp án cố định (chọn tool, dữ kiện đã chuẩn hóa,
  trạng thái), chạy trước mỗi lượt eval. Lệch thì cảnh báo to ở đầu báo cáo và trong file kết quả, không chặn.
- Eval dừng trước khi chạy nếu thiếu Qdrant, collection rỗng, `.env` sai hoặc LLM không gọi được.
- Chỉ số mới `refusal_correct_strict`: như `refusal_correct` nhưng trạng thái `error` không tính là từ chối đúng.

**Hạn chế (dùng cho báo cáo đồ án):**
> Hệ thống dùng một dịch vụ trung gian tương thích OpenAI (không phải API chính thức của nhà phát triển model) vì đồ án
> không có ngân sách. Tên model được yêu cầu là `gpt-5.6-sol`, nhưng dịch vụ có thể định tuyến sang model khác mà không
> báo trước; trong quá trình làm, một thông báo lỗi từng nhắc tới `gpt-5.6-luna`. Trường `model` trong phản hồi chỉ là
> thông tin do dịch vụ tự khai, không chứng minh được model thật. Vì vậy mỗi kết quả đánh giá đều ghi kèm tên model
> cấu hình, tên model do dịch vụ trả về và kết quả một bộ câu "dấu vân tay" cố định; các so sánh giữa những lần chạy
> khác ngày chỉ có giá trị tham khảo. Ngoài ra, LLM cho kết quả không hoàn toàn ổn định dù nhiệt độ bằng 0, nên chênh
> lệch một vài câu giữa hai lần chạy không đủ để kết luận.

## 2026-10-19 — Pha 2b (gói gọn để nộp đồ án)

> Các kết luận pháp lý dưới đây do **một trợ lý AI đối chiếu sơ bộ với nguồn thứ cấp, không phải luật sư**;
> **chưa có chuyên gia pháp lý xác nhận**. Phạm vi Pha 2b được cắt vì hạn nộp đồ án; không đổi rule nên không cần
> bộ held-out mới cho 2b. Chi tiết và trích nguyên văn: `docs/phase2b_backlog.md`; việc hoãn: `docs/future_work.md`.

### D18. Quyết định Pha 2b (không viết hay sửa rule)
- B1: công thức ca đêm M + 0,3 + 0,2 × D và bảng 2,0 / 2,1 / 2,7 / 3,9 đã được đối chiếu và khớp nguồn. Chưa viết
  rule; tool tiếp tục chặn ca đêm. Câu hỏi "có tăng ca ban ngày trước đó không" (chỉ ngày thường): future work.
- B2: công thức (ngày phép + ngày thâm niên) / 12 × số tháng (6 tháng, thâm niên 5 năm = 6,5 ngày) đã được đối chiếu
  và khớp. Không thấy quy tắc làm tròn trong đoạn đã trích: khi viết rule sẽ để nguyên số thập phân. Chưa viết rule.
- B3: phần (b) hợp lý (1.479.452,05 đ tính đúng); phần (a) không làm. Cả B3 vào future work; tool tiếp tục chặn vay
  có lãi. Xử lý "trừ trường hợp có thỏa thuận khác" như đặt cọc: future work.
- B4: không bổ sung văn bản, không điền tỷ lệ từ trí nhớ; giữ "chưa có bảng tỷ lệ đã duyệt".
- B5: bảng ánh xạ 13 khoản Điều 34 đúng, kèm ngoại lệ Điều 40, 41, 46 K2 (backlog). "Đủ điều kiện hưởng lương hưu":
  để "chưa xác định", không hỏi người dùng kết luận pháp lý, không để LLM quyết.
- B6: giữ hằng số 20%/năm (BLDS Điều 468 K1); mức này có thể được điều chỉnh theo luật, đây là giả định theo văn bản
  trong dữ liệu. Không làm bảng cấu hình có ngày hiệu lực.
- B7: chỉ hỏi MỘT con số bình quân như hiện nay; nhập 6 tháng để code tự tính là future work.
- B8: duyệt (sơ bộ) ba dòng của `be/config/official_doc_names.json`; chủ dự án đối chiếu với bảng tiêu đề `.docx`.
  Module `be/rag/doc_names.py` sẽ được Validator dùng ở Pha 3 để kiểm tra tên văn bản; Pha 2b **không** dựng validator.

### D19. Sửa đáp án bộ held-out ngày 2026-10-19 (không sửa `question`, không đổi cách chấm)
Số liệu cũ giữ nguyên trong các file kết quả `p2final_heldout`, `p2perf_heldout`.
- H12: basis trước "Thiếu số tháng làm việc trong năm (BLLĐ Điều 113 K2)" → sau: BLLĐ Điều 113 K1, đáp án hợp lý 12 ngày;
  thêm `needs_review`. Lý do: Điều 113 K2 chỉ áp dụng khi chưa đủ 12 tháng. `expect` (hỏi lại `worked_months`) giữ nguyên.
- H20: basis trước "NĐ 145 Điều 66 K1: chưa đủ 12 tháng và có thâm niên → chưa hỗ trợ" → sau: chưa hỗ trợ vì cách tính
  khi có nghỉ không lương và thâm niên dài chưa được xác nhận (NĐ 145 Điều 65, 66); thêm `needs_review`. `expect` giữ.
- H19: thêm `review_note` ("Chủ nhật" không chắc là ngày nghỉ hằng tuần). `expect` giữ.
- H11: không sửa. `ask_back_correct` chỉ kiểm **tập con** (`set(expect.missing) <= set(missing)`), nên các trường tool
  hỏi thêm (`debt_type`, `rate_agreed`) không làm sai điểm. H11 là nghĩa vụ trả tiền chậm (Điều 357), không phải vay.
- H03: giữ nguyên (không thêm Điều 360).
- Nhóm `needs_review` nay gồm H03, H07, H09, H10, H12, H17, H20 (7 câu); nhóm chính 13 câu.

## 2026-10-19 — Duyệt Phần B (Pha 3, Legal Validator). Kế hoạch gốc: `docs/agent_plan_full.md`

### D20. Quyết định trước khi làm Phần B
1. Validator phát hiện con số không có nguồn **hoặc** tên văn bản không thuộc bảng `doc_names`: dùng cách (c), trả
   "chưa đủ căn cứ" kèm các trích dẫn hợp lệ, không gọi thêm LLM, **không sửa chữ do LLM viết**.
2. Endpoint của cờ `USE_GRAPH` (Phần C) là `/api/chat`.
3. C9 đã xong ở `75c5356`; `phase-3` chứa commit này (kiểm tra bằng `git branch --contains`), không cherry-pick.
4. Tạo `docs/progress.md` và `docs/approvals.md`; chỉ chủ dự án đổi trạng thái trong `approvals.md`.
   Tag ở máy (không push): `phase0-ok` = `8ff045f`, `phase1-ok` = `f44415a`, `phase2-ok` = `75c5356`,
   `phase2b-ok` = `f1c2b3c`.
5. Thời gian thoải mái: làm đủ, có kiểm chứng.
6. Validator chạy cả nhánh tool. Số trong `tool_call.display` và quy ước tính (ví dụ "quy ước 365 ngày") không bị coi
   là số không có nguồn. `validator_false_block` trên `golden_tools` phải bằng 0; khác 0 thì sửa validator, không sửa
   `golden_tools`. Mỗi lần sửa validator vì một ca: ghi ca nào, lý do vào mục D21 (nhật ký bên dưới).
- Trung thực số liệu: H03, H05, H17 và các ca của `golden_tools` đã được dùng để thiết kế validator nên coi là "đã xem".
  Trước lượt eval cuối Phần B, tạo bộ held-out mới `be/eval/golden_heldout_validator.json` (chỉ để ĐO). Báo
  `validator_false_block` / `validator_miss` trên (a) `golden_tools`, (b) `golden_heldout` cũ (đã xem),
  (c) `golden_heldout_validator` (chưa xem). (c) kém rõ rệt so với (a) thì nêu thẳng, không chỉnh tiếp theo (c);
  sửa nhiều lần vì (c) thì ghi lại và tạo held-out mới nữa.
- Eval cuối Phần B chạy đúng một lần, có kiểm tra dịch vụ trước khi chạy; báo số lần gọi LLM, token, thời gian, model thật.

### D21. Nhật ký sửa validator theo ca (Phần B)
(Mỗi dòng: ngày, ca, bộ câu hỏi, sửa gì, lý do.) Phát hiện bằng chạy lại validator offline trên câu trả lời đã lưu.
- 2026-10-19, L07 (`golden.json`) và N02 (`golden_tools`): tên văn bản bị bắt vượt qua cuối câu ("Bộ luật Hình sự. -
  Người dưới 14") → dừng nhận diện tên khi gặp dấu kết câu.
- 2026-10-19, L07 (`golden.json`): "khoản 2" bị coi là không có nguồn vì đoạn luật đánh số "2.[6] …" → dòng "N." hoặc
  "N.[chú thích]" trong đoạn được trích tính là "khoản N".
- 2026-10-19, T04, C05 (`golden_tools`, `golden.json`) và H10 (`golden_heldout`, đã xem): câu do code viết nhắc "Điều
  46/47 Khoản 1" nhưng căn cứ của rule thiếu Khoản 1 → thêm "Khoản 1 Điều 46/47" vào căn cứ của tool (đúng điều khoản
  quy định điều kiện hưởng), không đổi số tiền.
- Diễn giải "đoạn được trích" = toàn bộ nội dung chunk có ít nhất một trích dẫn hợp lệ (không chỉ câu trích). Ví dụ F03:
  "05 ngày" có trong NĐ 145 Điều 8 K1 điểm b được trích, chỉ số cũ (chỉ so câu trích) báo nhầm.
- 2026-10-19, L04 (`golden.json`, chạy thử có LLM): LLM viết hai ký tự "\" "n" thay cho xuống dòng trong câu trích
  nhiều dòng, nên câu trích đúng chữ bị coi là không nguyên văn → kiểm tra nguyên văn (B1) đọc "\n" dạng chữ là xuống
  dòng; mọi khác biệt khác vẫn bị loại. Có thể là một nguyên nhân lớn của `invalid_grounding` từ Pha 1.
- 2026-10-19, F05 (`golden.json`): `numbers_grounded_v2` (chỉ số mới) bỏ qua ký hiệu liệt kê giữa dòng "(3)".
- **Sau lượt eval cuối Phần B** (đo trên commit `07844ae`; số liệu báo cáo là số đo được, không chạy lại):
  - FU13 (`golden_followup`, in-sample): "khoản 20% tiền lương" bị hiểu là Khoản 20 → tham chiếu Điều/Khoản không được
    theo sau bởi đơn vị (%, đồng, ngày…); nhờ vậy "20%" được kiểm tra như con số.
  - V10 (`golden_heldout_validator`, **nhóm c, chưa xem trước đó**): số Điều trong đoạn được trích ("các điều 123, 134")
    bị xóa khỏi kho đối chiếu → kho đối chiếu giữ cả chữ số trong tham chiếu. **Đây là sửa theo một ca của nhóm (c)**:
    từ nay `golden_heldout_validator.json` coi là "đã xem"; trước lượt đo tiếp theo phải tạo bộ held-out validator mới.
  - Chỉ số `validator_miss` (mới): chỉ tính trên `answered`/`tool_result` như `numbers_grounded`; lượt đầu tính nhầm cả
    câu hỏi lại và câu từ chối (do code viết từ mô tả tool). Đã tính lại offline từ bản ghi, không gọi LLM.
  - Xác nhận bằng chạy lại validator offline trên câu trả lời của lượt eval: FU13, V10 qua; FU07 (con số 120 không có
    trong Điều 36 K2 được trích) vẫn bị chặn đúng; không phát sinh ca chặn nhầm mới.

## Hợp đồng dữ liệu cho các pha sau (do bộ câu hỏi vàng đặt ra)
Script `be/eval/run_eval.py` đọc các trường sau từ kết quả `RagPipeline.answer`. Pha 2 được đổi tên,
nhưng phải cập nhật `be/eval/golden.json` và script trong cùng thay đổi:
- `status == "tool_result"` kèm `tool_call = {"name": "<lĩnh_vực>.<tool>", "inputs": {...}, "output": <kết quả rule>}`.
- `status == "need_more_info"` kèm `missing = [<tên tham số>, ...]` (lý do chấm dứt: `termination_reason`).
- Pha 1: `RagPipeline.answer` nhận tham số `history`; script tự truyền khi chữ ký hàm có tham số này.

> Các quyết định từ D22 trở đi: `docs/decisions_2.md`.
