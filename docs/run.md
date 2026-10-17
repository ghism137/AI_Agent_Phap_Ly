# Chạy và vận hành

Cấu trúc hiện tại: code backend ở `be/`, frontend ở `fe/`, dữ liệu gốc ở `DATA/`, môi trường Python ở `venv/`
(thư mục gốc repo). README ở gốc repo có thể còn ghi lệnh cũ (chạy từ gốc, `requiremnts.txt`).

## 1. Qdrant (cần trước mọi bước khác)

Container tên `legal-qdrant` đã có sẵn trên máy dev. Mở Docker Desktop, rồi:

```powershell
docker start legal-qdrant
```

Kiểm tra (phải thấy `points_count` khoảng 13196):

```powershell
curl http://localhost:6333/collections/legal_chunks
```

Nếu chưa có container: `docker compose up -d` ở gốc repo, rồi index dữ liệu (mục 4).
Dấu hiệu Qdrant chưa chạy: lỗi `[WinError 10061] No connection could be made`, hoặc `/api/health` trả 503.

## 2. Backend

```powershell
cd be
..\venv\Scripts\python.exe -m uvicorn api.main:app --port 8000
```

Cần `be/.env` có `BASE_URL`, `API_KEY`, `MODEL` (LLM chính, hiện là `gpt-5.6-sol`) và `QDRANT_URL` (không commit file này).
Mỗi câu hỏi mất khoảng 90–100 giây với model hiện tại.

## 3. Frontend

```powershell
cd fe
npm run dev
```

Mở http://localhost:5173. `fe/.env`: `VITE_USE_MOCK=false`, `VITE_API_URL=http://localhost:8000`.

## 4. Lệnh khác (chạy trong `be/`)

```powershell
..\venv\Scripts\python.exe -m unittest discover -s tests -p "test_*.py"   # test offline
..\venv\Scripts\python.exe -m ingestion.indexer                           # index lại
..\venv\Scripts\python.exe -m eval.run_eval --ids L04,F01 --out dev       # đánh giá tập con (gọi LLM)
..\venv\Scripts\python.exe -m eval.run_eval --out <tên> --compare baseline # đánh giá đầy đủ
..\venv\Scripts\python.exe -m eval.run_eval --rescore <tên>                # chấm lại offline
..\venv\Scripts\python.exe -m eval.run_eval --golden golden_tools.json --out <tên>  # bộ câu tool (Pha 2)
..\venv\Scripts\python.exe -m eval.keyword_filter_report <tên> [<tên> ...]  # so bộ lọc từ khóa với tool router
```

Lưu ý: `--rescore` ghi đè file kết quả đã chọn; đừng chạy trên `baseline.json` (file đã commit) trừ khi muốn cập nhật nó.

Đánh giá đầy đủ (30 câu) cần khoảng 26–31 lần gọi LLM; với Groq mất khoảng 45 phút, với `gpt-5.6-sol` dự kiến lâu hơn (khoảng 90–100 giây mỗi câu).
