# Cấu trúc dự án — Trợ lý tra cứu pháp luật Việt Nam (RAG + Rule Engine + Agent LangGraph)

> **Bản tổng hợp mới nhất:** `docs/bao_cao_tong_hop.md` (24/10/2026) gộp file này cùng các báo cáo khác; khi số liệu khác nhau, theo bản tổng hợp.

Tài liệu tổng hợp phục vụ viết báo cáo đồ án cuối kỳ. Mỗi mục ghi rõ nguồn trong repo để đối chiếu.
Số liệu lấy từ `docs/final_report_notes.md` (bản `final`, 2026-10-20) và phụ lục Phần I; không chạy lại eval.
Sơ đồ viết bằng Mermaid (xem trong VS Code/GitHub; khi đưa vào Word cần xuất ảnh, ví dụ qua mermaid.live).
Chương bổ sung chi tiết: **A** — dữ liệu, parser, chunking, metadata (`docs/bao_cao_du_lieu.md`); **B** — hiểu câu hỏi
và query translation (`docs/bao_cao_query_understanding.md`).

## Chương 1. Tổng quan đề tài

### 1.1 Bài toán
Người dân khó tra cứu văn bản pháp luật: văn bản dài, nhiều cấp (luật, nghị định, thông tư…), nhiều phép tính pháp lý
(trợ cấp, lãi chậm trả…). Chatbot LLM thuần túy hay **bịa điều luật và con số**. Đề tài xây dựng trợ lý:
- trả lời dựa trên đoạn luật **truy xuất được từ dữ liệu**, trích dẫn nguyên văn, có định danh Điều/Khoản;
- **phép tính pháp lý do code (rule) thực hiện**, LLM không tự tính;
- **kiểm tra (validator)** số liệu, tên văn bản, số Điều/Khoản trước khi trả lời; thiếu căn cứ thì nói rõ;
- **agent** tách câu hỏi nhiều ý, hỏi lại khi thiếu dữ kiện rồi chạy tiếp.

### 1.2 Các chức năng
| Chức năng | Đầu vào | Xử lý | Đầu ra |
|---|---|---|---|
| F1. Tra cứu có trích dẫn | Câu hỏi quy định chung | BGE-M3 → Qdrant Top 20 → reranker Top 5 → LLM trả lời chỉ từ 5 đoạn | Câu trả lời + trích nguyên văn, tên văn bản, Điều/Khoản, đường dẫn nguồn |
| F2. Tính toán bằng rule | Câu hỏi kèm số liệu của người dùng | LLM chọn tool và chép nguyên văn dữ kiện; code kiểm tra đơn vị, khoảng giá trị; rule tính bằng `Decimal` | Kết quả số + `rule_id`, phiên bản rule, căn cứ pháp lý |
| F3. Hỏi lại | Thiếu dữ kiện cho F2 | `interrupt` của LangGraph lưu trạng thái; frontend hiện ô cần điền | Câu hỏi đúng dữ kiện thiếu; chạy tiếp cùng `thread_id` |
| F4. Từ chối có lý do | Ca ngoài phạm vi rule | Danh sách điều kiện từ chối trong `legal_tools/runner.py` | "Chưa hỗ trợ" + căn cứ, không đưa con số đoán |
| F5. Câu hỏi nhiều ý | Câu có 2–3 yêu cầu | Tách ý (LLM + code kiểm tra), mỗi ý tính hoặc tra riêng, ghép bằng code | Một câu trả lời gồm từng phần, phần không có căn cứ được nêu rõ |
| F6. Câu hỏi nối tiếp | "Còn … thì sao?" + lịch sử | Viết lại thành câu độc lập, kiểm tra độ phủ từ ≥ 0,75 | Câu hỏi đầy đủ dùng cho F1/F2 |
| F7. Kiểm tra căn cứ | Câu trả lời nháp | Đối chiếu số, tên văn bản, Điều/Khoản, ký tự lạ với đoạn được trích; Điều không tồn tại → báo ngay | Giữ câu trả lời, hoặc thay bằng "chưa đủ căn cứ" + trích dẫn hợp lệ |
| F8. Biểu mẫu (tắt mặc định) | "Cho tôi xem mẫu…", số mẫu, tên giấy tờ | Từ khóa nhận diện → catalog/Qdrant `legal_forms` → dựng trả lời bằng code, không gọi LLM | Toàn văn mẫu, ô cần điền, hướng dẫn nguyên văn, tải DOCX gốc; "điền giúp" bị từ chối |
| F9. Giao diện web | Thao tác người dùng | React + SSE | Tiến trình từng bước, nguồn, thẻ kết quả rule, lịch sử (lưu ở trình duyệt), chọn model |
| F10. Hiểu câu hỏi (tắt mặc định, `QU_ENABLED`) | Câu hỏi sau khi viết lại | Q1 tra thẳng Điều được nêu; Q2 nối thuật ngữ pháp lý; Q3 nhận "hỏi mẫu" + sửa chính tả; Q4 chủ đề ngoài dữ liệu; Q5 multi-query + RRF | Truy vấn tốt hơn cho F1/F8, hoặc trả lời ngay "dữ liệu chưa có" (chương B) |

**Các phép tính (F2/F4)**
| Phép tính | Căn cứ | Tính được | Từ chối |
|---|---|---|---|
| Lương làm thêm giờ | BLLĐ Điều 98 | 150% / 200% / 300% theo loại ngày | Làm thêm ban đêm |
| Ngày nghỉ hằng năm | BLLĐ Điều 113, 114 | 12/14/16 ngày, chia theo tháng, cộng thâm niên | Chưa đủ 12 tháng và thâm niên ≥ 5 năm |
| Trợ cấp thôi việc | BLLĐ Điều 46; NĐ 145/2020 Điều 8 | 0,5 tháng lương × số năm | — |
| Trợ cấp mất việc làm | BLLĐ Điều 47; NĐ 145/2020 Điều 8 | 1 tháng lương × số năm, tối thiểu 2 tháng | — |
| Lãi chậm trả | BLDS Điều 357, 468 | Lãi đơn, 365 ngày, mặc định 10%/năm, trần 20% | Vay có lãi; vượt trần |
| Đặt cọc | BLDS Điều 328 | Trả cọc / mất cọc / trả gấp đôi | Có thỏa thuận riêng |
| Đóng bảo hiểm | BLLĐ Điều 168 | — | **Luôn từ chối**: dữ liệu không có văn bản quy định tỷ lệ đóng |

### 1.3 Khả năng và giới hạn theo dữ liệu
Hệ thống chỉ trả lời từ `DATA/` (155 văn bản, 13.196 đoạn). Ngoài dữ liệu → "chưa tìm thấy căn cứ", không dùng kiến
thức riêng của LLM. Số liệu đếm từ `be/ingestion_output.json`.

| Lĩnh vực | Văn bản / đoạn | Thành phần | Tra cứu | Tính toán | Biểu mẫu | Giới hạn do dữ liệu |
|---|---|---|---|---|---|---|
| Lao động | 18 / 2.058 | BLLĐ 2019 (VBHN 2026), 10 NĐ, 6 TT, danh mục nghề | Có | 6 + bảo hiểm (từ chối) | Có | Thiếu Luật BHXH/BHYT/BHTN trong index → không có tỷ lệ đóng, chế độ hưởng chi tiết |
| Dân sự | 9 / 1.535 | BLDS 2015, 5 NĐ, 3 NQ HĐTP | Có | 2 | Không | Thiếu luật chuyên ngành (hôn nhân và gia đình, đất đai, nhà ở…) |
| Hình sự | 32 / 1.775 | BLHS (VBHN), 18 NQ HĐTP, 9 công văn TANDTC, 3 NĐ | Có | Không | Không | Không xác định khung hình phạt; nhiều văn bản là hướng dẫn nghiệp vụ |
| Hàng hải | 55 / 4.497 | Bộ luật Hàng hải (VBHN), 26 NĐ, 23 TT, 5 QĐ | Có | Không | Không | 269 đoạn không có số Điều → không dùng làm trích dẫn |
| Tố tụng dân sự | 12 / 1.298 | BLTTDS, 6 NQ, pháp lệnh, 2 TT, 2 VB hướng dẫn | Có | Không | Không | Không tính thời hạn kháng cáo, án phí; không có mẫu đơn |
| Tố tụng hình sự | 29 / 2.033 | BLTTHS, 19 TT, 5 NĐ, 3 NQ, pháp lệnh | Có | Không | Không | Không tính thời hạn tạm giam, điều tra |
| Khác | 0 | Hành chính, thuế, doanh nghiệp, đất đai… | Không | Không | Không | Báo chưa tìm thấy căn cứ (~4 phút do tra 2 lần) |

Giới hạn chung:
- **Dữ liệu:** mọi đoạn `status = in_force` theo xác nhận của chủ dự án; không có metadata sửa đổi/thay thế nên không
  phát hiện văn bản hết hiệu lực hay mâu thuẫn. Chỉ 3 văn bản có tên chính thức (BLLĐ, BLDS, NĐ 145/2020), 152 văn bản
  hiện mã file. 571 đoạn không có số Điều bị loại khỏi ngữ cảnh. Biểu mẫu chỉ thuộc lao động/việc làm/bảo hiểm
  (63 DOCX của NĐ 145/2020, 152/2020, 88/2020, 70/2023, TT 09/2020, 11/2022; `legal_forms` 156 khóa từ 15 văn bản).
  `DATA/word/` không được index cho tra cứu luật.
- **Hệ thống:** rule chưa có chuyên gia pháp lý xác nhận; validator chỉ đối chiếu chữ/số, không hiểu nghĩa; tra cứu
  1,5–3 phút/câu (reranker CPU); kết quả dao động giữa các lần; model sau endpoint trung gian có thể đổi; không lưu trữ
  phía server (câu chờ hỏi lại mất khi khởi động lại); chưa thử nhiều người dùng.

### 1.4 Công nghệ sử dụng
| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Ngôn ngữ backend | Python 3.14 | Toàn bộ xử lý |
| API | FastAPI 0.143 + Uvicorn, SSE | `/api/chat`, `/api/chat/stream` |
| Agent | LangGraph 1.2.12 (`interrupt`, `InMemorySaver`) | Điều phối nhiều bước, hỏi lại |
| Embedding | BGE-M3 (`BAAI/bge-m3`, FlagEmbedding) | Vector đa ngôn ngữ cho đoạn luật |
| Reranker | `bge-reranker-v2-m3` (cross-encoder) | Xếp lại Top 20 → Top 5 |
| Vector DB | Qdrant (Docker), khoảng cách cosine | Collection `legal_chunks`, `legal_forms` |
| LLM | Endpoint tương thích OpenAI, model `gpt-5.6-sol`, nhiệt độ 0; dự phòng Groq `gpt-oss-20b` | Viết lại câu, chọn tool, sinh câu trả lời có căn cứ |
| Đọc văn bản | python-docx | Đọc `.docx` luật và biểu mẫu |
| Frontend | React 19 + Vite 8, react-markdown, lucide-react | Giao diện chat |

## Chương 2. Cơ sở lý thuyết (gợi ý nội dung)
- **RAG (Retrieval-Augmented Generation):** truy xuất đoạn văn liên quan rồi đưa vào prompt để LLM trả lời có căn cứ.
- **Dense retrieval & embedding:** BGE-M3, độ tương đồng cosine; **cross-encoder reranking**: chấm cặp (câu hỏi, đoạn).
- **Vector database:** Qdrant, lọc theo payload (lĩnh vực, loại văn bản, năm, trạng thái).
- **Tool calling / Rule Engine:** LLM chỉ chọn công cụ và trích dữ kiện nguyên văn; code tính bằng `Decimal`.
- **Query translation:** rewriting, decomposition, routing, query structuring, expansion, multi-query + RRF (chương B).
- **Agent dạng đồ thị trạng thái (LangGraph):** node, cạnh có điều kiện, checkpoint, `interrupt`/resume.
- **Kiểm chứng đầu ra (grounding/validation):** đối chiếu số, tên văn bản, Điều/Khoản với ngữ cảnh truy xuất.
- **Đánh giá:** bộ câu vàng (golden set), tách in-sample / held-out, dấu vân tay model.

## Chương 3. Phân tích và thiết kế hệ thống

### 3.1 Kiến trúc tổng thể
```mermaid
flowchart LR
  U[Trình duyệt<br/>React fe/] -- SSE /api/chat/stream --> API[FastAPI be/api]
  API --> AG[Agent LangGraph be/agent]
  AG --> RT[Router be/router]
  AG --> RE[Rule Engine<br/>be/rules + be/legal_tools]
  AG --> RAG[RAG pipeline be/rag]
  RAG --> RET[Retrieval be/retrieval]
  RET --> EMB[BGE-M3 + reranker<br/>be/embeddings]
  RET --> Q[(Qdrant<br/>legal_chunks / legal_forms)]
  RAG --> LLM[LLM adapter be/llm]
  AG --> VAL[Validator be/validator]
  AG --> FM[Biểu mẫu be/forms]
  ING[Ingestion be/ingestion] --> Q
  DATA[(DATA/ .docx)] --> ING
```

Nguyên tắc thiết kế (chi tiết trong `AGENTS.md`, `docs/decisions.md` D1–D21, `docs/decisions_2.md` D22–D32):
1. LLM **không** tạo/sửa citation; citation chỉ lấy từ chunk đã truy xuất.
2. LLM **không** tính kết quả pháp lý; rule bằng code, có `rule_id`, `rule_version`, căn cứ pháp lý.
3. Không đủ căn cứ → trả "chưa đủ căn cứ" kèm trích dẫn hợp lệ, không suy đoán (D20).
4. Mọi cạnh rẽ nhánh của agent do code quyết định, không do LLM.

### 3.2 Luồng xử lý một câu hỏi (đồ thị agent)
Sinh từ mã bằng `build_graph(...).get_graph().draw_mermaid()` (`docs/graph.md`). Nét đứt: cạnh có điều kiện.
```mermaid
graph TD;
  start([start]) --> rewrite --> route;
  route -.-> chitchat --> e([end]);
  route -.-> understand;
  route -.-> e;
  understand -.-> form_lookup;
  understand -.-> split;
  understand -.-> e;
  form_lookup -.-> split;
  form_lookup -.-> e;
  split --> tool;
  tool -.-> ask_user --> tool;
  tool -.-> plan;
  plan -.-> execute;
  plan -.-> synthesize;
  execute -.-> execute;
  execute -.-> check;
  check -.-> execute;
  check -.-> synthesize;
  synthesize --> final_check --> e;
```
| Node | Nhiệm vụ |
|---|---|
| `rewrite` | Viết lại câu nối tiếp ("còn … thì sao?") thành câu độc lập; ngưỡng phủ từ 0,75 |
| `route` | Phân loại intent (`legal_question`, `legal_tool`, `chitchat`) và lĩnh vực bằng câu ví dụ + BGE-M3; Điều không tồn tại → trả lời ngay |
| `understand` | (khi `QU_ENABLED=1`) Q3 hỏi mẫu hay hỏi luật, Q4 chủ đề ngoài dữ liệu → kết thúc ngay; tắt thì không làm gì |
| `split` | Câu nhiều ý → LLM tách tối đa 3 ý con; câu một ý không gọi LLM |
| `tool` | Bộ chọn tool cho từng ý; chạy rule; thiếu dữ kiện → `need_more_info` |
| `ask_user` | `interrupt`, chờ người dùng trả lời cùng `thread_id`, rồi quay lại `tool` |
| `plan` / `execute` / `check` | Lập các bước tra cứu, chạy RAG từng bước, tra lại một lần nếu chưa có căn cứ |
| `synthesize` | Ghép kết quả rule + phần tra cứu đã qua validator (bằng code, không gọi LLM) |
| `final_check` | Validator kiểm tra lại toàn văn đã ghép |
| `form_lookup` | (khi `FORMS_ENABLED=1`) trả lời câu hỏi biểu mẫu bằng code |

Giới hạn: tối đa 4 bước làm việc, `recursion_limit = 30`, hạn giờ `AGENT_TIMEOUT_S` = 900 giây.

### 3.3 Thiết kế dữ liệu
Chi tiết đầy đủ ở **chương A** (`docs/bao_cao_du_lieu.md`). Tóm tắt: DOCX đọc theo thứ tự đoạn/bảng → làm sạch thận
trọng (NFC, xuống dòng) → parser regex nhận Chương/Điều/Khoản/Điểm → **1 chunk = 1 Điều** (≤ 2.000 ký tự), Điều dài tách
theo Khoản → 13.196 chunk (`be/ingestion_output.json`), 18 trường metadata: định danh (`chunk_id` ổn định), văn bản
(`domain`, `doc_type`, `doc_name`, `year`), locator (`chapter`, `article`, `clause`, `point`), `content` nguyên văn, hiệu
lực, quan hệ, truy vết (`source_path`, offset). Qdrant lưu 12 trường payload, ID điểm `uuid5(chunk_id)`.

**Collection Qdrant:** `legal_chunks` (13.196 điểm, vector BGE-M3, cosine); `legal_forms` (198 điểm, 156 khóa mẫu).
Checksum collection (`be/retrieval/checksum.py`) dùng để chứng minh index không bị thay đổi giữa các bước.
**Kết quả rule:** `{rule_id, rule_version, result, legal_bases[{document, article, clause, point, source}]}`.

### 3.4 Thiết kế API (`be/api/main.py`, `be/api/forms.py`)
| Endpoint | Mô tả |
|---|---|
| `GET /api/health` | Qdrant và collection sẵn sàng |
| `GET /api/index-info` | Thông tin collection |
| `POST /api/chat` | Vào: `message, history?, thread_id?, model?` (`sol`/`groq`). Ra: `answer, sources, status, steps, tool, missing_fields, decline_reason, model, waiting_for_user, form` |
| `POST /api/chat/stream` | Như trên, trả SSE: `step`, `done`, `error` |
| `GET /api/forms/{id}`, `/download` | Xem toàn văn mẫu; tải DOCX gốc (allowlist, kiểm SHA256) — Pha 8 |

`status`: `answered`, `tool_result`, `need_more_info`, `tool_declined`, `validation_failed`, `insufficient_context`,
`chitchat`, các trạng thái `form_*`.

## Chương 4. Cài đặt (cấu trúc mã nguồn)

### 4.1 Cây thư mục
```
Chatbot/
├── AGENTS.md            quy tắc phát triển (bắt buộc đọc)
├── kientruc.md          kiến trúc MỤC TIÊU ban đầu (không phải hiện trạng)
├── README.md            hướng dẫn cài đặt, chạy, API, eval
├── docker-compose.yml   Qdrant (cổng 6333/6334)
├── DATA/                văn bản luật gốc .docx theo lĩnh vực/loại; legal_forms/ (mẫu trống v1, v1.1); word/ (63 DOCX mẫu, chưa theo dõi Git)
├── be/                  backend Python (chạy lệnh trong thư mục này)
│   ├── ingestion/       loader → cleaner → legal_parser → chunker → indexer
│   ├── embeddings/      bge_m3.py, bge_reranker.py
│   ├── retrieval/       qdrant_store.py, retriever.py (Top 20 → rerank Top 5), checksum.py
│   ├── router/          semantic_router.py (intent/lĩnh vực), tool_router.py (chọn tool + trích dữ kiện)
│   ├── query/           hiểu câu hỏi: refs (Q1), terms (Q2), intent (Q3), scope (Q4), retriever (Q5), understand
│   ├── rag/             pipeline.py, prompt.py, system_instruction.py, reflection.py, doc_names.py
│   ├── rules/           lao_dong/ (5 rule), dan_su/ (2 rule) — phép tính pháp lý thuần code
│   ├── legal_tools/     specs.py (đặc tả tham số), runner.py (kiểm dữ kiện, gọi rule), render.py
│   ├── validator/       checks.py (số, tên văn bản, Điều/Khoản, chữ lạ), numbers.py
│   ├── agent/           state.py, planner.py, nodes.py, graph.py
│   ├── forms/           biểu mẫu: parse, detect, lookup, answer, index, catalog, docx_reader, documents
│   ├── llm/             openai_compat.py (chính), groq.py (dự phòng/baseline)
│   ├── api/             main.py, forms.py
│   ├── config/          official_doc_names.json (tên văn bản chính thức), phase8_forms.json (catalog mẫu)
│   ├── eval/            bộ câu vàng golden*.json, run_eval.py, run_multistep.py, run_forms.py, checks.py…
│   └── tests/           test offline (unittest, không gọi dịch vụ ngoài)
├── fe/                  frontend React + Vite
│   └── src/             App.jsx, api.js (SSE + dự phòng), hooks/useConversations.js, components/
└── docs/                kế hoạch, quyết định D1–D32, tiến độ, demo, ghi chú báo cáo
```
Quy mô: khoảng 11.500 dòng mã Python/JSX; mỗi file dưới 300 dòng (quy tắc dự án).

### 4.2 Các module chính
| Module | File chính | Cài đặt nổi bật |
|---|---|---|
| Ingestion | `ingestion/legal_parser.py`, `loader.py` | Tách cấu trúc Chương/Điều/Khoản/Điểm bằng mẫu văn bản; suy metadata từ đường dẫn; lỗi từng file được báo, không bỏ qua âm thầm |
| Retrieval | `retrieval/retriever.py` | Embed câu hỏi → Qdrant Top 20 (có bộ lọc) → cross-encoder → Top 5 |
| Router | `router/semantic_router.py` | So câu hỏi với câu ví dụ mỗi lĩnh vực/intent; ngưỡng tin cậy 0,75, biên 0,10 |
| Hiểu câu hỏi | `query/*.py` | Bọc retriever cùng giao diện `search()`; LLM chỉ ở vùng xám Q3 và Q5, mọi đầu ra LLM qua bộ kiểm bằng code |
| Tool router | `router/tool_router.py` | LLM trả JSON theo schema: tên tool + cụm từ **nguyên văn** của người dùng cho mỗi dữ kiện; code kiểm tra, sai thì thử lại |
| Rule Engine | `rules/lao_dong/*.py`, `rules/dan_su/*.py` | Ví dụ làm thêm giờ (BLLĐ Điều 98): lương giờ × số giờ × hệ số 150%/200%/300% (+ ban đêm); dùng `Decimal` |
| RAG | `rag/pipeline.py`, `rag/prompt.py` | Prompt chỉ chứa chunk có đủ locator; LLM trả JSON có câu trích; code dựng câu trả lời và citation |
| Validator | `validator/checks.py` | Mọi con số, tên văn bản, số Điều/Khoản trong câu trả lời phải có trong căn cứ; chữ ngoài bảng Latin bị chặn |
| Agent | `agent/graph.py`, `nodes.py` | Mỗi node bọc code đã có; checkpoint trong bộ nhớ, `thread_id` để chạy tiếp |
| Biểu mẫu | `forms/*.py` | Nhận diện câu hỏi mẫu bằng từ khóa; trả lời bằng code, không gọi LLM; từ chối "điền giúp" |
| Frontend | `fe/src/components/*` | Khung chat, danh sách nguồn, thẻ kết quả rule, ô điền dữ kiện thiếu, bảng tiến trình agent, chọn model |

### 4.3 Cài đặt và chạy
Các bước đầy đủ: `README.md` mục "Chạy từ đầu" (Qdrant bằng Docker → index → backend cổng 8000 → frontend cổng 5173).
Cấu hình bí mật (`BASE_URL`, `API_KEY`, `MODEL`, `GROQ_API_KEY`, `QDRANT_URL`) chỉ nằm trong `be/.env`, không commit.

## Chương 5. Thực nghiệm và đánh giá

### 5.1 Phương pháp
- 159 câu trong 10 bộ (`be/eval/golden*.json`); danh sách đầy đủ: `docs/test_questions.md`.
- Tách **in-sample** (dùng khi phát triển), **đã xem**, **held-out** (chưa dùng để chỉnh).
- Mỗi lượt đo ghi dấu vân tay model, model thật phục vụ (`served_models`), số lần gọi, token, thời gian.
- Lượt cuối: 2026-10-20, code đóng băng `d7bfeb5`, 352 lượt gọi LLM, ~1,29 triệu token vào, 2 giờ 56 phút.

### 5.2 Kết quả chính (bản `final`)
| Bộ (số câu) | Loại | Kết quả nổi bật |
|---|---|---|
| golden (30) | in-sample | citation đúng 15/16; tool 10/10; hỏi lại 5/5; từ chối 4/4; chặn nhầm 0/25 |
| golden_followup (14) | in-sample | citation đúng 8/14; số có nguồn 9/9; chặn nhầm 0/12 |
| golden_tools (21) | in-sample | tool 12/12; tính đúng 6/6; hỏi lại 6/6; từ chối đúng 6/6 |
| golden_heldout (20) | đã xem | citation 4/5; tool 4/4; tính 2/2 (nhóm chính) |
| golden_heldout_validator (18) | đã xem | citation 12/12; chặn nhầm 0/16 |
| golden_heldout_validator_v2 (16) | held-out | citation 8/10; số có nguồn 11/11; chặn nhầm 0/14 |
| golden_multistep (10) / v2 (10) | in-sample / minh họa | hoàn thành đúng 8/10 và 7/10; không vượt giới hạn 10/10 |
| golden_forms (12) / heldout (8) | Phần I | đúng loại 12/12 và 8/8; không bắt nhầm câu luật 139/139 |

Ổn định qua mọi lượt: rule tính đúng khi đủ dữ kiện; validator không chặn nhầm ở cả 8 bộ; không lạm dụng tool (100%).
Độ trễ: tra cứu 1,5–3 phút (reranker trên CPU chiếm ~90% thời gian, `docs/performance_20261021.md`); tính toán 5–20 giây.

### 5.3 So sánh theo pha
Bảng tiến hóa Pha 0 → bản cuối: `docs/final_report_notes.md` §4. Pha 0 đo bằng Groq, các pha sau bằng `gpt-5.6-sol`
nên không so trực tiếp. Bộ nhỏ (10–16 câu): chênh 1–2 câu giữa hai lượt chưa đủ kết luận.

### 5.4 Kiểm thử phần mềm
`cd be; ..\venv\Scripts\python.exe -m unittest discover -s tests` — 156 test offline (theo commit `912466d`), bao phủ
ingestion, router, rule, validator, agent, API, biểu mẫu, hiểu câu hỏi. Đánh giá riêng Pha QU (Q3 39/40 trên bộ dev,
không bắt nhầm 139/139 câu luật; độ phủ Điều đang đo): chương B mục B.7.

## Chương 6. Quá trình phát triển (các pha)
| Pha | Nội dung | Tag Git |
|---|---|---|
| 0 | Baseline RAG, bộ câu vàng, eval (Groq) | `phase0-ok` |
| 1 | Viết lại câu nối tiếp | `phase1-ok` |
| 2 | Tool calling + Rule Engine, dấu vân tay model | `phase2-ok` |
| 2b | Tên văn bản chính thức (`doc_title`) | `phase2b-ok` |
| 3 (Phần B) | Legal Validator | `phase3-ok` |
| 4 (Phần C) | Agent LangGraph, hỏi lại bằng `interrupt` | `phase4-ok`, `phase4-ok2` |
| 7 (Phần E) | Frontend cho agent: SSE, `thread_id`, thẻ rule/hỏi lại | `phase7-ok` |
| H | Eval cuối 8 bộ, báo cáo, README | `final` |
| I | Biểu mẫu trống, collection `legal_forms` | `phase8-ok` |
| 8 | Tìm mẫu theo nhu cầu, xem toàn văn, tải DOCX gốc (`docs/phase8_results.md`) | commit `65e869d` |
| QU | Hiểu câu hỏi, query translation Q1–Q5 (chương B) | nhánh `query-understanding`, từ tag `before-qu` |
| Bỏ | MongoDB (D), sửa rule (F), mở rộng lĩnh vực (G) — D31 | — |

Khác biệt so với `kientruc.md`: chưa có MongoDB/`database/`; chỉ có rule cho Lao động và Dân sự; LLM là endpoint
tương thích OpenAI (không phải Gemini); reranker nằm trong `embeddings/` thay vì `retrieval/reranker.py`.

## Chương 7. Kết luận

### 7.1 Hạn chế
Giới hạn theo lĩnh vực và giới hạn chung: mục 1.3. Thêm về đánh giá (`docs/final_report_notes.md` §5): mỗi bộ cuối chỉ
chạy một lần; bộ nhỏ nên chênh 1–2 câu chưa đủ kết luận; dấu vân tay không chứng minh được model thật; 7 mục trong
`docs/approvals.md` vẫn chờ chuyên gia duyệt.

### 7.2 Hướng phát triển (`docs/future_work.md`)
Giảm độ trễ reranker (đường tính trực tiếp đã đo nhanh gấp ~2 lần, cùng thứ hạng); MongoDB cho hội thoại và checkpoint;
truy xuất hybrid; mở rộng rule khi được duyệt; validator hiểu nghĩa. Về dữ liệu (giới hạn lớn nhất, mục 1.3): bổ sung
luật BHXH/BHYT/BHTN để mở tool bảo hiểm, luật chuyên ngành dân sự, tên chính thức cho 152 văn bản, metadata quan hệ
sửa đổi/thay thế, biểu mẫu ngoài lĩnh vực lao động.

## Phụ lục — Tài liệu trong `docs/` nên đọc khi viết báo cáo
`final_report_notes.md` (số liệu, hạn chế — nguồn chính); `graph.md` (sơ đồ agent); `decisions.md`, `decisions_2.md`
(lý do thiết kế D1–D32); `progress.md` (dòng thời gian); `demo_script.md` (kịch bản demo); `test_questions.md` (159 câu
đánh giá); `form_map.md`, `phase8_plan.md`, `phase8_results.md` (biểu mẫu); `performance_20261021.md` (hiệu năng); `query_understanding_plan.md` (kế hoạch Pha QU); `han_che.md` (giới hạn).
