# STATE.md — Trạng thái hiện tại của dự án

> File này trả lời: **đang ở đâu, đang làm gì, chờ ai quyết gì, làm tiếp thế nào**. Cập nhật cuối mỗi việc có thay đổi
> trạng thái (quy trình: `AGENTS.md` mục 7). Báo cáo đầy đủ về tính năng/kỹ thuật: **`docs/bao_cao_tong_hop.md`**. Lịch sử
> theo thời gian: `docs/progress.md`. Quyết định: `docs/decisions.md`, `docs/decisions_2.md` (D1–D38). Hạn chế:
> `docs/han_che.md`.

**Cập nhật lần cuối:** 2026-11-03.

## 1. Vị trí hiện tại

| Mục | Giá trị |
|---|---|
| Nhánh đang làm | `query-understanding` (tách từ `before-qu` = `21dd755`); commit mới nhất: `git log -1` |
| Pha đang làm | **Hybrid search** (từ tag `before-hybrid`): code xong, `legal_chunks_hybrid` dựng xong 26/10, **chờ đo** |
| Pha vừa đóng | **Pha 8** (biểu mẫu: tìm theo nhu cầu, bản đọc/tải Word, trợ lý mẫu, 10 mẫu bổ sung) — tag `phase8-done` |
| Pha đã cài, chưa đo đủ | **Pha QU** (hiểu câu hỏi Q1–Q5): bật trên máy dev; độ phủ Q1+Q2 đo xong (= dense); Q5 lượt hỏng; chưa hồi quy đầu-cuối |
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
| `QU_ENABLED` | **1** (từ 30/10) | 1 | Bật mặc định sau hồi quy đầu-cuối 30/10 |
| `QU_MULTIQUERY` | **1** (từ 30/10) | 1 | Q5 đo 44/45 (+H17), ~225 token/câu |
| `HYBRID_ENABLED` | **0** | (chưa đặt) | Đo 30/10: không hơn dense → chủ dự án quyết giữ 0 |
| `CLARIFY_TOOL`, `RELATED_LOOKUP`, `CLARIFY_LOOKUP` | **1** (31/10, chủ dự án quyết) | (mặc định) | D43; **chưa đo hồi quy đầu-cuối** |
| `TOOLS_V2` | **0** | (chưa đặt) | Ca đêm + 3 tool mới (D40); chưa đo bộ chọn tool (tốn token) |

Backend phải **khởi động lại** sau khi đổi `.env` hoặc code (không dùng `--reload`).

## 3. Dữ liệu và index (không được đổi nếu không có yêu cầu)

| Collection | Điểm | Checksum (`python -m retrieval.checksum <tên>`) |
|---|---|---|
| `legal_chunks` | 13.196 | `46dc7fb2bd06f6cbc42b8b869373c5aa70f42fdcb9cae975c271da779d0dc2e7` (không đổi từ bản `final`) |
| `legal_forms` | 208 | `143ce3f6482808909a440ba9745b7462a9151a91c0a258c419536391a4768fc6` (24/10: 198 v1 + 10 bổ sung; trước đó `aefc3b48…`, `7059fe4d…`; snapshot Qdrant trước mỗi lần index) |
| `legal_chunks_hybrid` | 13.196 (dựng xong 26/10) | Dense + payload chép từ `legal_chunks`; sparse từ `be/embeddings_output/sparse_legal_chunks.jsonl` |

Sao lưu index luật: `../backup-index-20261021/`. Dữ liệu biểu mẫu bổ sung: `DATA/legal_forms/extra/` (sổ nguồn
`sources.json`, file gốc), Word `DATA/word/extra/`.

## 4. Đang làm

### 4.0 Tool tính toán: tái cấu trúc OOP + `TOOLS_V2` (từ tag `before-tools-oop`, 31/10) — code xong, **chưa commit**
- Mỗi tool là một lớp con `LegalTool` (`be/legal_tools/base.py`); tương đương từng byte trên 471 lượt đã ghi (D40).
- `TOOLS_V2=1`: ca đêm tính theo NĐ 145 Điều 57 (công thức +0,5 cũ sai), tool `night_work`, `probation`, `minimum_wage`, `unlawful_termination` (Điều 40/41, người dùng chọn 1 trong 4 cách tính lương, D41).
- Còn: (a) bộ câu dev cho 4 trường hợp mới + đo bộ chọn tool khi bật (~25–30 lượt gọi LLM, hỏi trước); (b) chủ dự án
  quyết `termination_reason` (đang hỏi nhưng không dùng); (c) schema `facts` nhóm theo tool (đổi hành vi LLM, phải đo);
  (d) lỗi có sẵn: số tháng BHTN + đã nhận trợ cấp > số tháng làm việc → rule ném `ValueError` thay vì hỏi lại.

### 4.1 Hybrid search — **dựng xong 26/10** (13.196 điểm, checksum `legal_chunks` trước = sau); việc còn lại: đo
- Lệnh (trong `be/`, chạy tiếp được nếu bị dừng): `..\venv\Scripts\python.exe -m retrieval.hybrid --build`
  (log `be/eval/results/hybrid_build.log`). Sau khi tính xong sparse, lệnh tự tạo `legal_chunks_hybrid`, chép điểm, kiểm
  checksum `legal_chunks` trước/sau và đếm 13.196 điểm.
- Tiến độ: **xong 26/10** (sparse 13.196/13.196, `legal_chunks_hybrid` 13.196 điểm). Chưa có lượt đo nào (30/10).
- **Khi xong: báo chủ dự án** (chủ dự án yêu cầu). Sau đó đo (không tốn token LLM):
  `HYBRID_ENABLED=0/1` × `QU_ENABLED=0/1` với `python -m eval.run_retrieval --mode base|qu --out <tên>` và
  `--cases traps` (15 câu bẫy số, `be/eval/golden_retrieval_traps.json`).
- Rồi: ghi kết quả vào `docs/bao_cao_tong_hop.md` §4.3 + `han_che.md`; hỏi chủ dự án có bật `HYBRID_ENABLED` không.

### 4.2 Pha QU — phần còn thiếu
1. Độ phủ Điều: `qu` (Q1+Q2) **đã đủ 45/45 câu** (`qu_retrieval_qu.json`, 23/10) — bằng đúng dense (43/43/42), Q1 không
   kích hoạt câu nào (bộ 45 câu không có câu "Điều X + văn bản"). `qu_mq` (Q5) **hỏng ở câu 5/45** (Qdrant từ chối kết
   nối; chỉ có `.log`) → chạy lại: `QU_ENABLED=1 QU_MULTIQUERY=1 python -m eval.run_retrieval --mode qu_mq --out
   qu_retrieval_qu_mq` (có gọi LLM: 1 lần/câu, ~45 lần, ước tính vài chục nghìn token — báo trước khi chạy).
2. Hồi quy đầu-cuối với QU bật (~500 nghìn token): **hỏi chủ dự án trước khi chạy**.

### 4.3 Tài liệu trình bày — đã hoàn thành
- Bộ `docs/legal-ai-slide-v2/`: 20 trang cho người ngoài nhóm; script liền mạch tăng thêm 41,3% so với bản trước, nhấn rõ ý tưởng/kỹ thuật; trang 17–18 giải thích sâu hơn, bỏ mã ca nội bộ. Dự kiến 20 phút nói, tổng phiên 20–25 phút, không chia điểm dừng thảo luận.
- Chỉ làm tài liệu/QA trình chiếu; không đổi công tắc, dữ liệu hoặc tiến trình hybrid. Kết quả QA: mục 5.
- Sửa phím S: presenter từng lỗi khi có bố cục lưu; thêm bản vá khởi tạo cục bộ, đóng gói ZIP và kiểm HTTP/file với cache cũ.

### 4.4 Chat input — hoàn thành 01/11
- Căn lề chữ và footer, padding textarea 16px; chỉ bật cuộn khi vượt 8 dòng, ẩn mũi tên scrollbar; giữ màu sắc/kích thước và logic.
- Khung trống cao 50px, bo 20px; textarea và nút gửi 32px cùng hàng, tự giãn tối đa 8 dòng rồi cuộn. Menu model, chú thích và cảnh báo quyền riêng tư giữ nguyên.
- Không đổi API/agent; backend chưa hủy request nên nút gửi chỉ bị khóa khi chờ. Kiểm tra: mục 5.

### 4.5 Báo cáo đồ án — hoàn thành 03/11
- Đã cập nhật nguồn và PDF trong `baocao/legal-ai`: tăng chiều sâu phương pháp, thêm sơ đồ, sắp lại kiến trúc/dữ liệu/kết quả và chỉnh bảy nhóm vấn đề nội dung đã rà soát. Giữ font; bản cũ có sao lưu. Chi tiết sửa và QA: `baocao/legal-ai/REVISION.md`.
- Không thay mã ứng dụng hoặc cấu hình; các việc kỹ thuật đang dở ở trên được giữ nguyên.

## 5. Số đo gần nhất

Báo cáo `baocao/legal-ai` (03/11): đã sắp lại mạch năm chương, thêm bốn sơ đồ phương pháp và ví dụ RRF, rút dữ liệu/ảnh phụ sang phụ lục, chỉnh kết luận theo số đo đã lưu. XeLaTeX exit 0, PDF 68 trang; kiểm 18 tệp TeX, font giữ nguyên, không thiếu ảnh/tham chiếu hoặc Overfull. Không đo mới ứng dụng; chi tiết `baocao/legal-ai/REVISION.md`.

Căn lề Composer (01/11): padding trái textarea 16px; chữ/nút gửi căn giữa, footer thẳng lề hai bên; khung giữ 50px. Chrome kiểm 1/8/9 dòng và xóa bớt: hidden/hidden/auto rồi hidden; 320/390/1365px light/dark đạt. Build đạt, lint không cảnh báo mới, offline 212/212.

Thu gọn Composer (01/11): Chrome đo khung trống 50px ở 320/390/1365px, light/dark; nút 32px cùng hàng và bám đáy khi nhiều dòng, cuộn sau 8 dòng. Enter/Shift+Enter và chọn model đạt với API giả lập. Build đạt, lint không cảnh báo mới, offline 212/212.

| Đo | Kết quả | File |
|---|---|---|
| Presenter S (24/10) | Tái hiện lỗi có cache; sau sửa 4/4 HTTP/file × clean/cached đạt, có notes/preview và đồng bộ; ZIP đã cập nhật | `docs/legal-ai-slide-v2/qa.md` |
| Slide cho người ngoài nhóm (24/10) | 2.689 → 3.799 từ (+41,3%); trang 17/18 +48,9%/+53,8%; 20 trang render, notes/ZIP đồng bộ; CSS giữ nguyên | `docs/legal-ai-slide-v2/qa.md` |
| Sửa script v2 (24/10) | 2.075 → 2.689 từ nói (+29,6%); 20 notes đồng bộ; hash slide khán giả/CSS không đổi; presenter và ZIP đạt | `docs/legal-ai-slide-v2/qa.md` |
| QA slide v2 (24/10) | 20/20 trang render; script đồng bộ; presenter hai chiều và ZIP độc lập đạt; lịch nói dự kiến 17 phút | `docs/legal-ai-slide-v2/qa.md` |
| Đóng Pha 8 (24/10, forms + QU bật) | golden_forms 12/12, held-out 8/8, Pha 8 dev 12/12 đúng loại; đúng mẫu 22/22; validator 32/32; nhãn mẫu tham khảo 3/3 | `be/eval/results/p8close_*.json`, `docs/phase8_results.md` |
| Câu luật bị bắt nhầm sang biểu mẫu | 0/139 | `eval.run_forms --misused` |
| TOOLS_V2 bộ chọn tool (31/10, gpt-5.6-sol, 1 lượt) | dev mới 24/24; golden_tools 18/21 (T05, D05 dao động — chạy lại đúng; **T06 hồi quy: bỏ trống annual_rate 4/5 lần khi bật, đúng khi tắt**); ~300k token | `tools_v2_dev_on.json`, `tools_v2_t06_stability.json` |
| TOOL_CONSOLIDATE + TOOLS_V2 (31/10, 1 lượt) | dev 33/34 (V31 dao động, chạy lại 2/2 đúng); **golden_tools 21/21 (T06 hết lỗi)**; câu rời rạc V25–V34: 1 bước cũ 7/10 (lặng lẽ chọn 1 trong 2 giá trị mâu thuẫn V28, V33) vs 2 bước 10/10; hỏi lại 2 lượt 2/3 → sửa prompt (in-sample) → 3/3; ~250k token | `tools_consolidate_on.json`, `tools_scattered_single.json`, `tools_consolidate_fix.json`, `tools_consolidate_memory*.log` |
| D43 đầu-cuối (31/10, CPU, TOOLS_V2+TOOL_CONSOLIDATE bật) | golden: citation 16/16, đúng Điều 15/16, từ chối 4/4, tool 10/10, calc 2/5 (C02/C03 như cũ; **C05 hồi quy do prompt ghép dữ kiện → đã sửa, 2/2**); held-out v2: 9/10 citation (W09 lượt tra gốc bị chặn → lớp 2 trả lời có nhãn `answered_related`), từ chối 2/2; 8 câu mơ hồ: menu 2/2, ngoài dữ liệu không bịa 2/2; câu thất bại chậm 200–240 s trên CPU; ~290k token. Cảnh báo FP6 là do TOOLS_V2 (làm thêm ban đêm nay được tính), không phải đổi model | `d43_golden.json`, `d43_heldout_v2.json`, `d43_vague.json`, `d43_avg_salary_fix.json` |
| Test offline | 212/212 (31/10); run_forms --misused 139/139 | `python -m unittest discover -s tests` |
| Độ phủ Điều, bản dense (QU tắt) | Top 20: 43/45; Top 5: 43/45 (trượt F01, H17); đủ mọi Điều ở Top 5: 42/45 | `qu_retrieval_base.json` |
| Độ phủ Điều, QU Q1+Q2 (23/10) | 43/45; 43/45; 42/45 — bằng dense; Q1 0/45 câu kích hoạt; Q2 đổi thứ tự Top 5 ở 4 câu | `qu_retrieval_qu.json` |
| Độ phủ Điều, QU + Q5 | Hỏng ở câu 5/45 (Qdrant ngắt) | `qu_retrieval_qu_mq.log` |
| Hybrid search | Dựng xong 26/10, **chưa đo lượt nào** | `hybrid_build.log` |
| Q3 nhận "hỏi mẫu" | dev 39/40 (in-sample); golden_forms 12/12; held-out 8/8; bắt nhầm 0/139 | `qu_intent.json` |
| Bản `final` (20/10) | citation golden 15/16, follow-up 8/14, held-out v2 8/10; tool 100%; chặn nhầm 0 | `final_report_notes.md` |

Kiểm tra chat input (01/11): build đạt; lint không có cảnh báo mới; 212/212 test offline đạt. Chrome với API giả lập: Enter/Shift+Enter, chọn model, menu bàn phím, loading và giới hạn 9 dòng đạt; bố cục 320/390/1365px ở cả light/dark không chồng lấn.

## 6. Chờ chủ dự án quyết định

Báo cáo (03/11): không phát sinh quyết định kỹ thuật; bản PDF đã cập nhật để chủ dự án đọc lại. Không đổi công tắc hoặc số liệu đánh giá gốc.

Chat input (01/11): không phát sinh quyết định chờ duyệt.

Bộ slide v2 không phát sinh quyết định kỹ thuật mới; các mục chờ dưới đây giữ nguyên.

| # | Việc | Phương án / ghi chú | Chi phí |
|---|---|---|---|
| 1 | ~~Bật `HYBRID_ENABLED`~~ | **Đã quyết 30/10: giữ 0** | — |
| 2 | **ColBERT / multi-vector** làm tầng chấm lại | **Đã chọn phương án B** (sau hybrid), **chưa thực thi** — chờ chủ dự án ra lệnh | ~5 giờ CPU, 3,5–7 GB đĩa |
| 3 | ~~Bật `QU_ENABLED` mặc định~~ | **Đã làm 30/10** (cùng `QU_MULTIQUERY`) | — |
| 4 | Bật `FORMS_ENABLED` mặc định trong code | GF06/HF02 nay đã đạt; Pha 8 đã đóng | — |
| 5 | Câu "không đủ căn cứ" do code viết khi không có trích dẫn | Tránh thông báo "có con số không tìm thấy" khó hiểu | Nhỏ, cần đo lại |
| 6 | Bổ sung luật việc làm / BHTN / BHXH | Chủ dự án cung cấp văn bản; index thêm có checksum | Lớn |
| 7 | Tăng tốc reranker (gọi trực tiếp; ONNX/DirectML) | Gọi trực tiếp đã đo ~2 lần nhanh hơn, cùng kết quả | Nhỏ; ONNX cần thêm thư viện |
| 8 | Trợ lý mẫu phương án B (LLM diễn giải có validator) | A đã làm | ~2–3k token/câu |
| 9 | Push / merge `mainV3` | — | — |

## 7. Vấn đề đã biết (chưa sửa)

- **D43 bật mặc định trước khi đo** (chủ dự án quyết 31/10): rủi ro câu ngoài phạm vi nhận "nội dung gần nhất" thay vì
  từ chối; câu gần nhất có thể lệch ý; thêm thời gian cho câu không trả lời được. Chi tiết: `docs/han_che.md`, D43.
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

- 2026-11-03 — Chỉnh `baocao/legal-ai` theo mạch báo cáo mẫu, giữ font: thêm sơ đồ RAG/RRF/phương pháp/dữ kiện, kết quả biểu mẫu và cấu hình đo; đưa chi tiết dữ liệu, ảnh phụ vào phụ lục. PDF 68 trang biên dịch đạt và được render kiểm; sửa cách diễn giải chỉ số/kết luận. Không sửa ứng dụng, không chạy eval mới, chưa commit/push.

- 2026-11-01 — Sửa giao diện: trạng thái "Đang tra cứu"/bước agent/khóa ô nhập theo từng đoạn chat (`pending[convId]`),
  vòng xoay cạnh đoạn chat đang chờ. Kiểm bằng Edge headless + backend SSE giả: 16/16 (code cũ trượt 7). Commit `4e1ba75`
  (chỉ frontend; thay đổi backend D40–D43 vẫn chưa commit).

- 2026-11-01 — Căn lề chat input/footer, căn giữa dòng đơn, chỉ cuộn khi vượt 8 dòng; khung vẫn 50px. Chrome light/dark + mobile và 1/8/9 dòng đạt; build/lint, 212 test offline đạt. Commit local riêng UI/ghi chú, không push.

- 2026-11-01 — Thu gọn chat input theo yêu cầu: khung trống 50px, textarea/nút gửi 32px cùng hàng, tối đa 8 dòng; không đổi logic và footer. Chrome light/dark + mobile, build/lint và 212 test offline đạt; commit local, không push.

- 2026-11-01 — Thiết kế lại Composer theo bố cục Claude: placeholder trống, menu model ở footer, giữ icon quyền riêng tư; có light/dark và mobile. Build/lint + Chrome UI đạt, 212/212 test offline; commit local riêng frontend và ghi chú này, không push. Thay đổi backend có sẵn không thuộc commit.

- 2026-10-31 — Đo D43 đầu-cuối (CPU, Kaggle tắt): không giảm chỉ số từ chối; menu đúng; C05 hồi quy (lớp ghép dữ kiện
  không nhận "lương bình quân 6 tháng cuối") → sửa prompt (in-sample), kiểm C05/A05/T04/V23 2/2. Việc tiếp: lọc "Điều
  gần nhất" theo điểm rerank (đang có Điều không liên quan); câu hỏi làm rõ cho chủ đề ngoài dữ liệu (thuế) nên nói rõ
  dữ liệu có thể không có.

- 2026-10-31 — D43: menu phép tính (lớp 0), tra cứu câu gần nhất có nhãn (lớp 2), câu hỏi làm rõ + Điều gần nhất (lớp 1),
  bật mặc định theo chủ dự án; `agent/fallback.py`, node `clarify`, `docs/graph.md` sinh lại. 212/212 test, misused
  139/139. Chưa đo hồi quy đầu-cuối; chưa commit.

- 2026-10-31 — `TOOL_CONSOLIDATE` (D42): chọn tool → ghép dữ kiện theo schema riêng, nhớ qua lượt hỏi lại, hỏi lại khi
  mâu thuẫn, gợi ý QU. Đo: golden_tools 21/21 (T06 hết), dev 33/34, câu rời rạc 10/10 (một bước cũ 7/10). Sửa prompt
  "một cụm cho nhiều dữ kiện" sau khi xem R1 (in-sample). 205/205 test. Chưa commit; chưa bật.

- 2026-10-31 — Lương tối thiểu vùng: không nêu vùng → mặc định Vùng I, nói rõ giả định + bảng 4 vùng (chủ dự án quyết).
  196/196 test. Chờ thảo luận: lớp LLM trước tool (QU → tool).

- 2026-10-31 — Đo bộ chọn tool với `TOOLS_V2=1` (`eval/golden_tools_v2.json`, 24 câu dev): 24/24; bộ cũ 18/21, trong đó
  T06 hồi quy thật (LLM bỏ trống lãi suất khi schema facts phẳng ~30 trường). Chưa bật; hướng sửa: nhóm facts theo tool.

- 2026-10-31 — Tool `lao_dong.unlawful_termination` (Điều 40/41) sau `TOOLS_V2`: 4 cách tính lương do người dùng chọn
  (`WageBasis`), thời hạn báo trước do code tính, hỏi theo vòng có dòng tham khảo; hook `cross_check`, `context` trong
  `LegalTool`. 195/195 test; tắt công tắc vẫn giống từng byte. D41. Chưa commit.

- 2026-10-31 — **Tool OOP + `TOOLS_V2`** (tag `before-tools-oop`): `LegalTool`/`Param`, mỗi tool một lớp, runner/render
  chung; snapshot 471 lượt giống từng byte khi tắt; 183/183 test đạt (thêm `tests/test_tools_v2.py`). Phát hiện công thức
  làm thêm ban đêm cũ sai (Điều 57). Chưa commit, chưa đo LLM. D40.

- 2026-10-30 — **Đóng Pha QU và hybrid**: `QU_ENABLED`, `QU_MULTIQUERY` mặc định 1; `HYBRID_ENABLED` giữ 0 (chủ dự án quyết). Commit `546940f`, tag `qu-ok`, `hybrid-done`, bundle `../backup-qu-hybrid.bundle` (nhắc chép ra ổ khác). Thay đổi `be/legal_tools/` đang dở trong thư mục làm việc **không** thuộc commit này.

- 2026-10-30 — **Đo xong (chỉ GPU Kaggle, 0 lần rơi về CPU):** hybrid 42/45 (dense 43/45; mất H02), bẫy số giống dense
  → **khuyến nghị giữ `HYBRID_ENABLED=0`**. Q5 44/45 (+H17, ~225 token/câu). Hồi quy QU: citation golden 14→16/16, held-out
  v2 8→10/10, tools 100%, chặn nhầm 0. Kết quả: `bao_cao_tong_hop.md` §4.3, §5.3. Thêm công tắc `RERANK_REQUIRE_REMOTE`
  (test đạt). Chờ chủ dự án: bật `QU_ENABLED` mặc định? bật `QU_MULTIQUERY`? commit + tag?
- 2026-10-30 — Chủ dự án duyệt token cho đo Q5 + hồi quy đầu-cuối QU. Sao lưu 3 collection vào
  `../backup-index-20261030/` (snapshot + SHA256; checksum legal_chunks/legal_forms khớp). **Đang chạy nền** (CPU rerank,
  `FORMS_ENABLED=1 QU_ENABLED=1 HYBRID_ENABLED=0`): `qu_retrieval_qu_mq` → `qu_e2e_{golden,golden_tools,golden_heldout_validator_v2}`.
  Bị ngắt: chạy lại bộ chưa có `.json`. Lưu ý: container `legal-qdrant` không có volume (dữ liệu trong lớp container).

- 2026-10-30 — Cập nhật trạng thái hybrid + QU trong `docs/bao_cao_tong_hop.md` (§4.3, §5.3, §13.3, §15), chương B
  (B.7.2) và file này, từ file kết quả đã lưu (không chạy đo mới). Sửa ghi nhầm "QU dừng ở 25/45": lượt `qu` đã đủ 45/45.

- 2026-10-30 — Rerank GPU: notebook chấm thử 1 cặp sau khi nạp model (lần gọi đầu từng ReadTimeout); `RERANK_TIMEOUT_S` mặc định 10 → 30; thêm `PRELOAD_MODELS` (mặc định 0) nạp model khi khởi động backend (`api/main.py` lifespan). D39, bảng công tắc AGENTS, han_che, run.md §5. 171/171 test đạt. Commit ở máy (không push). Còn: so đủ 47 câu CPU/GPU (việc 4), đo đầu-cuối (việc 5, tốn token).

- 2026-10-26 — Rerank GPU qua Kaggle sau `RERANK_URL` (mặc định tắt, dự phòng CPU): `embeddings/bge_reranker.py`, `tests/test_reranker_remote.py` (167/167 test đạt), `remote_rerank/kaggle_server.{py,ipynb}`, `docs/run.md` §5. Kiểm nhanh 3 câu golden: L02/L03 Top 5 trùng tập và thứ tự, lệch tối đa 4,9e-4 / 1,29e-3 (FP16 vs FP32), rerank 90–127 s → ~1,4 s; L01 ReadTimeout lần gọi đầu (khởi động GPU) → cpu_fallback; tắt Kaggle → cpu_fallback (HTTP lỗi, 1,3 s). Chưa đủ bằng chứng (việc 4: 47 câu). Chưa commit; chưa ghi D39.

- 2026-10-26 — Dựng xong `legal_chunks_hybrid`: 13.196 điểm (written 13.196), checksum `legal_chunks` trước = sau = `46dc7fb2…`. Qdrant được bật lại bằng `docker start legal-qdrant` (`docker compose up` lỡ tạo volume rỗng `chatbot_qdrant_storage` + network `chatbot_default`, chưa xóa). Kế hoạch tiếp: thử rerank GPU (Kaggle) sau `RERANK_URL`, chờ chủ dự án duyệt gửi dữ liệu ra ngoài.

- 2026-10-24 — Đồng bộ speech.json người dùng vừa sửa sang script-keywords.md, notes trong index.html và ZIP của bộ slide v2. Build thành công; đối chiếu trực tiếp 20/20 trang và ZIP đạt. verify.py cũ dừng ở điều kiện tăng độ dài 38–42% của lần sửa trước (nội dung mới tăng 91,3%); chưa chạy lại render, không sửa speech.json.

- 2026-10-24 — **Sửa presenter S**: lỗi đọc bố cục lưu trước khởi tạo biến runtime. Bản vá cục bộ `presenter-fix.js`, không sửa vendor; tái hiện trước sửa và kiểm sau sửa HTTP/file × cache đạt. ZIP cập nhật, slide/script giữ nguyên.
- 2026-10-24 — **Slide cho người ngoài nhóm**: giữ trang 17 nhưng giải thích chỉ số, bỏ mã ca nội bộ; làm rõ nút thắt và phép thử ở trang 18. Script tăng 41,3%, mạch nói dự kiến 20 phút, không chú trọng thảo luận; không thay ứng dụng/index/số đo.
- 2026-10-24 — **Script v2**: chuyển thành lời thoại liền mạch, keyword nhấn đậm; tăng 29,6% phần nói theo yêu cầu. Giữ nguyên 20 slide khán giả (kiểm hash), đồng bộ notes/Markdown/ZIP; không thay ứng dụng hoặc dữ liệu.
- 2026-10-24 — **Slide v2** `docs/legal-ai-slide-v2/`: 20 trang từ báo cáo tổng hợp mới; script keyword và liên kết kỹ thuật, 17 phút nói + 3–8 phút thảo luận. QA 20/20, presenter và ZIP đạt; không thay ứng dụng/index/công tắc, không gọi eval mới.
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
