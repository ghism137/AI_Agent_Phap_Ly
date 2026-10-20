# Quay lại khi Phần I (biểu mẫu) có vấn đề

Mốc: tag `final` = `c3dbe55` (bản đã đo, nhánh `phase-7`), tag `before-forms` = `2d659ab` (nhánh `post-final`, ngay trước
Phần I). Index luật trước Phần I: collection `legal_chunks` **13.196 điểm**, checksum
`46dc7fb2bd06f6cbc42b8b869373c5aa70f42fdcb9cae975c271da779d0dc2e7` (`python -m retrieval.checksum legal_chunks`).

Bản sao lưu (ngoài repo, 2026-10-21): `..\backup-index-20261021\`
- `legal_chunks-7240096964622494-2026-10-20-20-21-58.snapshot` (snapshot Qdrant; bản gốc còn trong container tại
  `/qdrant/snapshots/legal_chunks/`)
- `embeddings_output\` (bản sao `be/embeddings_output`), `SHA256SUMS.txt`, `legal_chunks_checksum.txt`

## 1. Tắt biểu mẫu (nhanh nhất, không đổi dữ liệu)
```powershell
cd be
$env:FORMS_ENABLED = "0"
..\venv\Scripts\python.exe -m uvicorn api.main:app --port 8000
```
Với `FORMS_ENABLED=0` node biểu mẫu không bao giờ được gọi; hành vi như bản trước Phần I (có test).

## 2. Kiểm tra index luật còn nguyên
```powershell
cd be
..\venv\Scripts\python.exe -m retrieval.checksum legal_chunks
# phải in: legal_chunks 13196 46dc7fb2bd06f6cbc42b8b869373c5aa70f42fdcb9cae975c271da779d0dc2e7
```

## 3. Quay về hoàn toàn
```powershell
# a) mã nguồn: về bản đã đo hoặc ngay trước Phần I (không xóa nhánh, chỉ chuyển)
git switch --detach final            # hoặc: git switch --detach before-forms
# b) xóa collection biểu mẫu (không đụng legal_chunks)
cd be
..\venv\Scripts\python.exe -c "import sys; sys.path.insert(0, '.'); from retrieval.qdrant_store import QdrantStore; s = QdrantStore(collection_name='legal_forms'); print(s.client.delete_collection('legal_forms')); s.client.close()"
# c) CHỈ KHI bước 2 không in đúng số điểm/checksum: khôi phục legal_chunks từ snapshot
docker cp "..\..\backup-index-20261021\legal_chunks-7240096964622494-2026-10-20-20-21-58.snapshot" legal-qdrant:/qdrant/snapshots/legal_chunks/
curl.exe -X PUT "http://localhost:6333/collections/legal_chunks/snapshots/recover" -H "Content-Type: application/json" -d "{\"location\": \"file:///qdrant/snapshots/legal_chunks/legal_chunks-7240096964622494-2026-10-20-20-21-58.snapshot\", \"priority\": \"snapshot\"}"
# d) khôi phục file đệm vector nếu bị ghi đè
Copy-Item -Recurse -Force "..\..\backup-index-20261021\embeddings_output\*" ".\embeddings_output\"
# e) kiểm tra lại (bước 2) và so SHA256 bản sao lưu
..\venv\Scripts\python.exe -m retrieval.checksum legal_chunks
```
Kiểm tra cú pháp các lệnh: xem mục "Đã kiểm tra" cuối file.

## Đã kiểm tra
- 2026-10-21: 3 khối PowerShell qua `System.Management.Automation.Language.Parser` (0 lỗi cú pháp); lệnh Python một dòng
  biên dịch được; body JSON của lệnh khôi phục parse được; `final`, `before-forms` tồn tại; `docker cp`, `curl.exe` có sẵn.
  Các lệnh xóa/khôi phục **không** được chạy thử (sẽ đổi dữ liệu).
- Bước 2 chạy thật 2 lần trước Phần I: `legal_chunks 13196 46dc7fb2…dc2e7` (giống nhau).
- 2026-10-21: **khôi phục thử snapshot vào collection tạm `restore_check`** (lệnh 3c với tên collection khác, không đụng
  `legal_chunks`): `{"result":true,"status":"ok"}`; `restore_check 13196 46dc7fb2…dc2e7` — **trùng checksum bản gốc**; đã xóa
  `restore_check`; `legal_chunks` trước/sau: 13196 / `46dc7fb2…dc2e7`. Bản sao lưu dùng được.
- 2026-10-21: index thử 4 mẫu rồi index hết vào `legal_forms`: **198 điểm = kỳ vọng** (212 − 14), 156 khóa; `legal_chunks`
  trước/sau mỗi lần: 13196 / `46dc7fb2…dc2e7`; file đệm luật `embeddings.npy` giữ nguyên SHA256 `f96ad35a…`; file đệm biểu mẫu
  riêng `embeddings_legal_forms.npy` (+ `.sha256`). Xóa `legal_forms` theo lệnh 3b là quay về trạng thái trước index.
