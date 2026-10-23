# STATE.md — Trạng thái hiện tại của dự án

> File này trả lời: **đang ở đâu, đang làm gì, chờ ai quyết gì, làm tiếp thế nào**. Cập nhật cuối mỗi việc có thay đổi
> trạng thái (quy trình: `AGENTS.md` mục 7). Lịch sử đầy đủ theo thời gian: `docs/progress.md`. Hạn chế: `docs/han_che.md`.

**Cập nhật lần cuối:** 2026-10-24.

## 1. Vị trí hiện tại

| Mục | Giá trị |
|---|---|
| Nhánh đang làm | `query-understanding` (tách từ tag `before-qu` = `21dd755`); commit mới nhất: `git log -1` |
| Pha đang làm | **Pha QU — hiểu câu hỏi / query translation** (`docs/query_understanding_plan.md`): đã cài, đang đo |
| Nhánh trước đó | `post-final` (= `21dd755`): Phần I + Pha 8 biểu mẫu + sửa nhận diện biểu mẫu |
| Bản nộp đã đóng băng | tag `final` = `c3dbe55` (không đổi) |
| Remote | **Chưa push gì.** `mainV3` (= `d2a8d36`) chưa merge. Chờ chủ dự án |
| Bundle sao lưu | `../backup-final.bundle`, `../backup-phase8.bundle` (tạo trước các commit Pha 8 / QU → **cần bundle mới**) |

### Tag mốc
`phase0-ok` … `phase7-ok`, `final` (c3dbe55), `before-forms` (2d659ab), `phase8-ok` (0990d64), `before-qu` (21dd755).

## 2. Công tắc

| Biến | Mặc định trong code | Đang đặt trong `be/.env` (máy dev) | Ghi chú |
|---|---|---|---|
| `USE_GRAPH` | 1 | (mặc định) | Agent LangGraph |
| `FORMS_ENABLED` | **0** | **1** | Mặc định tắt vì 2 kiểm tra chưa đạt (GF06, HF02 — `docs/han_che.md` §6) |
| `FORMS_PHASE8` | 1 | (mặc định) | Xem toàn văn, tải DOCX gốc |
| `QU_ENABLED` | **0** | **1** | Chủ dự án yêu cầu bật trên máy (23/10); mặc định code giữ 0 tới khi đo xong |
| `QU_MULTIQUERY` | 0 | 0 | Bật sau khi có số đo độ phủ Điều |
| `HYBRID_ENABLED` | **0** | (chưa đặt) | Hybrid search dense + sparse BGE-M3, RRF trong Qdrant, collection `legal_chunks_hybrid` (đang dựng) |

Backend phải **khởi động lại** sau khi đổi `.env` hoặc code (không dùng `--reload`).

## 3. Dữ liệu và index (không được đổi nếu không có yêu cầu)

| Collection | Điểm | Checksum (`python -m retrieval.checksum <tên>`) |
|---|---|---|
| `legal_chunks` | 13.196 | `46dc7fb2bd06f6cbc42b8b869373c5aa70f42fdcb9cae975c271da779d0dc2e7` |
| `legal_forms` | 208 | `143ce3f6482808909a440ba9745b7462a9151a91c0a258c419536391a4768fc6` (24/10: 198 điểm v1 + 10 mẫu bổ sung; trước đó `aefc3b48…` sau sửa tên, `7059fe4d…` bản Phần I; snapshot Qdrant trước mỗi lần index) |

Sao lưu index luật: `../backup-index-20261021/` (snapshot + `embeddings_output`, SHA256SUMS). Pha QU **không ghi index**.

## 4. Đang làm (Pha QU)

Đã xong (commit trên `query-understanding`):
- `be/query/`: Q1 tra thẳng Điều khi câu nêu văn bản + Điều; Q2 từ đời thường → thuật ngữ (23 cặp); Q3 nhận "hỏi mẫu"
  theo bậc thang từ khóa → embedding (ngưỡng 0 / 0,16) → LLM vùng xám + sửa chính tả có kiểm; Q4 chủ đề ngoài dữ liệu
  (chỉ: điều kiện/thủ tục/hồ sơ/mức hưởng **trợ cấp thất nghiệp**); Q5 multi-query + RRF.
- Node `understand` (sau `route`), nhãn giao diện "Phân tích câu hỏi", `docs/graph.md` sinh lại.
- Eval: `eval/run_retrieval.py` (độ phủ Điều, 45 câu tra cứu), `eval/run_intent.py`, bộ dev `eval/golden_query_variants.json`.
- Test offline 156/156 (QU bật hoặc tắt trong `.env`).

Chưa xong:
1. **Đo độ phủ Điều** cho cấu hình QU và QU + multi-query: lượt chạy ngầm bị dừng khi phiên trước kết thúc.
   - Lệnh (trong `be/`, chạy lần lượt, ~1 giờ CPU mỗi lượt):
     `$env:QU_ENABLED="1"; $env:QU_MULTIQUERY="0"; ..\venv\Scripts\python.exe -m eval.run_retrieval --mode qu --out qu_retrieval_qu`
     rồi `$env:QU_MULTIQUERY="1"; ... --mode qu_mq --out qu_retrieval_qu_mq` (~45 lần gọi LLM, ~20 nghìn token).
2. Ghi kết quả vào `docs/query_understanding_results.md`, cập nhật `docs/han_che.md`, README.
3. **Hồi quy đầu-cuối** với QU bật (golden, golden_tools, golden_heldout_validator_v2; ~500 nghìn token, ~1 giờ):
   **hỏi chủ dự án trước khi chạy**. Sau đó mới quyết định đổi mặc định `QU_ENABLED`.
4. Tag `qu-ok` + bundle khi xong.

## 5. Số đo gần nhất

| Đo | Kết quả | File |
|---|---|---|
| Độ phủ Điều, bản hiện tại (QU tắt) | top 20: 43/45, top 5: 43/45 (trượt F01, H17); đủ mọi Điều ở top 5: 42/45 | `be/eval/results/qu_retrieval_base.json` |
| Độ phủ Điều, QU (không multi-query) | dừng ở 25/45 câu, đến đó **giống hệt** bản hiện tại | `qu_retrieval_qu.log` (dở) |
| Q3 nhận "hỏi mẫu" | dev 31 → **39/40** (in-sample, ngưỡng đặt trên bộ này); golden_forms 12/12; held-out 8/8; bắt nhầm câu luật **0/139**; 13 lần gọi LLM, ~3k token | `be/eval/results/qu_intent.json` |
| Biểu mẫu (Phần I, 21/10) | đúng loại 12/12 + 8/8; validator_ok 11/12 (GF06); key held-out 4/5 (HF02) | `final_report_notes.md` phụ lục |
| Bản `final` (20/10) | citation golden 15/16, follow-up 8/14, held-out v2 8/10; tool 100%; chặn nhầm 0 | `final_report_notes.md` |

## 6. Chờ chủ dự án quyết định

| # | Việc | Phương án đã đề xuất | Chi phí |
|---|---|---|---|
| 1 | Chạy tiếp đo độ phủ Điều (mục 4.1) | — | ~2 giờ CPU, ~20k token |
| 2 | Hồi quy đầu-cuối QU (mục 4.3) | Chạy rồi mới đổi mặc định | ~500k token |
| 3 | ~~**Trợ lý biểu mẫu**~~ — **đã làm A 24/10**; B (LLM diễn giải), C, D còn chờ. (câu "hỗ trợ làm đơn xin trợ cấp thất nghiệp" chỉ trả danh sách) | **A** code: tự mở mẫu khi khớp rõ, đọc ô dạng "Nhãn: ......" (Mẫu 10 hiện tách ra 0 ô), "Gửi tới", câu hỏi gợi ý; **B** LLM diễn giải có validator; **C** hỏi đáp theo tình huống (sau D); **D** bổ sung luật | A ~nửa ngày, 0 token |
| 4 | Câu "không đủ căn cứ" bị chặn với thông báo khó hiểu ("có con số không tìm thấy") | **B** code viết câu chuẩn khi không có trích dẫn nào; (**C** đã làm một phần bằng Q4) | Nhỏ; cần đo lại |
| 5 | Bổ sung dữ liệu luật việc làm / BHTN (Luật Việc làm, nghị định BHTN, Luật BHXH) | Cần chủ dự án cung cấp văn bản, duyệt; index thêm có checksum | Lớn |
| 6 | Bật `FORMS_ENABLED` mặc định (GF06/HF02 nay đã đạt; Pha 8 đã đóng 24/10) | Chấp nhận GF06/HF02 hay không; bộ `golden_forms*.json` cần cập nhật kỳ vọng theo Pha 8 | — |
| 7 | Tăng tốc reranker (gọi trực tiếp, bỏ lượt chạy thừa: ~2 lần nhanh hơn, cùng kết quả — `performance_20261021.md`) | Pha mới, có công tắc, đo lại | Nhỏ |
| 8 | Push / merge `mainV3` | — | — |

## 7. Vấn đề đã biết (chưa sửa)

- Q1 không nhận viết tắt "BLLĐ"/"BLDS" không kèm năm (bảng tên chỉ có "BLLĐ 2019"); thêm vào bảng ảnh hưởng validator.
- Q2 chưa xử lý phủ định ("không phải tăng ca" vẫn thêm "làm thêm giờ").
- Câu vừa hỏi mẫu vừa hỏi thủ tục chỉ nhận phần mẫu.
- Nhận diện mẫu bằng từ khóa: lỗi chính tả trúng đúng từ khóa có thể trượt sang tra luật (Q3 bắt lại một phần).
- HF02 không còn là held-out độc lập (đã xem trước khi sửa 23/10).
- Mỗi câu chỉ 1 kết quả tool; các ý tra cứu chạy lần lượt.
- Đầy đủ: `docs/han_che.md`.

## 8. Thay đổi chưa commit trong thư mục làm việc (không do agent tạo — không sửa/commit khi chưa được phép)

`README.md` (M), `docs/cau_truc_du_an.md` (M), `docs/bao_cao_du_lieu.md`, `docs/bao_cao_query_understanding.md`,
`docs/legal-ai-slides/`, `docs/legal-ai-slides-short/`, `.agents/`, `skills-lock.json` (trạng thái ngày 2026-10-24).

## 9. Nhật ký gần đây (mới nhất ở trên)

- 2026-10-24 — **Đóng Pha 8**, tag `phase8-done`: bộ chấm `run_forms` nhận kiểu trả lời Pha 8; bộ dev
  `golden_forms_phase8.json`; danh sách gợi ý nêu văn bản + cảnh báo cắt mảnh ở đầu; đo 3 bộ: đúng loại 32/32, đúng mẫu
  22/22, validator 32/32 (`docs/phase8_results.md`); API xem/tải 9 mẫu bổ sung đạt; bundle `../backup-phase8-done.bundle`.
  Hybrid vẫn đang dựng sparse.

- 2026-10-24 — Hybrid search (chủ dự án quyết định làm): tag `before-hybrid`; `retrieval/hybrid.py` (HybridRetriever,
  công tắc `HYBRID_ENABLED`, lệnh dựng `python -m retrieval.hybrid --build` chạy tiếp được, cache sparse
  `be/embeddings_output/sparse_legal_chunks.jsonl`); `BgeM3Embedder.encode_sparse`; bộ dev `golden_retrieval_traps.json`
  (15 câu bẫy số, Điều kỳ vọng đã kiểm trong dữ liệu); `run_retrieval --cases traps`, chỉ số hit@1. Đang dựng
  `legal_chunks_hybrid` (~3–4 giờ CPU). Chưa đo.

- 2026-10-24 — Mở rộng biểu mẫu, bước 3–4: thêm 1 mẫu chính thức (Đơn khởi kiện, Mẫu 23-DS, PDF Tòa án) + 9 mẫu
  tham khảo LuatVietnam (nghỉ việc, chấm dứt/thỏa thuận/thanh lý HĐLĐ, HĐLĐ, nghỉ phép, nghỉ không lương, khiếu nại);
  sổ nguồn `DATA/legal_forms/extra/sources.json`, file gốc `extra/original/`, Word `DATA/word/extra/`; nhãn "mẫu tham khảo
  của bên thứ ba" ở mọi câu trả lời; catalog 72 Word; index lại `legal_forms` 208 điểm. TVPL trả 403 → không dùng.
  NĐ 24/2018 không có mẫu đơn khiếu nại (chỉ Điều 6). 23 câu biểu mẫu cũ không đổi; test 157/157; bắt nhầm 0/139.

- 2026-10-24 — Mở rộng biểu mẫu, bước 2 (phương án A, trợ lý mẫu, `be/forms/guide.py`): đọc ô dạng "Nhãn: ......"
  (104/155 mẫu có ≥ 3 ô), "Gửi tới" từ "Kính gửi", ghi chú của mẫu, mẫu liên quan cùng văn bản, lưu ý chủ đề ngoài dữ liệu;
  tự mở mẫu khi tên khớp rõ (bỏ rerank 30–40 s). 23 câu biểu mẫu: 7 câu chuyển từ danh sách sang mở đúng mẫu kỳ vọng,
  16 không đổi. Bước 3–4 (crawl mẫu chính thức + mẫu tham khảo bên thứ ba, đã được phép 24/10) đang làm.

- 2026-10-24 — Mở rộng biểu mẫu, bước 1: sửa tên mẫu (bộ tách nhận "QUYẾT ĐỊNH Về việc…", tên xuống dòng, ô tiêu đề, cột
  tab của DOCX): 65 tên mẫu trong `legal_forms` + 17 tên trong catalog DOCX đổi, mẫu không có tên 10 → 1. Index lại
  `legal_forms` (snapshot trước, `legal_chunks` không đổi). 23 câu biểu mẫu: không câu nào kém đi.

- 2026-10-24 — Sửa lỗi thấy trên giao diện ("Tôi đang nghỉ việc, hãy giúp tôi soạn đơn xin trợ cấp thất nghiệp" → "chưa có
  mẫu đơn nghỉ việc"): chốt chặn đơn nghỉ việc chỉ bắt "đơn/mẫu (xin) nghỉ việc"; nhận "giúp tôi soạn/viết/điền" (đảo thứ
  tự) là nhờ soạn; lời từ chối soạn hộ **kèm mẫu phù hợp** (Pha 8) để người dùng tự xem và điền.
- 2026-10-24 — Viết lại `AGENTS.md` (cấu trúc repo, luồng, công tắc, lệnh, bản đồ tài liệu; bỏ giới hạn 300 dòng cho
  `.md`); tạo `STATE.md`.
- 2026-10-23 — Pha QU: cài Q1–Q5, node `understand`, đo Q3; bật `QU_ENABLED=1` trong `.env` theo yêu cầu. Đo nền độ phủ
  Điều 43/45; lượt QU dừng giữa chừng.
- 2026-10-23 — Sửa nhận diện biểu mẫu: "mẫu đề nghị", "làm/viết đơn", lỗi "hộ trợ"; từ chối "viết đơn giúp"; khớp từ tên
  mẫu (Mẫu 10 NĐ 374/2025 cho trợ cấp thất nghiệp); `docs/han_che.md` liên kết từ README.
- 2026-10-23 — Commit Pha 8 (xem toàn văn, tải DOCX gốc; phần điền đã gỡ), script đo độ trễ, danh sách văn bản/biểu mẫu.
- 2026-10-21 — Phần I biểu mẫu xong, tag `phase8-ok`.
