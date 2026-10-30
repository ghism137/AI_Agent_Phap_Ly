# Trợ lý pháp luật Việt Nam (RAG + Rule Engine + Agent LangGraph)

Đồ án môn học: chatbot tra cứu pháp luật Việt Nam (lao động, dân sự, hình sự, tố tụng...). Câu trả lời dựa trên
đoạn luật **truy xuất từ dữ liệu**, trích dẫn nguyên văn; phép tính pháp lý (làm thêm giờ, trợ cấp, lãi chậm trả,
tiền cọc...) do **rule viết bằng code** thực hiện; **validator** kiểm tra con số, tên văn bản, số Điều/Khoản trước khi
trả lời; **agent LangGraph** tách câu nhiều ý, hỏi lại khi thiếu dữ kiện rồi chạy tiếp.

> ⚠️ **Chỉ mang tính tham khảo, không thay thế tư vấn pháp lý.** Rule chưa được chuyên gia pháp lý xác nhận.
> Đây là bản thử nghiệm: đừng nhập thông tin cá nhân; câu hỏi được gửi tới dịch vụ AI bên ngoài để trả lời.
>
> 📋 **Đọc trước khi dùng:** [Khả năng và hạn chế còn tồn đọng](docs/han_che.md): phạm vi dữ liệu, giới hạn của agent,
> tool, tra cứu, validator và biểu mẫu.

## Tính năng

| # | Tính năng | Hệ thống làm gì | Ví dụ câu hỏi |
|---|---|---|---|
| 1 | Tra cứu có trích dẫn | Tìm 20 đoạn luật gần nhất trong Qdrant, xếp lại lấy 5 đoạn tốt nhất, LLM trả lời **chỉ từ 5 đoạn đó**; mỗi ý kèm trích nguyên văn, tên văn bản, Điều/Khoản | "Người lao động được đơn phương chấm dứt hợp đồng khi nào?" |
| 2 | Tính toán pháp lý bằng rule | LLM chỉ chọn phép tính và chép nguyên văn dữ kiện người dùng nói; code tính bằng `Decimal`, kèm căn cứ Điều/Khoản | "Lương giờ 50.000 đ, tôi làm thêm 3 giờ ngày Chủ nhật được bao nhiêu?" |
| 3 | Hỏi lại khi thiếu dữ kiện | Thiếu dữ kiện thì hỏi đúng ô còn thiếu; người dùng trả lời thì hệ thống chạy tiếp từ chỗ dừng (cùng `thread_id`) | "Tôi bị cho nghỉ việc, được trợ cấp bao nhiêu?" → hỏi số tháng làm việc, lương bình quân… |
| 4 | Từ chối có lý do | Ca nằm ngoài phạm vi rule: nói rõ chưa hỗ trợ, kèm căn cứ; không tự đoán | "Tính tiền làm thêm ban đêm" → chưa hỗ trợ (BLLĐ Điều 98) |
| 5 | Câu hỏi nhiều ý | Tách tối đa 3 ý con, mỗi ý tính hoặc tra riêng, ghép lại bằng code | "Thử việc tối đa bao lâu và lương thử việc tính thế nào?" |
| 6 | Câu hỏi nối tiếp | Viết lại "còn … thì sao?" thành câu đầy đủ theo lịch sử hội thoại | "Còn với hợp đồng xác định thời hạn thì sao?" |
| 7 | Kiểm tra trước khi trả lời | Mọi con số, tên văn bản, số Điều/Khoản phải có trong đoạn được trích; sai thì thay bằng "chưa đủ căn cứ"; hỏi Điều không tồn tại thì báo ngay | "Điều 500 Bộ luật Lao động quy định gì?" |
| 8 | Biểu mẫu (tắt mặc định) | Tìm mẫu theo tên/nhu cầu, xem toàn văn, sao chép, tải DOCX gốc; liệt kê ô cần điền và hướng dẫn trích nguyên văn; **không điền hộ** | "Cho tôi xem hợp đồng lao động giúp việc gia đình" |
| 9 | Giao diện web | Hiện tiến trình từng bước (SSE), nguồn trích dẫn, thẻ kết quả rule, ô điền dữ kiện thiếu, lịch sử hội thoại trên trình duyệt, chọn model chính/dự phòng | — |
| 10 | Hiểu câu hỏi (bật mặc định từ 30/10; tắt bằng `QU_ENABLED=0`, riêng Q5 bằng `QU_MULTIQUERY=0`) | Q1 nêu "Điều X văn bản Y" → lấy thẳng Điều đó, bỏ rerank; Q2 nối thuật ngữ luật vào từ đời thường; Q3 nhận "hỏi mẫu" kể cả sai chính tả (từ khóa → embedding → LLM vùng xám); Q4 chủ đề đã biết là thiếu dữ liệu → báo ngay; Q5 multi-query + RRF. Chi tiết: [docs/bao_cao_query_understanding.md](docs/bao_cao_query_understanding.md) | "Nghỉ phép năm được mấy ngày?" → tìm kèm "nghỉ hằng năm" |

### Các phép tính (`be/rules/`)
| Phép tính | Căn cứ | Tính được | Từ chối ("chưa hỗ trợ") |
|---|---|---|---|
| Tiền lương làm thêm giờ | BLLĐ Điều 98 | Ngày thường 150%, nghỉ hằng tuần 200%, lễ/Tết 300% | Làm thêm ban đêm |
| Số ngày nghỉ hằng năm | BLLĐ Điều 113, 114 | 12/14/16 ngày theo điều kiện công việc, chia theo tháng, cộng thâm niên | Chưa đủ 12 tháng **và** có thâm niên ≥ 5 năm |
| Trợ cấp thôi việc | BLLĐ Điều 46; NĐ 145/2020 Điều 8 | 0,5 tháng lương bình quân × số năm tính trợ cấp | — (lý do chấm dứt quyết định có được hưởng) |
| Trợ cấp mất việc làm | BLLĐ Điều 47; NĐ 145/2020 Điều 8 | 1 tháng lương × số năm, tối thiểu 2 tháng | — |
| Lãi chậm trả | BLDS Điều 357, 468 | Lãi đơn, năm 365 ngày, mặc định 10%/năm, trần 20%/năm | Vay có lãi; lãi suất vượt trần |
| Đặt cọc | BLDS Điều 328 | Trả lại cọc / mất cọc / trả gấp đôi | Hai bên có thỏa thuận riêng |
| Tiền đóng bảo hiểm | BLLĐ Điều 168 | **Luôn từ chối**: dữ liệu không có văn bản quy định tỷ lệ đóng | Mọi trường hợp |

## Khả năng và giới hạn theo lĩnh vực

Hệ thống chỉ biết những gì có trong `DATA/` (155 văn bản, 13.196 đoạn đã index). Câu hỏi ngoài dữ liệu không được trả
lời bằng kiến thức riêng của LLM: hệ thống nói "chưa tìm thấy căn cứ trong dữ liệu truy xuất".
Bản rà soát đầy đủ: [docs/han_che.md](docs/han_che.md); danh sách văn bản: [docs/van_ban_ho_tro.md](docs/van_ban_ho_tro.md);
danh sách biểu mẫu: [docs/bieu_mau_ho_tro.md](docs/bieu_mau_ho_tro.md).

| Lĩnh vực | Văn bản / đoạn | Nội dung chính | Tra cứu | Tính toán | Biểu mẫu | Giới hạn do dữ liệu |
|---|---|---|---|---|---|---|
| Lao động | 18 / 2.058 | BLLĐ 2019 (VBHN 2026), 10 nghị định, 6 thông tư, danh mục nghề | Có | 6 phép tính (+ bảo hiểm luôn từ chối) | Có (toàn bộ mẫu thuộc lao động, việc làm, BHXH/BHYT) | Không có Luật BHXH, BHYT, BHTN đã index → không có tỷ lệ đóng bảo hiểm, chế độ hưởng chi tiết |
| Dân sự | 9 / 1.535 | BLDS 2015, 5 nghị định, 3 nghị quyết HĐTP | Có | Lãi chậm trả, đặt cọc | Không | Không có luật chuyên ngành (hôn nhân và gia đình, đất đai, nhà ở…) → các câu thừa kế, ly hôn, nhà đất chỉ dựa vào BLDS |
| Hình sự | 32 / 1.775 | BLHS (VBHN), 18 nghị quyết HĐTP, 9 công văn TANDTC, 3 nghị định | Có | Không | Không | Không xác định khung hình phạt hay mức án; nhiều văn bản là hướng dẫn nghiệp vụ của Tòa án |
| Hàng hải | 55 / 4.497 | Bộ luật Hàng hải (VBHN), 26 nghị định, 23 thông tư, 5 quyết định | Có | Không | Không | Nhiều đoạn nhất nhưng 269 đoạn không có số Điều nên không được dùng làm trích dẫn; tên văn bản hiển thị dạng mã file |
| Tố tụng dân sự | 12 / 1.298 | BLTTDS, 6 nghị quyết, pháp lệnh, 2 thông tư, 2 văn bản hướng dẫn | Có | Không | Không | Không tính thời hạn kháng cáo, án phí; không có mẫu đơn khởi kiện |
| Tố tụng hình sự | 29 / 2.033 | BLTTHS, 19 thông tư, 5 nghị định, 3 nghị quyết, pháp lệnh | Có | Không | Không | Không tính thời hạn tạm giam, điều tra |
| Lĩnh vực khác | 0 | Hành chính, thuế, doanh nghiệp, đất đai, hôn nhân… | Không | Không | Không | Trả "chưa tìm thấy căn cứ" (mất ~4 phút vì tra 2 lần) |

Giới hạn chung về dữ liệu:
- **Hiệu lực:** mọi đoạn có `status = in_force` theo xác nhận của chủ dự án; chưa có metadata quan hệ sửa đổi/thay thế
  nên hệ thống **không phát hiện** văn bản hết hiệu lực hay mâu thuẫn giữa các văn bản.
- **Tên văn bản:** chỉ 3 văn bản có tên chính thức (BLLĐ 2019, BLDS 2015, NĐ 145/2020; `be/config/official_doc_names.json`,
  chưa đối chiếu nguồn chính thức); 152 văn bản còn lại hiện mã file
  (ví dụ `56_2026_TT-BXD_713655`).
- **Đoạn không có locator:** 571 đoạn không xác định được Điều → không được đưa vào ngữ cảnh trích dẫn.
- **`DATA/word/`** (luật và mẫu dạng Word, chưa theo dõi Git) **không** được index cho tra cứu luật; chỉ 63 file "Mẫu số…"
  được dùng cho tính năng biểu mẫu.

Giới hạn chung về hệ thống:
- Rule chưa có chuyên gia pháp lý xác nhận; validator chỉ đối chiếu chữ và số, không hiểu nghĩa (suy luận sai từ con số
  đúng vẫn có thể lọt).
- Chậm: tra cứu 1,5–3 phút/câu (reranker chạy CPU), tính toán 5–20 giây, biểu mẫu 0,3–30 giây.
- Kết quả có thể khác nhau giữa các lần hỏi dù nhiệt độ 0; model thật sau endpoint trung gian có thể bị đổi.
- Không có lưu trữ phía server: lịch sử chỉ ở trình duyệt; câu đang chờ hỏi lại mất khi khởi động lại backend.
- Chỉ phục vụ một người dùng thử nghiệm; chưa đo tải nhiều người.

## Kiến trúc tóm tắt

```
Trình duyệt (React, fe/) ──SSE /api/chat/stream──► FastAPI (be/api) ──► Agent LangGraph (be/agent)
                                                     │  rewrite → route → split → tool → [hỏi lại] → plan
                                                     │  → tra cứu* → check → synthesize → final_check
   Rule Engine (be/rules, be/legal_tools) ◄──────────┤
   Qdrant + BGE-M3 + reranker (be/retrieval) ◄───────┤
   LLM: endpoint tương thích OpenAI (gpt-5.6-sol) hoặc Groq gpt-oss-20b (dự phòng) ◄─┘
   Validator (be/validator): số, tên văn bản, Điều/Khoản, chữ lạ — chặn câu không có căn cứ
```

Sơ đồ đồ thị đầy đủ (sinh từ mã): [docs/graph.md](docs/graph.md). Quyết định thiết kế: [docs/decisions.md](docs/decisions.md),
[docs/decisions_2.md](docs/decisions_2.md).

## Chạy từ đầu (Windows, PowerShell)

### 1. Yêu cầu
- Python 3.14 (đã thử 3.14.6), Node.js 20+, Docker Desktop.
- Khoảng 8 GB RAM trống (BGE-M3 + reranker chạy trên CPU).

### 2. Cài đặt
```powershell
python -m venv venv
venv\Scripts\python.exe -m pip install -r be\requirements.txt
cd fe; npm install; cd ..
```

### 3. Biến môi trường (KHÔNG commit các file này)
`be/.env` (mẫu, thay bằng giá trị của bạn):
```dotenv
# LLM chính: endpoint tương thích OpenAI
BASE_URL=https://<endpoint-cua-ban>/v1
API_KEY=<khoa-cua-ban>
MODEL=gpt-5.6-sol
# Model dự phòng (tùy chọn): Groq
GROQ_API_KEY=<khoa-groq-cua-ban>
# GROQ_MODEL=openai/gpt-oss-20b
# Qdrant
QDRANT_URL=http://localhost:6333
# QDRANT_API_KEY=
```
`fe/.env` (xem `fe/.env.example`):
```dotenv
VITE_USE_MOCK=false
VITE_API_URL=http://localhost:8000
```
Đổi khóa: sửa `be/.env` rồi khởi động lại backend (client đọc `.env` một lần khi tạo).

### 4. Qdrant và dữ liệu
```powershell
docker compose up -d                  # lần đầu; các lần sau: docker start legal-qdrant
cd be
..\venv\Scripts\python.exe -m ingestion.indexer   # index DATA/ vào collection legal_chunks (chạy lặp lại an toàn)
```
Kiểm tra: `curl http://localhost:6333/collections/legal_chunks` phải thấy khoảng 13.196 điểm.

### 5. Backend
```powershell
cd be
..\venv\Scripts\python.exe -m uvicorn api.main:app --port 8000
```
- **Không dùng `--reload`**: khởi động lại tiến trình làm mất câu đang chờ hỏi lại và phải nạp lại model.
- Agent LangGraph bật mặc định. `USE_GRAPH=0` chạy pipeline một bước cũ (để so sánh):
  `$env:USE_GRAPH = "0"; ..\venv\Scripts\python.exe -m uvicorn api.main:app --port 8000`
- Kiểm tra: http://localhost:8000/api/health trả `"status": "ok"`.

### 6. Frontend
```powershell
cd fe
npm run dev
```
Mở http://localhost:5173. Ô cạnh nút gửi chọn model: **GPT-5.6 Sol (chính)** hoặc **GPT-OSS 20B (Groq, dự phòng)**
khi model chính hết token. Câu demo và thời gian đo: [docs/demo_script.md](docs/demo_script.md).

## API

| Endpoint | Mô tả |
|---|---|
| `GET /api/health` | Qdrant và collection sẵn sàng |
| `GET /api/index-info` | Thông tin collection |
| `POST /api/chat` | `{message, history?, thread_id?, model?: "sol"\|"groq"}` → `answer`, `sources`, `status`, `steps`, `tool`, `missing_fields`, `decline_reason`, `model`, `waiting_for_user`, `form` |
| `POST /api/chat/stream` | Như trên, trả SSE: `step` (từng bước), `done` (cùng nội dung `/api/chat`), `error` |

`status`: `answered`, `tool_result`, `need_more_info` (hỏi lại; gửi câu trả lời với cùng `thread_id` để chạy tiếp),
`tool_declined`, `validation_failed`, `insufficient_context`, `chitchat`; khi bật biểu mẫu thêm `form_form`,
`form_candidates`, `form_ambiguous`, `form_refused`, `form_annex`.

## Biểu mẫu (Phần I, mặc định tắt)

Tra cứu **mẫu trống** đi kèm văn bản (collection riêng `legal_forms`, 198 điểm / 156 khóa mẫu từ `DATA/legal_forms`):
các mục cần điền, ô có hướng dẫn chính thức (trích nguyên văn), ô không có hướng dẫn, nguồn. Câu trả lời do code dựng,
không gọi LLM; **không điền hay soạn văn bản thay người dùng** ("điền giúp" bị từ chối). Mẫu chỉ để tham khảo; hiệu lực
chưa kiểm tra pháp lý. Bật: `FORMS_ENABLED=1` trong `be/.env`; khi tắt, hành vi giống bản `final`.

**Pha 8** (bật theo `FORMS_ENABLED`, tắt riêng bằng `FORMS_PHASE8=0`): hỏi theo tên/nhu cầu, không cần số mẫu; mở bản
đọc toàn văn từ 63 DOCX "Mẫu số…" trong `DATA/word/` (catalog `be/config/phase8_forms.json`, nguồn: NĐ 145/2020,
152/2020, 88/2020, 70/2023, TT 09/2020, 11/2022); sao chép, tải DOCX gốc (`GET /api/forms/{id}/download`, kiểm SHA256).
Giới hạn: mọi mẫu thuộc lao động/việc làm/bảo hiểm; mẫu không có tên rõ (ví dụ "đơn xin nghỉ việc") báo không tìm thấy;
bản đọc HTML không giống trang Word; 1 mẫu có hình/hộp chữ chỉ xem đầy đủ khi tải Word. Chi tiết: `docs/phase8_results.md`.
Index lại (giữ nguyên `legal_chunks`, so checksum trước/sau): `..\venv\Scripts\python.exe -m forms.index`.
Đo: `FORMS_ENABLED=1 python -m eval.run_forms --golden golden_forms.json --out <tên>`; `--misused` (offline).
Khôi phục: [docs/rollback_forms.md](docs/rollback_forms.md); thiết kế: [docs/form_map.md](docs/form_map.md).

## Test và đánh giá (chạy trong `be/`)

```powershell
..\venv\Scripts\python.exe -m unittest discover -s tests          # test offline (~120 test, không gọi dịch vụ)
..\venv\Scripts\python.exe -m eval.run_eval --golden golden.json --out <tên>              # bộ câu chính
..\venv\Scripts\python.exe -m eval.run_eval --golden golden_tools.json --out <tên>        # tool/rule
..\venv\Scripts\python.exe -m eval.run_multistep --golden golden_multistep.json --out <tên> # câu nhiều ý
..\venv\Scripts\python.exe -m eval.run_eval --rescore <tên>        # chấm lại offline (không gọi LLM)
```
Eval gọi LLM thật (tốn token), kiểm tra Qdrant/`.env` trước khi chạy và ghi dấu vân tay model, model thật trả lời,
số lần gọi, token, thời gian vào `be/eval/results/<tên>.json` (thư mục này không commit, trừ `baseline.json`).
Các bộ câu: `golden.json`, `golden_followup.json`, `golden_tools.json`, `golden_heldout*.json` (held-out),
`golden_multistep*.json`. Kết quả cuối: [docs/final_report_notes.md](docs/final_report_notes.md).

## Cấu trúc thư mục

```
be/                 backend Python
  agent/            đồ thị LangGraph: state, planner, nodes, graph
  api/              FastAPI: /api/chat, /api/chat/stream
  rag/              pipeline RAG, prompt, viết lại câu nối tiếp, tên văn bản chính thức
  retrieval/        Qdrant, truy xuất Top 20 + rerank Top 5
  embeddings/       BGE-M3, reranker bge-reranker-v2-m3
  ingestion/        đọc DATA/, tách Điều/Khoản, index
  router/           phân loại câu hỏi, bộ chọn tool
  query/            hiểu câu hỏi (Pha QU): tra thẳng Điều, thuật ngữ, ý định biểu mẫu, ngoài dữ liệu, multi-query
  legal_tools/      đặc tả tool, trích dữ kiện, hiển thị kết quả
  rules/            rule pháp lý bằng code (lao động, dân sự)
  forms/            biểu mẫu: tách mẫu, nhận diện câu hỏi, tìm, dựng câu trả lời, index
  validator/        kiểm tra căn cứ trước khi trả lời
  llm/              adapter LLM (OpenAI-compatible, Groq)
  eval/             bộ câu vàng, chạy và chấm đánh giá
  tests/            test offline
fe/                 frontend React + Vite
DATA/               văn bản luật gốc (.docx), DATA/legal_forms: mẫu biểu trắng (index vào `legal_forms`)
docs/               kế hoạch, quyết định, tiến độ, kịch bản demo, ghi chú báo cáo
```

## Tài liệu khác
- **Khả năng và hạn chế còn tồn đọng: [docs/han_che.md](docs/han_che.md).** Câu hỏi test: [docs/test_questions.md](docs/test_questions.md).
- Báo cáo đồ án: [docs/cau_truc_du_an.md](docs/cau_truc_du_an.md), chương dữ liệu và chunking
  [docs/bao_cao_du_lieu.md](docs/bao_cao_du_lieu.md), chương hiểu câu hỏi [docs/bao_cao_query_understanding.md](docs/bao_cao_query_understanding.md).
- Tiến độ từng pha: [docs/progress.md](docs/progress.md); việc chưa làm: [docs/future_work.md](docs/future_work.md).
- Vận hành chi tiết: [docs/run.md](docs/run.md).
- Hướng dẫn cũ thời Pha 0 (Groq là model chính, chạy chatbot dòng lệnh, lỗi thường gặp):
  [docs/README_cu.md](docs/README_cu.md) — một số bước đã cũ.
