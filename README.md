# Trợ lý pháp luật Việt Nam (RAG + Rule Engine + Agent LangGraph)

Đồ án môn học: chatbot tra cứu pháp luật Việt Nam (lao động, dân sự, hình sự, tố tụng...). Câu trả lời dựa trên
đoạn luật **truy xuất từ dữ liệu**, trích dẫn nguyên văn; phép tính pháp lý (làm thêm giờ, trợ cấp, lãi chậm trả,
tiền cọc...) do **rule viết bằng code** thực hiện; **validator** kiểm tra con số, tên văn bản, số Điều/Khoản trước khi
trả lời; **agent LangGraph** tách câu nhiều ý, hỏi lại khi thiếu dữ kiện rồi chạy tiếp.

> ⚠️ **Chỉ mang tính tham khảo, không thay thế tư vấn pháp lý.** Rule chưa được chuyên gia pháp lý xác nhận.
> Đây là bản thử nghiệm: đừng nhập thông tin cá nhân; câu hỏi được gửi tới dịch vụ AI bên ngoài để trả lời.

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

Tra cứu **mẫu trống** đi kèm văn bản (collection riêng `legal_forms`, 198 điểm từ `DATA/legal_forms`): các mục cần
điền, ô có hướng dẫn chính thức (trích nguyên văn), ô không có hướng dẫn, nguồn. Câu trả lời do code dựng, không gọi
LLM; **không điền hay soạn văn bản thay người dùng** ("điền giúp" bị từ chối). Mẫu chỉ để tham khảo; hiệu lực chưa kiểm
tra pháp lý. Bật: `FORMS_ENABLED=1` trong `be/.env`; khi tắt, hành vi giống bản `final`.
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
- Tiến độ từng pha: [docs/progress.md](docs/progress.md); việc chưa làm: [docs/future_work.md](docs/future_work.md).
- Vận hành chi tiết: [docs/run.md](docs/run.md).
- Hướng dẫn cũ thời Pha 0 (Groq là model chính, chạy chatbot dòng lệnh, lỗi thường gặp):
  [docs/README_cu.md](docs/README_cu.md) — một số bước đã cũ.
