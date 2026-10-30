# Chương bổ sung B — Hiểu câu hỏi (Query Understanding) và các kỹ thuật Query Translation

> **Bản tổng hợp mới nhất:** `docs/bao_cao_tong_hop.md` (24/10/2026) gộp file này cùng các báo cáo khác; khi số liệu khác nhau, theo bản tổng hợp.

Phần của báo cáo đồ án (đi kèm `docs/cau_truc_du_an.md`). Kế hoạch gốc: `docs/query_understanding_plan.md`. Mã:
`be/query/` (7 tệp, ~380 dòng), node `understand` trong `be/agent/`. Commit `912466d` (tính năng), `205a035` (đo Q3),
`269bb92` (nhãn giao diện), `e6a274a` (test, sơ đồ). Trạng thái: **sau công tắc `QU_ENABLED`, mặc định tắt** cho đến
khi đo xong (B.7).

## B.1 Vấn đề

Trước Pha QU, câu hỏi được đưa **nguyên văn** vào embedding; phần "hiểu câu hỏi" rải ở 6 chỗ (chuẩn hóa Unicode, viết
lại câu nối tiếp, phân loại embedding, regex biểu mẫu, tách ý, bộ chọn tool). Các lỗi quan sát được:

| Hiện tượng | Ví dụ / ca trong bộ đánh giá | Hậu quả |
|---|---|---|
| Người dùng nói từ đời thường, văn bản luật dùng thuật ngữ | "nghỉ phép năm" ≠ "nghỉ hằng năm" (V05); "tăng ca", "đuổi việc" | Tìm sót Điều đúng; bộ chọn tool không nhận ra |
| Lỗi chính tả, cách nói lạ | "viết đơn xin hộ trợ thất nghiệp" | Từ khóa biểu mẫu trượt, bị từ chối nhầm |
| Đã nêu rõ "Điều 35 BLLĐ" vẫn tìm theo nghĩa | — | Tốn ~100 giây rerank cho câu đã biết đáp án nằm ở đâu |
| Chủ đề đã biết là **không có** trong dữ liệu | Thủ tục hưởng trợ cấp thất nghiệp | Tra 112 giây rồi bị validator chặn |
| Tìm sót Điều đúng | F04, FU13, H17, MS02, MS04 | Câu trả lời thiếu căn cứ |

## B.2 Cơ sở lý thuyết: Query Translation

*Query translation* là nhóm kỹ thuật biến câu hỏi của người dùng thành (các) truy vấn phù hợp hơn với kho tài liệu
trước khi truy xuất. Bảng dưới đối chiếu các kỹ thuật phổ biến với những gì dự án dùng:

| Kỹ thuật | Ý tưởng | Trong dự án | Ở đâu |
|---|---|---|---|
| Query rewriting (theo ngữ cảnh hội thoại) | Viết lại câu nối tiếp thành câu độc lập | **Có** (Pha 1) | `rag/reflection.rewrite_followup` |
| Query decomposition | Tách câu nhiều ý thành câu con | **Có** (Pha 4, D29) | `agent/planner.py` (node `split`) |
| Routing (semantic/logical) | Chọn nhánh xử lý / miền dữ liệu | **Có** | `router/semantic_router.py`, `tool_router.py` |
| Query structuring (metadata filter) | Bóc thực thể có cấu trúc → truy vấn có bộ lọc | **Có — Q1** | `query/refs.py` |
| Query expansion (từ điển thuật ngữ) | Thêm từ đồng nghĩa/thuật ngữ vào truy vấn | **Có — Q2** | `query/terms.py` |
| Intent classification + spelling normalization | Xác định ý định, sửa lỗi chính tả | **Có — Q3** | `query/intent.py` |
| Scope detection | Nhận câu hỏi nằm ngoài kho dữ liệu | **Có — Q4** | `query/scope.py` |
| Multi-query + RAG-Fusion (RRF) | Sinh nhiều cách hỏi, gộp kết quả bằng Reciprocal Rank Fusion | **Có — Q5** (công tắc riêng) | `query/retriever.py` |
| HyDE (Hypothetical Document Embeddings) | LLM viết "đoạn tài liệu giả" rồi lấy vector của nó để tìm | **Không dùng** | — |
| Step-back prompting | Hỏi câu tổng quát hơn trước | Chưa áp dụng | — |

**Vì sao không dùng HyDE:** đoạn luật giả do LLM viết dễ chứa con số, số Điều, tên văn bản bịa; vector của nó kéo kết
quả tìm về những đoạn khớp với nội dung bịa. Điều này đi ngược nguyên tắc cốt lõi của dự án (căn cứ phải đến từ dữ
liệu thật, `AGENTS.md`).

**Nguyên tắc chung của Pha QU:**
1. **LLM chỉ đề xuất, code kiểm tra.** Mọi đầu ra LLM (câu chuẩn hóa, câu hỏi biến thể) qua bộ kiểm bằng code; không
   đạt thì bỏ.
2. Kết quả hiểu câu hỏi **không dùng để trả lời hay tính toán**; dữ kiện cho tool vẫn lấy từ lời người dùng.
3. Ưu tiên kỹ thuật **không gọi LLM** (Q1, Q2, Q4); LLM chỉ dùng ở vùng xám (Q3) hoặc khi bật Q5.
4. **Thêm, không thay:** thuật ngữ được nối vào câu gốc; câu gốc luôn còn trong truy vấn.
5. LLM lỗi hoặc hết token → quay về luồng cũ, không làm hỏng câu trả lời.

## B.3 Vị trí trong hệ thống

```mermaid
flowchart TD
  Q[Câu hỏi] --> RW[rewrite<br/>viết lại câu nối tiếp]
  RW --> RT[route<br/>intent + lĩnh vực]
  RT -->|chitchat| CC[chitchat]
  RT --> UN[understand — Pha QU<br/>Q3 ý định biểu mẫu · Q4 ngoài dữ liệu<br/>ghi nhận Q1 tham chiếu, Q2 thuật ngữ]
  UN -->|Q4 khớp| END1[Trả lời ngay bằng code<br/>status insufficient_context]
  UN -->|Q3: hỏi mẫu| FL[form_lookup<br/>dùng câu đã sửa chính tả]
  UN -->|còn lại| SP[split → tool → plan → execute]
  SP --> UR{{UnderstandingRetriever}}
  UR -->|Q1: có Văn bản + Điều| DIR[Lấy thẳng các chunk của Điều<br/>bộ lọc payload Qdrant]
  UR -->|Q5 bật| MQ[Q2 + 2 biến thể LLM → 3 × dense Top 20<br/>→ RRF → rerank 1 lần → Top 5]
  UR -->|mặc định| DN[Q2: câu + thuật ngữ → dense Top 20 → rerank Top 5]
```
Hai điểm gắn vào mã có sẵn, không viết lại luồng cũ:
- **Node `understand`** (`agent/nodes.py`) nằm giữa `route` và `split`/`form_lookup`. Cạnh sau nó do code quyết định
  (`_after_understand` trong `agent/graph.py`): có câu trả lời Q4 → kết thúc; Q3 nói "hỏi mẫu" và `FORMS_ENABLED=1` →
  `form_lookup`; còn lại → `split`.
- **Lớp bọc retriever** `UnderstandingRetriever` (`query/retriever.py`) có cùng giao diện `search() → (top_20, top_5)`
  với `RerankingRetriever`, được lắp ở `api/main.py`; các bước sau (prompt, validator) không đổi.

## B.4 Chi tiết từng kỹ thuật

### Q1 — Query structuring: tra thẳng theo tham chiếu (không LLM)
**Mục tiêu:** người dùng nêu rõ "Điều X của văn bản Y" thì lấy đúng Điều đó, không tìm theo nghĩa.
**Thuật toán** (`refs.direct_refs`, `refs.fetch_articles`):
1. Nhận diện văn bản được nhắc: theo tên chính thức/bí danh (3 văn bản có trong `official_doc_names.json`) hoặc theo
   dạng "số/năm" (`145/2020` → `145_2020_…`), chỉ giữ văn bản **có trong index**.
2. Bóc số Điều bằng bộ đọc tham chiếu của validator (`validator.numbers.references`).
3. Chỉ kích hoạt khi: **đúng 1 văn bản**, 1–3 Điều, và **mọi** Điều đều tồn tại trong văn bản đó (bảng `articles_by_doc`
   đọc từ payload Qdrant). Điều không tồn tại để bước kiểm tra D32 xử lý.
4. `scroll` Qdrant với bộ lọc `doc_name = Y` và `article ∈ {"Điều X", …}` (không dùng vector), sắp theo Khoản/Điểm.
5. ≤ 5 chunk → dùng luôn, **bỏ qua reranker**; nhiều hơn → rerank để lấy 5.
**Ví dụ (chạy thật):** "Điều 35 Bộ luật Lao động quy định gì?" → `[("VBPLHN2026", "35")]`; "Điều 7 Nghị định
145/2020/NĐ-CP" → `[("145_2020_ND-CP_459400", "7")]`; "Điều 999 Bộ luật Lao động" → `[]` (không có Điều 999).
**Lợi ích:** bỏ ~100 giây rerank, trả đúng toàn văn Điều được hỏi. **Giới hạn:** văn bản chỉ nêu bằng tên chung mà
không có trong bảng tên (ví dụ "Bộ luật Hàng hải") hoặc câu nêu 2 văn bản thì không kích hoạt.

### Q2 — Query expansion: từ đời thường → thuật ngữ pháp lý (không LLM)
**Mục tiêu:** thu hẹp khoảng cách từ vựng giữa người dùng và văn bản luật.
**Thuật toán** (`terms.legal_terms`, `terms.expand`): bảng 23 cặp (biểu thức chính quy trên câu hỏi → thuật ngữ),
duyệt theo thứ tự; bỏ thuật ngữ đã có trong câu; nối vào **cuối** câu dạng `"… (thuật ngữ: a; b)"`. Cả dense search
và reranker đều thấy câu gốc lẫn thuật ngữ.

| Nhóm | Ví dụ cặp trong bảng |
|---|---|
| Lao động | nghỉ phép / phép năm → nghỉ hằng năm; tăng ca / làm ngoài giờ → làm thêm giờ; đuổi việc → người sử dụng lao động đơn phương chấm dứt HĐLĐ; tự nghỉ việc → người lao động đơn phương chấm dứt HĐLĐ; nợ lương → trả lương, thời hạn trả lương; có bầu → lao động nữ mang thai; sinh con → chế độ thai sản |
| Dân sự | tiền cọc → đặt cọc; mượn tiền → hợp đồng vay tài sản; trả trễ → chậm thực hiện nghĩa vụ trả tiền; của thừa kế → thừa kế |
| Hình sự, tố tụng | ăn trộm → tội trộm cắp tài sản; đánh người → tội cố ý gây thương tích; ngồi tù → hình phạt tù; bị giam → tạm giam; đi kiện → khởi kiện |
| Viết tắt | BHXH, BHTN, BHYT, HĐLĐ, NLĐ, NSDLĐ, sếp/ông chủ → người sử dụng lao động |

**Ví dụ (chạy thật):**
| Câu hỏi | Truy vấn sau Q2 |
|---|---|
| Nghỉ phép năm được mấy ngày? | `… (thuật ngữ: nghỉ hằng năm)` |
| Tăng ca ngày chủ nhật tính lương sao? | `… (thuật ngữ: làm thêm giờ)` |
| Tôi bị sếp đuổi việc thì có được bồi thường không? | `… (thuật ngữ: người sử dụng lao động đơn phương chấm dứt hợp đồng lao động; người sử dụng lao động)` |
| Tôi muốn đi kiện công ty | `… (thuật ngữ: khởi kiện)` |
| Điều kiện của hợp đồng là gì? | không đổi ("kiện" trong "điều kiện" không bị bắt nhầm) |

**Thiết kế chống bắt nhầm:** mỗi mẫu được viết hẹp; ví dụ "kiện" chỉ khớp khi là động từ ("đi/muốn/bị… kiện",
"kiện công ty") vì "kiện" xuất hiện khắp nơi ("điều kiện", "sự kiện", "bưu kiện").

### Q3 — Phân loại ý định "hỏi biểu mẫu" + chuẩn hóa chính tả (bậc thang, LLM chỉ ở vùng xám)
**Mục tiêu:** quyết định câu hỏi đi nhánh biểu mẫu hay nhánh tra luật, kể cả khi người dùng viết sai chính tả hoặc
không dùng từ khóa.
**Bậc thang 3 tầng** (`intent.IntentClassifier.classify`):
1. **Từ khóa** (`forms.detect.is_form_question`, có sẵn): khớp → "hỏi mẫu", dừng.
2. **Embedding:** BGE-M3 mã hóa 15 câu ví dụ hỏi mẫu và 14 câu ví dụ hỏi luật (một lần mỗi tiến trình).
   `margin = max cos(câu, ví dụ mẫu) − max cos(câu, ví dụ luật)`. `margin ≥ 0,16` → hỏi mẫu; `margin ≤ 0` → hỏi luật.
3. **LLM ở vùng xám** `0 < margin < 0,16`: gọi một lần, `reasoning_effort = none`, trả JSON theo schema
   `{form_request: bool, normalized: string}`; prompt cấm trả lời câu hỏi và cấm diễn giải.

**Kiểm tra câu chuẩn hóa** (`checked_normalization`): chỉ nhận khi (a) tập con số giữ nguyên, và (b) độ giống chuỗi
`difflib.SequenceMatcher ≥ 0,8` so với câu gốc. Ví dụ thật: "giấy xác nhận … có sẵn mẫu chưa" → nhận bản viết hoa chữ
đầu; "nghỉ phép 12 ngày" → "nghỉ phép 14 ngày" bị **bỏ** (đổi con số). Câu đã chuẩn hóa được `form_lookup` dùng để tìm mẫu.
**Khi LLM lỗi:** lấy phía của margin (`margin > 0,08` → hỏi mẫu), ghi `by = llm_error`.
**Chọn ngưỡng:** đặt trên bộ phát triển `golden_query_variants.json` (40 câu: 20 hỏi mẫu, 20 hỏi luật, viết trước khi
đặt ngưỡng) và 139 câu luật cũ; câu luật có margin lớn nhất 0,148 (QV39), câu mẫu nhỏ nhất 0,006 (QV12). Không chỉnh
theo `golden_forms_heldout.json`. Ngưỡng cố định là điểm cần hiệu chỉnh lại khi có thêm dữ liệu.

### Q4 — Nhận diện chủ đề ngoài dữ liệu (không LLM)
**Mục tiêu:** chủ đề **đã kiểm chứng** là không có trong dữ liệu thì trả lời ngay, nói rõ lý do, thay vì tra ~110 giây
rồi bị chặn.
**Thuật toán** (`scope.out_of_scope`): danh sách **hẹp** các chủ đề, mỗi chủ đề có `match` (regex), `unless` (regex
ngoại lệ) và câu trả lời viết sẵn. Bỏ qua khi Q3 nói hỏi mẫu hoặc câu có nhiều ý (`needs_plan`).
Hiện có **1 chủ đề**: điều kiện/thủ tục/hồ sơ/mức hưởng **trợ cấp thất nghiệp** — dữ liệu không có Luật Việc làm và văn
bản hướng dẫn BHTN. Đã kiểm trên `ingestion_output.json`: NĐ 283/2026 có 33 đoạn về **xử phạt** liên quan BHTN, nên câu
có "phạt / vi phạm / trốn đóng / chậm đóng / xử lý" vẫn đi tra cứu. Các chủ đề BHYT, đất đai, ly hôn, khiếu nại đều có
đoạn trong dữ liệu nên **không** được đưa vào danh sách.
**Ví dụ (chạy thật):** "Thủ tục hưởng trợ cấp thất nghiệp thế nào?" → `unemployment_benefit` (trả lời ngay, gợi ý hỏi
"Mẫu đề nghị hưởng trợ cấp thất nghiệp"); "Công ty chậm đóng bảo hiểm thất nghiệp bị phạt thế nào?" → không khớp, tra
cứu bình thường.

### Q5 — Multi-query + RAG-Fusion (LLM, công tắc riêng `QU_MULTIQUERY`)
**Mục tiêu:** tăng độ phủ khi câu hỏi diễn đạt khác văn bản luật mà bảng Q2 không có.
**Thuật toán** (`UnderstandingRetriever.search`):
1. LLM viết **đúng 2** câu tìm kiếm ngắn bằng thuật ngữ pháp lý; cấm thêm con số, số Điều, tên văn bản, dữ kiện.
2. **Kiểm tra bằng code** (`checked_variants`): tối đa 2 câu, ≤ 200 ký tự, không trùng câu gốc, không có con số mới,
   không có tham chiếu Điều/Khoản mới.
3. Mỗi truy vấn (câu sau Q2 + các biến thể) lấy **dense Top 20** — rẻ (~0,1 giây/truy vấn Qdrant), chưa rerank.
4. **Reciprocal Rank Fusion:** `score(d) = Σ 1 / (60 + rank_i(d))` trên các danh sách chứa `d`; lấy 20 đoạn đầu.
5. **Rerank một lần** trên 20 đoạn đã gộp → Top 5. Chi phí rerank (phần đắt nhất) giữ nguyên như luồng thường.
6. LLM lỗi hoặc mọi biến thể bị loại → tìm dense thường (`multi_fallback`).

**Ví dụ kiểm tra (chạy thật)** cho câu "Bị đuổi việc có được báo trước không": giữ "Người sử dụng lao động đơn phương
chấm dứt hợp đồng lao động phải báo trước bao lâu"; **loại** "Thời hạn báo trước 45 ngày theo Điều 36" (thêm số 45 và
Điều 36) và câu lặp lại câu gốc.
**Ví dụ RRF (chạy thật):** 3 danh sách `[a,b,c]`, `[c,b,d]`, `[c,e]` → thứ tự gộp `[c, b, a, e, d]`: `c` xuất hiện ở cả
3 danh sách nên lên đầu dù chỉ đứng thứ 3 ở danh sách gốc.

## B.5 Công tắc, nhật ký và hoàn tác
| Biến môi trường | Mặc định | Tác dụng |
|---|---|---|
| `QU_ENABLED` | `0` | `1`: bật node `understand` (Q3, Q4) và Q1, Q2 trong retriever. `0`: node trả `{}` không ghi bước nào, retriever chuyển thẳng → hành vi y hệt tag `before-qu` |
| `QU_MULTIQUERY` | `0` | `1` (cùng `QU_ENABLED=1`): bật Q5 |

Công tắc được **đọc lại ở mỗi câu hỏi**. Nhật ký bước hiển thị trên giao diện, ví dụ `understand: không hỏi mẫu
(embedding) · thuật ngữ: nghỉ hằng năm`; bước tra cứu ghi thêm cách lấy đoạn: `direct | dense | multi | multi_fallback`.
Hoàn tác: đặt `QU_ENABLED=0` rồi khởi động lại backend; Pha QU **không ghi index** (`legal_chunks`, `legal_forms` giữ
nguyên checksum); mã: `git diff before-qu`.

## B.6 Kiểm thử
`be/tests/test_query.py` — 12 hàm test offline (không gọi LLM/Qdrant thật): bảng thuật ngữ và ca chống bắt nhầm, tra
thẳng Điều, phạm vi Q4, bậc thang Q3 với embedder/LLM giả, kiểm câu chuẩn hóa và biến thể, RRF, công tắc tắt giữ trace
cũ. Toàn bộ test offline sau Pha QU: 156 (theo commit `912466d`).

## B.7 Đánh giá

### B.7.1 Q3 — nhận diện ý định (đã đo, `be/eval/results/qu_intent.json`, `python -m eval.run_intent`)
| Bộ | Loại | Số câu | Chỉ từ khóa | Bậc thang Q3 | Số câu cần LLM |
|---|---|---:|---:|---:|---:|
| `golden_query_variants` | dev (đã dùng đặt ngưỡng) | 40 | 31/40 | **39/40** | 5 |
| `golden_forms` | in-sample | 12 | 12/12 | 12/12 | 0 |
| `golden_forms_heldout` | held-out (chỉ đo) | 8 | 8/8 | 8/8 | 0 |
| 139 câu luật cũ (8 bộ) | hồi quy: không bắt nhầm | 139 | 139/139 | 139/139 | 8 |

Tổng 13 lần gọi LLM, 2.564 token vào + 432 token ra. Bậc thang sửa được 8 câu mà từ khóa bỏ sót (ví dụ "dơn đề nghị hỗ
trợ học nghề lấy ở đâu", "phiếu đăng kí dự tuyển lao động trông như thế nào" — nhận ở tầng embedding). Ca sai duy nhất
QV35 "Công ty nợ lương 2 tháng thì tôi làm đơn khiếu nại được không" bị **tầng từ khóa** bắt nhầm thành hỏi mẫu; sau lượt
đo, `forms/detect.py` được sửa để "làm đơn khiếu nại/khởi kiện" đi nhánh luật (kiểm lại riêng câu này: đúng), **chưa đo
lại cả bộ**. Lưu ý: bộ dev là in-sample nên 39/40 không phải số held-out.

### B.7.2 Độ phủ Điều khi truy xuất (`base`, `qu` đã đo; `qu_mq` hỏng giữa chừng)
`python -m eval.run_retrieval --mode base|qu|qu_mq` trên 45 câu tra cứu có Điều kỳ vọng (golden, golden_heldout,
golden_heldout_validator, v2): Điều đúng có trong Top 20 (trước rerank) / Top 5 (sau rerank). Không gọi LLM trừ `qu_mq`.

| Cấu hình | Điều đúng trong Top 20 | Trong Top 5 | Trạng thái |
|---|---|---|---|
| `base` (QU tắt) | 43/45 | 43/45 (đủ mọi Điều: 42/45) | Xong 23/10, `qu_retrieval_base.json`, 0 lần gọi LLM |
| `qu` (Q1 + Q2) | 43/45 | 43/45 (đủ mọi Điều: 42/45) | Xong 23/10, `qu_retrieval_qu.json`, 0 lần gọi LLM |
| `qu_mq` (Q1 + Q2 + Q5) | **44/45** | **44/45** (đủ mọi Điều: 43/45) | Chạy lại 30/10 trên GPU Kaggle, `qu_retrieval_qu_mq.json`; 45 lần gọi LLM, 7.583 + 2.531 token; cứu được H17 |

**Đo lại cùng điều kiện GPU (30/10):** dense 43/43/42 (vị trí 1: 37), QU 43/43/42 (vị trí 1: 36), QU + Q5 44/44/43
(vị trí 1: 37). Hai dòng CPU ở trên giữ làm lịch sử.

**Hồi quy đầu-cuối (B.7.3, đã chạy 30/10):** xem `bao_cao_tong_hop.md` §5.3 — citation hợp lệ golden 14 → 16/16,
held-out v2 8 → 10/10; golden_tools giữ 100%; chặn nhầm 0.

Đọc kết quả `qu` so với `base` (so từng câu):
- **Không câu nào đổi trúng/trượt.** Cả hai trượt cùng 2 câu: F01, H17.
- **Q1 không kích hoạt câu nào**: 45/45 câu đi đường `dense`, vì không câu nào trong bộ nêu cả văn bản lẫn số Điều. Bộ
  này **không đo được** Q1; muốn đo cần bộ câu riêng kiểu "Điều 35 Bộ luật Lao động quy định gì?".
- **Q2 đổi thứ tự Top 5 ở 4 câu** (H05, V03, V07, V09); Điều đúng vẫn nằm trong Top 5 ở cả 4.
- Độ trễ trung vị 95,5 → 97,9 giây/câu: Q2 không làm chậm đáng kể (reranker vẫn chiếm phần lớn).
- Kết luận trung thực: trên 45 câu này (gần bão hòa, 43/45), **Q1 + Q2 chưa cho cải thiện đo được**. Lợi ích dự kiến của
  QU (bỏ rerank khi nêu rõ Điều, trả lời ngay chủ đề thiếu dữ liệu, nhận hỏi mẫu) nằm ngoài phạm vi chỉ số độ phủ này.

### B.7.3 Hồi quy đầu-cuối (chưa chạy)
golden, golden_tools, golden_heldout_validator_v2 với QU bật: ước tính ~500 nghìn token, ~1 giờ; cần chủ dự án đồng ý
chi phí. Chỉ bật `QU_ENABLED` mặc định sau bước này.

## B.8 Hạn chế
- Bảng thuật ngữ Q2 và danh sách chủ đề Q4 viết tay, phủ hẹp (23 cặp, 1 chủ đề); mở rộng phải kiểm từng mục trên dữ liệu.
- Ngưỡng Q3 (0 và 0,16) đặt trên 40 câu dev + 139 câu cũ; ít dữ liệu, cần hiệu chỉnh lại.
- Q1 chỉ nhận văn bản có tên trong bảng (3 văn bản) hoặc dạng "số/năm"; câu nêu nhiều văn bản không được tra thẳng.
- Q5 thêm 1 lần gọi LLM mỗi lượt tra và chưa có số đo độ phủ.
- Chưa có kết quả đầu-cuối nên **chưa kết luận được** QU cải thiện độ chính xác câu trả lời.
