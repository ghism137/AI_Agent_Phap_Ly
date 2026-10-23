# STATE.md — Trạng thái hiện tại của dự án

> File này trả lời: **đang ở đâu, đang làm gì, chờ ai quyết gì, làm tiếp thế nào**. Cập nhật cuối mỗi việc có thay đổi
> trạng thái (quy trình: `AGENTS.md` mục 7). Báo cáo đầy đủ về tính năng/kỹ thuật: **`docs/bao_cao_tong_hop.md`**. Lịch sử
> theo thời gian: `docs/progress.md`. Quyết định: `docs/decisions.md`, `docs/decisions_2.md` (D1–D38). Hạn chế:
> `docs/han_che.md`.

**Cập nhật lần cuối:** 2026-10-24.

## 1. Vị trí hiện tại

| Mục | Giá trị |
|---|---|
| Nhánh đang làm | `query-understanding` (tách từ `before-qu` = `21dd755`); commit mới nhất: `git log -1` |
| Pha đang làm | **Hybrid search** (từ tag `before-hybrid`): code xong, **đang dựng dữ liệu sparse** |
| Pha vừa đóng | **Pha 8** (biểu mẫu: tìm theo nhu cầu, bản đọc/tải Word, trợ lý mẫu, 10 mẫu bổ sung) — tag `phase8-done` |
| Pha đã cài, chưa đo đủ | **Pha QU** (hiểu câu hỏi Q1–Q5): bật trên máy dev, chưa hồi quy đầu-cuối |
| Bản nộp đã đóng băng | tag `final` = `c3dbe55` (không đổi) |
| Remote | **Chưa push gì.** `mainV3` (= `d2a8d36`) chưa merge. Chờ chủ dự án |
| Bundle sao lưu mới nhất | `../backup-phase8-done.bundle` (24/10, gồm Pha 8, QU, code hybrid). Nhắc chủ dự án chép ra ổ khác |

### Tag mốc
`phase0-ok` … `phase7-ok`, `final` (c3dbe55), `before-forms` (2d659ab), `phase8-ok` (0990d64), `before-qu` (21dd755),
`phase8-done`, `before-hybrid`.

## 2. Công tắc

| Biến | Mặc định trong code | Đang đặt trong `be/.env` (máy dev) | Ghi chú |
|---|---|---|---|
| `USE_GRAPH` | 1 | (mặc định) | Agent LangGraph |
| `FORMS_ENABLED` | **0** | **1** | GF06/HF02 nay đã đạt; bật mặc định chờ chủ dự án quyết (mục 6) |
| `FORMS_PHASE8` | 1 | (mặc định) | Bản đọc, tải Word, trợ lý mẫu |
| `QU_ENABLED` | **0** | **1** | Chủ dự án bật trên máy (23/10); mặc định code chờ hồi quy đầu-cuối |
| `QU_MULTIQUERY` | 0 | 0 | Chưa có số đo |
| `HYBRID_ENABLED` | **0** | (chưa đặt) | Chỉ bật sau khi dựng xong `legal_chunks_hybrid` và đo |

Backend phải **khởi động lại** sau khi đổi `.env` hoặc code (không dùng `--reload`).

## 3. Dữ liệu và index (không được đổi nếu không có yêu cầu)

| Collection | Điểm | Checksum (`python -m retrieval.checksum <tên>`) |
|---|---|---|
| `legal_chunks` | 13.196 | `46dc7fb2bd06f6cbc42b8b869373c5aa70f42fdcb9cae975c271da779d0dc2e7` (không đổi từ bản `final`) |
| `legal_forms` | 208 | `143ce3f6482808909a440ba9745b7462a9151a91c0a258c419536391a4768fc6` (24/10: 198 v1 + 10 bổ sung; trước đó `aefc3b48…`, `7059fe4d…`; snapshot Qdrant trước mỗi lần index) |
| `legal_chunks_hybrid` | đang dựng | Dense + payload chép từ `legal_chunks`; sparse từ `be/embeddings_output/sparse_legal_chunks.jsonl` |

Sao lưu index luật: `../backup-index-20261021/`. Dữ liệu biểu mẫu bổ sung: `DATA/legal_forms/extra/` (sổ nguồn
`sources.json`, file gốc), Word `DATA/word/extra/`.

## 4. Đang làm

### 4.1 Hybrid search — dựng sparse (chạy ngầm)
- Lệnh (trong `be/`, chạy tiếp được nếu bị dừng): `..\venv\Scripts\python.exe -m retrieval.hybrid --build`
  (log `be/eval/results/hybrid_build.log`). Sau khi tính xong sparse, lệnh tự tạo `legal_chunks_hybrid`, chép điểm, kiểm
  checksum `legal_chunks` trước/sau và đếm 13.196 điểm.
- Tiến độ: **5.248 / 13.196** đoạn lúc viết (24/10). Đoạn ngắn chạy trước; phần còn lại chậm hơn; ước tính còn vài giờ.
- **Khi xong: báo chủ dự án** (chủ dự án yêu cầu). Sau đó đo (không tốn token LLM):
  `HYBRID_ENABLED=0/1` × `QU_ENABLED=0/1` với `python -m eval.run_retrieval --mode base|qu --out <tên>` và
  `--cases traps` (15 câu bẫy số, `be/eval/golden_retrieval_traps.json`).
- Rồi: ghi kết quả vào `docs/bao_cao_tong_hop.md` §4.3 + `han_che.md`; hỏi chủ dự án có bật `HYBRID_ENABLED` không.

### 4.2 Pha QU — phần còn thiếu
1. Đo độ phủ Điều cho QU (đo nền đã có; QU dừng ở 25/45) — gộp vào lượt đo 4 cấu hình ở 4.1.
2. Hồi quy đầu-cuối với QU bật (~500 nghìn token): **hỏi chủ dự án trước khi chạy**.

## 5. Số đo gần nhất

| Đo | Kết quả | File |
|---|---|---|
| Đóng Pha 8 (24/10, forms + QU bật) | golden_forms 12/12, held-out 8/8, Pha 8 dev 12/12 đúng loại; đúng mẫu 22/22; validator 32/32; nhãn mẫu tham khảo 3/3 | `be/eval/results/p8close_*.json`, `docs/phase8_results.md` |
| Câu luật bị bắt nhầm sang biểu mẫu | 0/139 | `eval.run_forms --misused` |
| Test offline | 160/160 | `python -m unittest discover -s tests` |
| Độ phủ Điều, bản dense (QU tắt) | Top 20: 43/45; Top 5: 43/45 (trượt F01, H17); đủ mọi Điều ở Top 5: 42/45 | `qu_retrieval_base.json` |
| Q3 nhận "hỏi mẫu" | dev 39/40 (in-sample); golden_forms 12/12; held-out 8/8; bắt nhầm 0/139 | `qu_intent.json` |
| Bản `final` (20/10) | citation golden 15/16, follow-up 8/14, held-out v2 8/10; tool 100%; chặn nhầm 0 | `final_report_notes.md` |

## 6. Chờ chủ dự án quyết định

| # | Việc | Phương án / ghi chú | Chi phí |
|---|---|---|---|
| 1 | Bật `HYBRID_ENABLED` | Sau khi dựng xong và đo 4 cấu hình (mục 4.1) | 0 token |
| 2 | **ColBERT / multi-vector** làm tầng chấm lại | **Đã chọn phương án B** (sau hybrid), **chưa thực thi** — chờ chủ dự án ra lệnh | ~5 giờ CPU, 3,5–7 GB đĩa |
| 3 | Hồi quy đầu-cuối QU → bật `QU_ENABLED` mặc định | Chạy rồi mới đổi mặc định | ~500k token |
| 4 | Bật `FORMS_ENABLED` mặc định trong code | GF06/HF02 nay đã đạt; Pha 8 đã đóng | — |
| 5 | Câu "không đủ căn cứ" do code viết khi không có trích dẫn | Tránh thông báo "có con số không tìm thấy" khó hiểu | Nhỏ, cần đo lại |
| 6 | Bổ sung luật việc làm / BHTN / BHXH | Chủ dự án cung cấp văn bản; index thêm có checksum | Lớn |
| 7 | Tăng tốc reranker (gọi trực tiếp; ONNX/DirectML) | Gọi trực tiếp đã đo ~2 lần nhanh hơn, cùng kết quả | Nhỏ; ONNX cần thêm thư viện |
| 8 | Trợ lý mẫu phương án B (LLM diễn giải có validator) | A đã làm | ~2–3k token/câu |
| 9 | Push / merge `mainV3` | — | — |

## 7. Vấn đề đã biết (chưa sửa)

- Q1 không nhận viết tắt "BLLĐ"/"BLDS" không kèm năm; Q2 chưa xử lý phủ định ("không phải tăng ca").
- Câu vừa hỏi mẫu vừa hỏi thủ tục chỉ nhận phần mẫu; mỗi câu chỉ 1 kết quả tool; các ý tra lần lượt.
- HF02, HF06 không còn là held-out độc lập (đã xem trước khi sửa).
- Mẫu tham khảo của bên thứ ba chưa đối chiếu pháp lý; chưa có mẫu hòa giải tranh chấp lao động, hợp đồng thử việc riêng.
- Danh sách "thông tin cần chuẩn bị" của trợ lý mẫu lấy nguyên văn nhãn nên có nhiễu.
- Đầy đủ: `docs/han_che.md`.

## 8. Thay đổi chưa commit trong thư mục làm việc (không do agent tạo — không commit khi chưa được phép)

`README.md` (M), `docs/cau_truc_du_an.md` (M), `docs/bao_cao_du_lieu.md`, `docs/bao_cao_query_understanding.md`,
`docs/legal-ai-slides/`, `docs/legal-ai-slides-short/`, `.agents/`, `skills-lock.json`. Ngày 24/10, agent chỉ thêm một dòng
dẫn tới báo cáo tổng hợp ở đầu `cau_truc_du_an.md`, `bao_cao_du_lieu.md`, `bao_cao_query_understanding.md` (theo yêu cầu
tổng hợp báo cáo).

## 9. Nhật ký gần đây (mới nhất ở trên; cũ hơn: `docs/progress.md`)

- 2026-10-24 — **Báo cáo tổng hợp** `docs/bao_cao_tong_hop.md` (gộp cấu trúc, chương A, chương B, số liệu final, biểu mẫu,
  hiệu năng, hạn chế; mỗi kỹ thuật: là gì → vì sao → liên kết → bằng chứng → giới hạn). Ghi D33–D38 vào `decisions_2.md`;
  cập nhật `progress.md`, `future_work.md`, `AGENTS.md` (bản đồ tài liệu). ColBERT: chủ dự án chọn phương án B, chưa làm.
- 2026-10-24 — **Đóng Pha 8**, tag `phase8-done` (chi tiết mục 5); bundle `../backup-phase8-done.bundle`.
- 2026-10-24 — Hybrid search: `retrieval/hybrid.py`, `HYBRID_ENABLED`, bộ dev 15 câu bẫy số; đang dựng sparse (lô sắp theo
  độ dài sau khi lượt đầu quá chậm).
- 2026-10-24 — Mở rộng biểu mẫu: sửa tên mẫu (65 + 17), trợ lý mẫu, 1 mẫu chính thức + 9 mẫu tham khảo LuatVietnam;
  `legal_forms` 208 điểm. TVPL trả 403 → không dùng. NĐ 24/2018 không có mẫu đơn khiếu nại.
- 2026-10-24 — Sửa lỗi giao diện "Tôi đang nghỉ việc, hãy giúp tôi soạn đơn xin trợ cấp thất nghiệp": từ chối soạn hộ kèm mẫu.
- 2026-10-24 — Viết lại `AGENTS.md`; tạo `STATE.md`.
- 2026-10-23 — Pha QU (Q1–Q5); Pha 8; sửa nhận diện biểu mẫu.
