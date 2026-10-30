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

## 5. Rerank GPU qua Kaggle (tùy chọn, mặc định tắt)

Khi đặt `RERANK_URL` trong `be/.env`, backend gửi **câu hỏi (đã viết lại/mở rộng) và nội dung các đoạn luật ứng viên
(tối đa 20 đoạn mỗi lượt, cả đoạn biểu mẫu khi tìm mẫu)** qua Cloudflare tunnel tới notebook Kaggle để chấm điểm bằng
cùng mô hình `BAAI/bge-reranker-v2-m3` trên GPU (FP16). Lỗi, quá thời gian hoặc kết quả sai → backend tự chấm lại bằng
CPU như cũ. Không đặt `RERANK_URL` = hành vi cũ. Chỉ bật khi chủ dự án đã đồng ý gửi dữ liệu này ra ngoài.

1. **Tạo token** (trên máy, một lần):
   `..\venv\Scripts\python.exe -c "import secrets;print(secrets.token_urlsafe(32))"` — giữ chuỗi này, không commit.
2. **Tạo notebook Kaggle**: kaggle.com → Create → New Notebook → File → Import Notebook → chọn
   `be/remote_rerank/kaggle_server.ipynb` (hoặc dán 3 cell từ `kaggle_server.py`).
3. **Settings** (cột phải): Accelerator = **GPU T4 x2** (hoặc P100); **Internet = On**. Tài khoản phải **xác minh số điện
   thoại** thì mới bật được GPU và Internet.
4. **Add-ons → Secrets → Add**: Label `RERANK_TOKEN`, Value = chuỗi ở bước 1; tích chọn để notebook dùng secret này.
5. **Chạy lần lượt Cell 1, 2, 3.** Cell 2 tải mô hình (~2,2 GB, 1–2 phút). Cell 3 in `RERANK_URL = https://….trycloudflare.com`
   và **phải tiếp tục chạy** (đừng dừng cell, đừng đóng tab quá lâu).
6. **Trong `be/.env`** thêm (không commit, không in ra):
   ```
   RERANK_URL=https://….trycloudflare.com
   RERANK_TOKEN=<chuỗi ở bước 1>
   RERANK_TIMEOUT_S=30
   ```
   Khởi động lại backend (không dùng `--reload`).
7. **Kiểm tra** (PowerShell):
   ```powershell
   curl.exe <RERANK_URL>/health                                   # {"ok":true,"model":"BAAI/bge-reranker-v2-m3","fp16":true}
   curl.exe -s -o NUL -w "%{http_code}" -X POST <RERANK_URL>/score -H "Content-Type: application/json" -d "{\"query\":\"a\",\"contents\":[\"b\"]}"   # 401 (không token)
   ```

Lưu ý:
- **URL đổi mỗi lần chạy lại Cell 3** → sửa `RERANK_URL` và khởi động lại backend.
- Phiên Kaggle có giới hạn (khoảng 12 giờ mỗi phiên, quota GPU hằng tuần), để không lâu sẽ bị ngắt → backend tự quay về CPU
  (chậm như cũ, không lỗi). Kaggle **không phù hợp chạy 24/7**; chỉ dùng cho demo/thử nghiệm.
- Cell 2 tự chấm thử một cặp sau khi nạp model (khởi động GPU), để câu hỏi đầu không bị quá thời gian chờ.
- Thêm `PRELOAD_MODELS=1` vào `be/.env` để backend nạp model ngay khi khởi động (câu đầu không chờ ~70 giây).
- Dùng xong: **Stop session** trên Kaggle và xóa/để trống `RERANK_URL` trong `be/.env`.
- Ai có URL và token đều gọi được server: không chia sẻ token; đặt notebook ở chế độ Private.
