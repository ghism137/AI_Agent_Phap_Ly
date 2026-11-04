# AGENTS.md — Hướng dẫn cho agent lập trình (Legal AI)

Đọc file này ở **đầu mỗi cuộc hội thoại**. Thứ tự đọc:
1. `AGENTS.md` (file này): dự án là gì, cấu trúc, quy tắc.
2. **`STATE.md`**: đang ở nhánh nào, pha nào, công tắc nào bật, việc gì đang dở, việc gì chờ chủ dự án quyết.
3. Tài liệu đúng với việc được giao (bản đồ tài liệu ở mục 9).

Cuối mỗi việc có thay đổi trạng thái (commit, đo, bật/tắt công tắc, quyết định mới): **cập nhật `STATE.md`** (mục 7).

---

## 1. Dự án là gì

Đồ án môn học: trợ lý tra cứu pháp luật Việt Nam. Trả lời **chỉ từ đoạn luật truy xuất được** (trích nguyên văn, có
Điều/Khoản); **phép tính pháp lý do rule bằng code**; **validator** chặn số/căn cứ không có trong nguồn; **agent
LangGraph** tách ý, hỏi lại khi thiếu dữ kiện; tra cứu **biểu mẫu trống** (không điền hộ).

- Backend Python (FastAPI) trong `be/`, frontend React + Vite trong `fe/`, dữ liệu trong `DATA/`, tài liệu trong `docs/`.
- `kientruc.md` là kiến trúc **mục tiêu** ban đầu, không phải hiện trạng. Hiện trạng: mục 2 và `docs/cau_truc_du_an.md`.
- Dữ liệu: 6 lĩnh vực (lao động, dân sự, hình sự, tố tụng dân sự, tố tụng hình sự, hàng hải), ~155 văn bản, 13.196 đoạn
  (`docs/van_ban_ho_tro.md`); 155 biểu mẫu (`docs/bieu_mau_ho_tro.md`). Hạn chế: `docs/han_che.md`.

## 2. Cấu trúc repo

```
Chatbot/
├── AGENTS.md, STATE.md       quy tắc + trạng thái hiện tại (đọc trước)
├── README.md                 cài đặt, chạy, API, eval (cho người dùng)
├── kientruc.md               kiến trúc mục tiêu ban đầu (không phải hiện trạng)
├── docker-compose.yml        Qdrant (cổng 6333/6334, container legal-qdrant)
├── DATA/                     văn bản luật .docx theo lĩnh vực/loại; legal_forms/ (mẫu trống v1, v1.1); word/ (DOCX mẫu)
├── be/                       backend — CHẠY MỌI LỆNH PYTHON TRONG THƯ MỤC NÀY
│   ├── api/                  main.py (/api/chat, /api/chat/stream, health), forms.py (/api/forms/{id}, /download)
│   ├── agent/                graph.py (đồ thị + AgentRunner + công tắc), nodes.py, planner.py, state.py,
│   │                         fallback.py (D43: câu tra cứu gần nhất, câu hỏi làm rõ)
│   ├── query/                hiểu câu hỏi (Pha QU): refs Q1, terms Q2, intent Q3, scope Q4, retriever Q1/Q2/Q5, understand
│   ├── router/               semantic_router.py (intent/lĩnh vực, BGE-M3), tool_router.py (LLM chọn tool + chép dữ kiện),
│   │                         tool_consolidator.py (TOOL_CONSOLIDATE: chọn tool → ghép dữ kiện)
│   ├── rag/                  pipeline.py, prompt.py, system_instruction.py, reflection.py (viết lại câu), doc_names.py
│   ├── retrieval/            qdrant_store.py, retriever.py (Top 20 → rerank Top 5), checksum.py
│   ├── embeddings/           bge_m3.py, bge_reranker.py (CPU)
│   ├── rules/                lao_dong/ (9 rule + wage_basis), dan_su/ (2 rule) — tính bằng Decimal, có rule_id/rule_version
│   ├── legal_tools/          base.py (Param, LegalTool), lao_dong/ dan_su/ (mỗi tool một lớp), specs.py (sổ đăng ký,
│   │                         TOOLS_V2), parsing.py (đọc số từ lời người dùng), runner.py, render.py
│   ├── validator/            checks.py (số, tên văn bản, Điều/Khoản, trích dẫn, biểu mẫu), numbers.py
│   ├── forms/                biểu mẫu: detect (nhận diện), parse, lookup, answer, documents, catalog, docx_reader, index
│   ├── ingestion/            loader → cleaner → legal_parser → chunker → indexer
│   ├── llm/                  openai_compat.py (chính, gpt-5.6-sol), groq.py (dự phòng/baseline)
│   ├── config/               official_doc_names.json, phase8_forms.json
│   ├── eval/                 golden*.json (bộ câu), run_eval.py, run_multistep.py, run_forms.py, run_intent.py,
│   │                         run_retrieval.py; results/ (không commit, trừ baseline.json)
│   ├── tests/                test offline (unittest, không gọi dịch vụ ngoài)
│   ├── ingestion_output.json 13.196 chunk đã tách (nguồn đếm số liệu dữ liệu)
│   └── .env                  bí mật + công tắc (KHÔNG commit, KHÔNG in giá trị)
├── fe/src/                   App.jsx, api.js (SSE + dự phòng), agentLabels.js, hooks/, components/
└── docs/                     kế hoạch, quyết định, tiến độ, báo cáo (mục 9)
```

### Luồng một câu hỏi (agent, `be/agent/graph.py`)
```
rewrite → route → chitchat | (Điều không tồn tại → END) | understand
understand → (chủ đề ngoài dữ liệu → END) | form_lookup | split
form_lookup → END | split (không thấy mẫu)
split → tool → [ask_user ↔ tool] → plan → execute* (RAG từng ý) → check [→ retrieve_related] → synthesize
  → final_check → [clarify] → END
```
LLM chỉ được gọi ở: viết lại câu nối tiếp, tách ý, chọn tool, sinh câu trả lời RAG, (QU) vùng xám Q3 và multi-query Q5.
Mọi rẽ nhánh do code quyết định. Sơ đồ sinh từ mã: `docs/graph.md`.

### Công tắc (biến môi trường, đọc từ `be/.env`)
| Biến | Mặc định trong code | Tác dụng |
|---|---|---|
| `USE_GRAPH` | `1` | `0` = pipeline một bước cũ |
| `FORMS_ENABLED` | `0` | Nhánh biểu mẫu (Phần I) |
| `FORMS_PHASE8` | `1` | Khi biểu mẫu bật: tìm theo tên, xem toàn văn, tải DOCX; `0` = hành vi Phần I |
| `QU_ENABLED` | `1` (từ 30/10) | Node `understand` + lớp bọc retriever (Q1–Q4) |
| `QU_MULTIQUERY` | `1` (từ 30/10) | Q5 multi-query + RRF (cần `QU_ENABLED=1`) |
| `AGENT_TIMEOUT_S` | `900` | Trần thời gian mỗi câu |
| `RERANK_URL` | rỗng | Rerank trên GPU từ xa (Kaggle, `docs/run.md` §5), lỗi → CPU; cần `RERANK_TOKEN`, `RERANK_TIMEOUT_S` (30) (D39) |
| `RERANK_REQUIRE_REMOTE` | `0` | `1` = rerank GPU lỗi thì báo lỗi, không quay về CPU (dùng khi đo chỉ-GPU) |
| `PRELOAD_MODELS` | `0` | `1` = nạp model khi khởi động backend thay vì ở câu đầu |
| `TOOLS_V2` | `0` | Tính làm thêm ban đêm (NĐ 145 Điều 57) + tool làm ca đêm, lương thử việc, lương tối thiểu vùng (D40), bồi thường Điều 40/41 (D41) |
| `TOOL_CONSOLIDATE` | `0` | Bộ chọn tool 2 bước: chọn tool → ghép dữ kiện theo schema riêng, nhớ qua lượt hỏi lại, hỏi lại khi mâu thuẫn, gợi ý từ QU (D42) |
| `CLARIFY_TOOL` | `1` | Muốn tính mà không tool nào khớp → liệt kê phép tính hỗ trợ (cần `TOOL_CONSOLIDATE=1`, D43) |
| `RELATED_LOOKUP` | `1` | Không trả lời được → tra cứu thêm "câu gần nhất", ghi rõ là câu gần nhất (D43) |
| `CLARIFY_LOOKUP` | `1` | Vẫn không trả lời được → câu hỏi làm rõ + Điều gần nhất tìm thấy (D43) |

Giá trị đang đặt trên máy dev: xem `STATE.md`. Mỗi công tắc tắt phải cho hành vi giống tag trước pha đó (có test).

### Lệnh thường dùng (trong `be/`, PowerShell)
```powershell
..\venv\Scripts\python.exe -m unittest discover -s tests            # test offline (~156), bắt buộc sau khi sửa code
..\venv\Scripts\python.exe -m py_compile <file.py>                  # tối thiểu sau mỗi file Python
..\venv\Scripts\python.exe -m eval.run_forms --misused              # câu luật cũ bị bắt nhầm sang biểu mẫu (phải 139/139)
..\venv\Scripts\python.exe -m retrieval.checksum legal_chunks       # checksum index (so trước/sau mọi thao tác index)
..\venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000   # backend, KHÔNG --reload
cd ..\fe; npm run build; npm run lint                                # frontend
```
Eval có gọi LLM (`run_eval`, `run_multistep`, `run_forms --golden`, `run_intent`, `run_retrieval --mode qu_mq`) **tốn token**:
nêu ước tính token trước khi chạy; lượt lớn (hồi quy nhiều bộ) phải hỏi chủ dự án.

## 3. Kiến trúc và công nghệ đã chọn

- **Vector database:** Qdrant là vector DB chính (`legal_chunks` luật, `legal_forms` biểu mẫu). Không thêm vector store khác.
- **Embedding:** BGE-M3 (`BAAI/bge-m3`); reranker `bge-reranker-v2-m3` chạy CPU (~80–100 giây/lượt, chiếm ~90% độ trễ).
  Giữ metadata pháp lý cùng vector; không tách thứ tự vector khỏi bản ghi nguồn.
- **LLM:** endpoint trung gian tương thích OpenAI (`be/llm/openai_compat.py`), model `gpt-5.6-sol`; model thật phía sau
  có thể đổi, nên mọi kết quả eval ghi `served_models` và dấu vân tay (D16, D17). `BASE_URL`, `API_KEY`, `MODEL` chỉ đọc
  từ `be/.env`. Groq `openai/gpt-oss-20b` (`be/llm/groq.py`) là dự phòng khi model chính hết token và là model baseline
  Pha 0. Adapter Gemini cũ đã gỡ.
- **MongoDB:** chưa dùng (Phần D hoãn). Nếu dùng: chỉ cho dữ liệu ứng dụng/metadata, không thay Qdrant cho vector search.
- **Rule Engine:** phép tính pháp lý và kết luận theo điều kiện luật do rule/code xác định, giải thích và kiểm tra được.
  LLM chỉ chọn tool và **chép nguyên văn** dữ kiện; không tự tính, không tự quyết kết quả pháp lý.
- **Legal Validator:** kiểm dữ kiện, căn cứ trước khi kết luận; thiếu dữ liệu thì nêu thiếu sót thay vì suy đoán.
- Giữ module theo trách nhiệm (mục 2). Chỉ tạo phần cần cho thay đổi hiện tại.

## 4. Citation và nội dung pháp lý

- LLM tuyệt đối không được tự tạo, đoán hoặc sửa citation.
- Citation trả cho người dùng phải lấy từ các legal chunks thực sự được retrieval trả về và dùng làm context.
- Mỗi chunk giữ định danh tài liệu và locator đủ cụ thể (văn bản/số hiệu, Điều, Khoản, Điểm, đường dẫn nguồn).
- Chỉ đưa citation vào câu trả lời nếu chunk có nguồn/locator tương ứng; không có thì nói rõ chưa tìm thấy căn cứ.
- Giữ nguyên nội dung trích dẫn pháp luật; không để LLM diễn đạt lại bên trong phần được đánh dấu trích dẫn.
- Phân biệt văn bản, cơ quan ban hành, cấp hiệu lực, tình trạng hiệu lực theo thời điểm và phạm vi áp dụng. Không suy ra
  hiệu lực chỉ từ tên file hay điểm tìm kiếm.
- Toàn bộ văn bản hiện có được chủ dự án xác nhận còn hiệu lực tại thời điểm xác nhận; metadata vẫn phải hỗ trợ lịch sử
  hiệu lực và quan hệ sửa đổi/thay thế.
- **Biểu mẫu:** không điền, không soạn văn bản thay người dùng ("điền/soạn/viết giúp" bị từ chối bằng code); không thu
  thông tin cá nhân; luôn kèm "Mẫu chỉ để tham khảo; hiệu lực chưa được kiểm tra pháp lý".

## 5. Quy tắc code

- Python rõ ràng, module hóa theo trách nhiệm; hàm nhỏ có input/output xác định; `pathlib` cho đường dẫn.
- Không đường dẫn tuyệt đối phụ thuộc máy; cấu hình qua biến môi trường/config.
- Không tạo abstraction, dependency, framework hoặc cấu hình tổng quát nếu thay đổi hiện tại không cần.
- Xử lý lỗi có ngữ cảnh; không nuốt lỗi hoặc bỏ qua tài liệu/chunk âm thầm.
- Dữ liệu tiếng Việt lưu/đọc UTF-8 (NFC). Không làm sạch theo cách xóa số điều, chú thích, ngày tháng, nội dung sửa đổi.
- Không ghi `.env`, API key, dữ liệu người dùng hoặc thông tin nhạy cảm vào Git, log, fixture hay tài liệu; không in giá
  trị trong `.env`.
- Thay đổi schema phải nhỏ, có đường chuyển đổi tương thích, cập nhật nơi đọc/ghi liên quan trong cùng thay đổi.
- Tính năng mới đặt **sau công tắc** (mục 2), mặc định tắt cho tới khi đo xong; công tắc tắt phải giữ hành vi cũ (có test).
- Mã có chữ thoát (`\n`, `\b`, `\v`…): sửa bằng công cụ Edit/Write, không dùng `sed`/heredoc (đã từng làm hỏng file).

### Giới hạn chỉnh sửa
- **File mã nguồn** (`.py`, `.js`, `.jsx`, `.css`…) phải dưới **300 dòng** sau thay đổi.
- **File tài liệu `.md` không giới hạn số dòng.**
- Chỉ sửa đúng hàm/file được giao; không tự viết lại logic, cấu trúc hay hành vi ngoài phạm vi.
- Cần thay đổi ngoài phạm vi để hoàn thành yêu cầu: nêu lý do và xin xác nhận trước.

## 6. Kiểm tra bắt buộc sau mỗi thay đổi

- Sau **mỗi thay đổi mã nguồn**: ít nhất `python -m py_compile <file>`; có test liên quan thì chạy test đó; trước khi
  commit chạy toàn bộ test offline.
- Sửa nhiều file phụ thuộc nhau: kiểm cú pháp tất cả và chạy test nhỏ nhất bao phủ luồng thay đổi.
- Đổi nhận diện câu hỏi (forms/detect, query/intent, router): chạy `eval.run_forms --misused` (phải 139/139).
- Thao tác index: sao lưu, checksum `legal_chunks`/`legal_forms` **trước và sau**; sai checksum thì dừng và khôi phục
  (`docs/rollback_forms.md`).
- Đổi frontend: `npm run build` (và `npm run lint`, chỉ quan tâm cảnh báo mới).
- Tài liệu/cấu hình không thực thi: kiểm nội dung và đường dẫn/tham chiếu.
- Không chạy bộ test/eval tốn kém hoặc cần dịch vụ ngoài khi chưa được phép; báo rõ kiểm tra nào không chạy được.
- Không báo đã kiểm chứng nếu lệnh kiểm tra chưa chạy hoặc thất bại. Nêu lệnh và kết quả khi bàn giao.

## 7. Quy trình làm việc

1. Đọc `STATE.md`; xác định yêu cầu, file/luồng bị ảnh hưởng; `git status` để không ghi đè việc có sẵn (file chưa commit
   của người khác: không sửa, không commit nếu chưa được phép).
2. Thay đổi nhỏ, đủ đáp ứng yêu cầu.
3. Chạy kiểm tra tương ứng ngay sau thay đổi; sửa lỗi và chạy lại.
4. Commit ở máy khi được phép (mục 8).
5. **Cập nhật `STATE.md`**: mục "Đang làm", "Chờ quyết định", "Số đo gần nhất", "Nhật ký gần đây" (1–3 dòng, mới nhất ở
   trên). Sự kiện lớn (xong một pha) thì thêm một mục vào `docs/progress.md`.
6. Báo cáo: file đã đổi, hành vi ảnh hưởng, kiểm tra đã chạy, giới hạn còn lại.

## 8. Git, dữ liệu và đánh giá

- **Không push lên remote, không merge vào `mainV3`, không đổi tag `final`** cho tới khi chủ dự án nói rõ. Chỉ commit ở máy.
- Mỗi pha một nhánh/tag điểm xuất phát (ví dụ `before-qu`); xong pha thì tag `*-ok` và tạo bundle
  `git bundle create ../backup-<pha>.bundle --all`, nhắc chủ dự án chép ra ổ khác.
- Không xóa/ghi đè dữ liệu gốc hoặc embedding đã sinh nếu chưa được yêu cầu rõ ràng. Ingest/re-index phải chạy lặp lại
  an toàn, ID ổn định (`uuid5(chunk_id)`), không nhân đôi dữ liệu.
- Không gửi dữ liệu pháp lý, nội dung người dùng hoặc secret tới dịch vụ ngoài nếu luồng chưa được phép.
- Với Qdrant/LLM: kết nối nằm trong adapter; import module hoặc `py_compile` không được tự kết nối dịch vụ.
- **Đánh giá trung thực:** báo riêng in-sample / đã xem / held-out; **không chỉnh theo bộ held-out**; nếu đã xem kết quả
  held-out rồi mới sửa thì ghi rõ (ví dụ HF02 trong `docs/han_che.md`). Mỗi bộ thường chỉ chạy 1 lần: chênh 1–2 câu là dao
  động.
- **Token LLM trả trước có thể hết:** ưu tiên kiểm tra không cần LLM; nêu chi phí trước khi chạy eval.
- Không dừng/tắt backend chủ dự án đang chạy ở cổng 8000; cần server riêng thì dùng cổng khác (8001).

## 9. Bản đồ tài liệu (`docs/`)

| Cần biết | Đọc |
|---|---|
| Trạng thái hiện tại, việc dở | `STATE.md` (gốc repo) |
| **Báo cáo tổng hợp** (mọi tính năng/kỹ thuật, liên kết, lý do, số đo) | **`bao_cao_tong_hop.md`** (bản mới nhất) |
| Chi tiết theo chương (nguồn của bản tổng hợp) | `cau_truc_du_an.md`, `bao_cao_du_lieu.md` (A — dữ liệu), `bao_cao_query_understanding.md` (B — QU) |
| Khả năng và hạn chế | `han_che.md`, `van_ban_ho_tro.md`, `bieu_mau_ho_tro.md` |
| Lý do thiết kế | `decisions.md` (D1–D21), `decisions_2.md` (D22–D38) |
| Kế hoạch các pha | `agent_plan_full.md`, `query_understanding_plan.md`, `phase8_plan.md`, `form_map.md` |
| Kết quả, số liệu báo cáo | `final_report_notes.md` (bảng bản `final` — không sửa bảng cũ, chỉ thêm phụ lục), `phase8_results.md`, `performance_20261021.md` |
| Lịch sử theo thời gian | `progress.md` |
| Mục chờ duyệt pháp lý | `approvals.md` |
| Việc chưa làm | `future_work.md` |
| Đồ thị agent | `graph.md` (sinh từ mã) |
| Demo, câu test | `demo_script.md`, `test_questions.md` |
| Vận hành, khôi phục | `run.md`, `rollback_forms.md` |
