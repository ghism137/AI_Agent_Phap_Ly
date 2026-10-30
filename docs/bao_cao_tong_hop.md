# Báo cáo tổng hợp — Trợ lý tra cứu pháp luật Việt Nam (RAG + Rule Engine + Agent LangGraph)

**Bản tổng hợp ngày 24/10/2026; cập nhật trạng thái hybrid search và QU ngày 30/10/2026 (§4.3, §5.3, §13.3).** Gộp và cập nhật các báo cáo rời: `cau_truc_du_an.md` (cấu trúc), `bao_cao_du_lieu.md`
(chương A — dữ liệu), `bao_cao_query_understanding.md` (chương B — hiểu câu hỏi), `final_report_notes.md` (số liệu bản
`final`), `form_map.md` + `phase8_results.md` (biểu mẫu), `performance_20261021.md` (hiệu năng), `han_che.md` (giới hạn),
`decisions.md`/`decisions_2.md` (lý do D1–D32). Khi các file đó và file này khác nhau, **file này là bản mới nhất**; các file
gốc giữ để tra chi tiết. Trạng thái công việc theo ngày: `STATE.md`.

Mỗi kỹ thuật được trình bày theo cùng một khung: **là gì → hoạt động thế nào → vì sao dùng → liên kết với phần nào →
bằng chứng → giới hạn.** Số liệu lấy từ file kết quả đã lưu (`be/eval/results/`), không chọn lượt đẹp.

---

## Mục lục
1. Bài toán và nguyên tắc thiết kế
2. Kiến trúc tổng thể và cách các thành phần liên kết
3. Dữ liệu: văn bản luật và biểu mẫu
4. Truy xuất: embedding, Qdrant, reranker, hybrid search, ColBERT (kế hoạch)
5. Hiểu câu hỏi (Query Understanding / Query Translation)
6. Agent LangGraph: điều phối nhiều bước
7. Rule Engine và tool calling
8. Sinh câu trả lời có căn cứ (RAG generation)
9. Legal Validator
10. Biểu mẫu (Phần I, Pha 8, trợ lý mẫu, mẫu bổ sung)
11. API và giao diện
12. LLM, vận hành, an toàn dữ liệu
13. Đánh giá: phương pháp và kết quả
14. Hiệu năng
15. Quá trình phát triển
16. Giới hạn và hướng phát triển
- Phụ lục A: bảng tính năng ↔ kỹ thuật ↔ mã ↔ quyết định
- Phụ lục B: danh mục tài liệu nguồn

---

## 1. Bài toán và nguyên tắc thiết kế

### 1.1 Bài toán
Người dân khó tra cứu pháp luật: văn bản dài, nhiều cấp (luật → nghị định → thông tư), nhiều phép tính (trợ cấp, lãi
chậm trả, tiền cọc) và nhiều thủ tục cần biểu mẫu. Chatbot LLM thuần túy **bịa điều luật và con số** — với pháp luật, một
con số hay một số Điều sai là câu trả lời sai.

### 1.2 Bốn nguyên tắc (`AGENTS.md`) — gốc của mọi lựa chọn kỹ thuật
| # | Nguyên tắc | Hệ quả kỹ thuật |
|---|---|---|
| N1 | **Chỉ trả lời từ dữ liệu truy xuất được**, trích nguyên văn, có Điều/Khoản | RAG; citation chỉ lấy từ chunk đã truy xuất; prompt chỉ chứa chunk có locator (§8) |
| N2 | **LLM không tự tính, không tự kết luận pháp lý** | Rule Engine bằng code; LLM chỉ chọn tool và **chép nguyên văn** dữ kiện (§7) |
| N3 | **Kiểm tra trước khi trả lời**; thiếu căn cứ thì nói thiếu | Legal Validator chặn số/tên văn bản/Điều không có nguồn (§9) |
| N4 | **Thay đổi nhỏ, kiểm được, hoàn tác được** | Mỗi tính năng sau công tắc; đo trước/sau; checksum index; tag Git từng pha (§12) |

Phạm vi: đồ án môn học, **chỉ tham khảo**, không thay tư vấn pháp lý; rule chưa có chuyên gia duyệt.

---

## 2. Kiến trúc tổng thể và cách các thành phần liên kết

### 2.1 Sơ đồ thành phần
```mermaid
flowchart LR
  U[Trình duyệt<br/>React fe/] -- SSE /api/chat/stream --> API[FastAPI be/api]
  API --> AG[Agent LangGraph<br/>be/agent]
  AG --> QU[Hiểu câu hỏi<br/>be/query]
  AG --> RT[Router<br/>be/router]
  AG --> RE[Rule Engine<br/>be/rules + be/legal_tools]
  AG --> FM[Biểu mẫu<br/>be/forms]
  AG --> RAG[RAG<br/>be/rag]
  RAG --> RET[Truy xuất<br/>be/retrieval]
  QU --> RET
  RET --> EMB[BGE-M3 + reranker<br/>be/embeddings]
  RET --> Q[(Qdrant: legal_chunks,<br/>legal_forms, legal_chunks_hybrid)]
  FM --> Q
  RAG --> LLM[LLM adapter<br/>be/llm]
  AG --> VAL[Validator<br/>be/validator]
  ING[Ingestion<br/>be/ingestion] --> Q
  DATA[(DATA/ .docx, legal_forms,<br/>word/)] --> ING
  DATA --> FM
```

### 2.2 Một câu hỏi đi qua hệ thống (luồng đồ thị, sinh từ mã: `docs/graph.md`)
```
câu hỏi
 → rewrite      viết lại câu nối tiếp (LLM, chỉ khi có lịch sử)                           §5.1
 → route        phân loại ý định + lĩnh vực (embedding); hỏi Điều không tồn tại → trả lời ngay  §5.2, §9.3
 → understand   (QU) hỏi mẫu? chủ đề ngoài dữ liệu? (từ khóa → embedding → LLM vùng xám)       §5.3
      ├─ ngoài dữ liệu đã biết → trả lời ngay bằng code                                    §5.3 Q4
      ├─ hỏi mẫu → form_lookup → bản đọc / danh sách / từ chối soạn hộ (code, không LLM)   §10
      └─ hỏi luật → split → tool → [ask_user ↔ tool] → plan → execute* → check → synthesize → final_check
                    tách ý   rule   hỏi lại          kế hoạch  RAG từng ý  tra lại   ghép     validator
```
**Liên kết then chốt** (phần trước tạo đầu vào cho phần sau):
| Đầu ra của | Được dùng bởi | Vì sao nối như vậy |
|---|---|---|
| Ingestion: chunk = 1 Điều + metadata | Retrieval (lọc `domain`), Prompt (chỉ chunk có `article`), Validator (danh sách Điều), QU-Q1 (tra thẳng Điều) | Locator đi theo chunk từ đầu đến cuối → citation luôn khớp nguồn (N1) |
| `route` (lĩnh vực) | Bộ lọc `domain` khi tìm | Tìm đúng lĩnh vực, giảm nhiễu |
| QU-Q2 (thuật ngữ) | Dense, sparse (hybrid), reranker | Câu hỏi đời thường khớp được thuật ngữ trong luật |
| `split` (các ý) | `tool` từng ý, `plan` | Một câu có thể vừa cần tính vừa cần tra |
| `tool` (kết quả rule + căn cứ) | `synthesize`, `final_check` | Phần tính do code, phần tra do RAG, ghép bằng code (N2) |
| Retrieval Top 5 | Prompt RAG, Validator | Validator đối chiếu đúng những đoạn LLM đã thấy (N3) |
| Validator | `final_check` | Lớp chặn cuối, sau khi đã ghép mọi phần |

### 2.3 Công nghệ
| Thành phần | Công nghệ | Vai trò |
|---|---|---|
| Backend | Python 3.14, FastAPI + Uvicorn, SSE | API, stream tiến trình từng bước |
| Agent | LangGraph 1.2.12 (`interrupt`, `InMemorySaver`) | Đồ thị trạng thái, hỏi lại rồi chạy tiếp |
| Embedding | BGE-M3 (`BAAI/bge-m3`, FlagEmbedding 1.4.2) | Dense 1024 chiều; sparse (hybrid); ColBERT (kế hoạch) |
| Reranker | `bge-reranker-v2-m3` (cross-encoder, CPU) | Xếp lại Top 20 → Top 5 |
| Vector DB | Qdrant 1.19.2 (Docker), cosine | `legal_chunks` 13.196, `legal_forms` 208, `legal_chunks_hybrid` 13.196 (dựng xong 26/10, chưa bật) |
| LLM | Endpoint tương thích OpenAI, `gpt-5.6-sol`, nhiệt độ 0; dự phòng Groq `gpt-oss-20b` | Viết lại câu, tách ý, chọn tool, sinh câu trả lời có căn cứ |
| Frontend | React 19 + Vite 8 | Chat, tiến trình, thẻ kết quả rule, form hỏi lại, bản đọc biểu mẫu |

---

## 3. Dữ liệu: văn bản luật và biểu mẫu
(Chi tiết đầy đủ: `bao_cao_du_lieu.md` — chương A.)

### 3.1 Văn bản luật (`DATA/<Lĩnh_vực>/<loại>/*.docx` → `legal_chunks`)
| Lĩnh vực | Văn bản | Chunk | Chunk không có Điều |
|---|---:|---:|---:|
| Lao động | 18 | 2.058 | 155 |
| Dân sự | 9 | 1.535 | 10 |
| Hình sự | 32 | 1.775 | 85 |
| Hàng hải | 55 | 4.497 | 269 |
| Tố tụng dân sự | 12 | 1.298 | 23 |
| Tố tụng hình sự | 29 | 2.033 | 29 |
| **Tổng** | **155 file (~154 văn bản)** | **13.196** | **571** |
Danh sách: `docs/van_ban_ho_tro.md`.

**Pipeline ingestion** (`be/ingestion/`): quét DOCX (thứ tự ổn định) → đọc XML theo đúng thứ tự đoạn/bảng → **làm sạch
thận trọng** (chỉ NFC, xuống dòng; không xóa số Điều, chú thích, ngày) → **parser Chương/Điều/Khoản/Điểm** (Khoản chỉ nhận
sau Điều; Điểm chỉ sau Khoản) → **1 chunk = 1 Điều** (≤ 2.000 ký tự; Điều dài tách theo Khoản; cắt ở cuối câu) →
`be/ingestion_output.json` (18 trường) → BGE-M3 → Qdrant (12 trường payload, ID `uuid5(chunk_id)`).

**Vì sao:**
- **Chunk theo Điều**: citation pháp lý nêu theo Điều/Khoản; một chunk = một Điều giúp locator khớp và LLM thấy đủ ngữ
  cảnh; 2.000 ký tự vừa cửa sổ reranker.
- **Làm sạch tối thiểu**: phải trích nguyên văn — làm sạch mạnh có thể làm sai căn cứ.
- **Metadata từ cấu trúc thư mục**: lĩnh vực/loại văn bản thành bộ lọc tìm kiếm mà không cần gán tay.
- **ID ổn định** (`uuid5`): index lại không nhân đôi dữ liệu (N4).
- **Văn bản đem embedding = dòng metadata + nội dung** (`build_retrieval_text`): vector mang ngữ cảnh "Điều nào của văn
  bản nào"; reranker chỉ chấm nội dung.

**Giới hạn:** không có metadata quan hệ sửa đổi/thay thế (không phát hiện văn bản hết hiệu lực); `effective_date` chỉ
tìm được ở 84/155; chỉ 3 văn bản có tên chính thức (`be/config/official_doc_names.json`, D8), còn lại hiện mã file;
bảng thành chữ nối bằng `|`; ingest lại ở thư mục khác sẽ đổi `chunk_id` (xem chương A, A.7).

### 3.2 Biểu mẫu (→ `legal_forms` + catalog Word)
| Nguồn | Số lượng | Xử lý |
|---|---|---|
| `DATA/legal_forms/v1/form_chunks.jsonl` | 212 đoạn / 15 văn bản; **loại 14 đoạn "mục lục"** (quyết định A), Thông tư 11/2022 Mẫu 02 giữ **2 nguồn** (B2) | `forms/parse.py` + `forms/index.py` → 198 điểm |
| `DATA/legal_forms/v1.1/` | metadata overlay, nhóm ứng viên | **Chưa dùng** (giới hạn) |
| `DATA/word/` 63 file "Mẫu số…" | khớp SHA256 với sổ nguồn v1 | `forms/docx_reader.py`, `forms/build_catalog.py` → catalog Word |
| **Bổ sung 24/10** `DATA/legal_forms/extra/sources.json` | 1 chính thức (Đơn khởi kiện, Mẫu 23-DS, NQ 01/2017/NQ-HĐTP, PDF Tòa án) + 9 **mẫu tham khảo LuatVietnam** | `forms/extra.py` → +10 điểm, +9 Word |
| **Tổng** | **165 mẫu**, `legal_forms` **208 điểm**, catalog **72 file Word** | danh sách: `docs/bieu_mau_ho_tro.md` |

**Vì sao mẫu tham khảo của bên thứ ba:** các nhu cầu phổ biến nhất của người lao động (đơn xin nghỉ việc, thỏa thuận chấm
dứt HĐLĐ, hợp đồng lao động thông thường, đơn khiếu nại) **pháp luật không ban hành mẫu**. Chủ dự án cho phép lấy từ nguồn
uy tín (24/10); mọi câu trả lời và bản đọc ghi rõ "Mẫu tham khảo của bên thứ ba, không phải mẫu do cơ quan nhà nước ban
hành; pháp luật không bắt buộc". Thư Viện Pháp Luật trả HTTP 403 cho truy cập tự động — **không vượt chặn**, không dùng.
Nghị định 24/2018 (khiếu nại lao động) được đọc trực tiếp từ PDF Công báo: **không có mẫu đơn**, chỉ quy định nội dung (Điều 6).

---

## 4. Truy xuất

### 4.1 Dense retrieval: BGE-M3 + Qdrant (đang dùng)
**Là gì:** mỗi chunk thành 1 vector 1.024 số biểu diễn nghĩa; câu hỏi cũng vậy; Qdrant lấy 20 chunk có cosine cao nhất,
có bộ lọc payload (`domain`, `doc_type`, `year`, `status`).
**Vì sao BGE-M3:** đa ngôn ngữ, hỗ trợ tiếng Việt tốt, văn bản dài (tới 8.192 token), và **một mô hình sinh được cả 3
loại vector** (dense, sparse, ColBERT) — nền cho hybrid và ColBERT sau này mà không thêm mô hình. **Vì sao Qdrant:** lọc
payload, ID ổn định, snapshot, hỗ trợ sparse/multi-vector và gộp RRF phía server (bản 1.19).
**Bằng chứng:** Điều đúng nằm trong Top 20 ở **43/45** câu tra cứu có Điều kỳ vọng (`qu_retrieval_base.json`, 23/10).
**Giới hạn:** dense dồn cả đoạn vào 1 vector → **không giữ chính xác chữ và số** ("45 ngày" vs "120 ngày", ca F04).

### 4.2 Reranker cross-encoder (đang dùng)
**Là gì:** `bge-reranker-v2-m3` đọc **cùng lúc** câu hỏi và từng đoạn (20 cặp × ≤ 512 token), chấm điểm, giữ 5.
**Không phải BM25** (BM25 là đếm từ khóa, thuộc tầng tìm ứng viên).
**Vì sao:** chọn đúng Điều tốt hơn nhiều so với chỉ dense; trích sai Điều thì validator chặn và người dùng chỉ nhận
"chưa đủ căn cứ".
**Bằng chứng:** Top 5 chứa Điều đúng ở 43/45 câu.
**Giới hạn — nút thắt tốc độ:** chạy CPU (Ryzen 7 PRO 5850U), **~80–170 giây mỗi lượt, ~90% thời gian một câu tra cứu**
(§14). GPU tích hợp AMD không dùng được CUDA; DirectML/ONNX chưa đo.

### 4.3 Hybrid search: dense + sparse, gộp RRF (đã cài, đã dựng dữ liệu, chưa đo)
**Là gì:** chạy song song **dense** (nghĩa) và **sparse** (trọng số từ khóa do BGE-M3 học) rồi gộp hai danh sách bằng
**Reciprocal Rank Fusion** `score = Σ 1/(60 + hạng)` ngay trong Qdrant (một lần gọi `query_points` với 2 `prefetch`).
**Vì sao (chủ dự án quyết định 24/10):** dữ liệu luật dày đặc số hiệu, con số, thuật ngữ — đúng chỗ dense yếu. Hybrid
nằm ở **giai đoạn truy xuất**, bổ sung cho QU (giai đoạn trước truy xuất, §5): QU làm câu hỏi tốt hơn, hybrid làm cách
so khớp chính xác hơn; Q2 thêm thuật ngữ thì sparse khớp đúng cụm đó. Chỉ chồng nhau ở câu nêu rõ "Điều X" (Q1 đã xử lý).
**Cài đặt:** `be/retrieval/hybrid.py` — `HybridRetriever` (cùng giao diện `Retriever`), công tắc `HYBRID_ENABLED`
(mặc định 0 = dense như cũ); collection riêng `legal_chunks_hybrid` = **chép nguyên** ID, payload, vector dense từ
`legal_chunks` (không ghi vào `legal_chunks`, so checksum trước/sau) + vector sparse tính từ cùng văn bản; dựng chạy tiếp
được (cache `be/embeddings_output/sparse_legal_chunks.jsonl`), lô sắp theo độ dài để giảm phần độn.
**Đo dự kiến:** `eval.run_retrieval` (không LLM) trên 45 câu cũ + **15 câu bẫy số** (`golden_retrieval_traps.json`, Điều
kỳ vọng đã kiểm có trong dữ liệu) — 4 cấu hình dense / dense+QU / hybrid / hybrid+QU, thêm chỉ số trúng ở vị trí 1.
**Giới hạn đã biết:** bộ 45 câu cũ gần bão hòa (43/45) → khác biệt có thể nhỏ; hybrid **không làm reranker nhanh hơn**.

**Trạng thái (30/10/2026):**
| Bước | Trạng thái | Bằng chứng |
|---|---|---|
| Mã `HybridRetriever`, công tắc, lắp vào API và `run_retrieval` | Xong (commit `ba85576`, sửa dựng ở `956f341`) | `retrieval/hybrid.py`, `api/main.py`, `eval/run_retrieval.py` |
| Tính sparse 13.196 đoạn | Xong 26/10 (chạy qua nhiều phiên, tiếp từ cache) | `be/eval/results/hybrid_build.log` |
| Dựng `legal_chunks_hybrid` | Xong 26/10: **13.196 điểm** (ghi 13.196) | cùng log |
| An toàn `legal_chunks` | Checksum trước = sau = `46dc7fb2…dc2e7`, 13.196 điểm | cùng log |
| Đo 4 cấu hình × (45 câu + 15 câu bẫy) | **Xong 30/10**, rerank **chỉ GPU Kaggle** (`RERANK_REQUIRE_REMOTE=1`, 0 lần rơi về CPU), 0 token | `eval/results/gpu_h{0,1}_{base,qu}_{golden,traps}.json` |
| Bật `HYBRID_ENABLED` | **Không khuyến nghị** (kết quả dưới) | `STATE.md` mục 6 |

**Kết quả (30/10, GPU, cùng điều kiện):**
| Cấu hình | 45 câu: Top 20 / Top 5 / đủ Điều Top 5 / trúng vị trí 1 | 15 câu bẫy số: Top 5 / vị trí 1 |
|---|---|---|
| Dense | 43 / 43 / 42 / **37** | 15 / 13 |
| Dense + QU (Q1+Q2) | 43 / 43 / 42 / 36 | 15 / 13 |
| Hybrid | 42 / 42 / 41 / 36 | 15 / 13 |
| Hybrid + QU | 42 / 42 / 41 / 35 | 15 / 13 |

- Hybrid **mất H02** (Điều 17 rơi khỏi cả Top 20) và **không cứu được câu nào**; trên 15 câu bẫy số kết quả **giống hệt**
  dense (cùng trượt vị trí 1 ở RT10, RT15). Giả thuyết "sparse giúp số hiệu/con số" **không được xác nhận** trên các bộ này.
- Thời gian truy xuất như nhau (~55 giây/45 câu khi rerank GPU). Kết luận: **giữ `HYBRID_ENABLED=0`**; collection
  `legal_chunks_hybrid` giữ lại để thử sau (ví dụ trọng số RRF khác, hoặc làm nguồn ứng viên cho ColBERT).
- Giới hạn: bộ 45 câu gần bão hòa và bộ bẫy chỉ 15 câu (dev); chênh 1 câu là dao động có thể có.

### 4.4 ColBERT / multi-vector (đã đánh giá, chủ dự án chọn phương án B — làm sau hybrid)
**Là gì:** lưu **một vector cho mỗi token**; chấm bằng MaxSim. Chất lượng gần cross-encoder nhưng nhanh hơn hàng trăm lần
lúc hỏi vì phần nặng tính sẵn khi index.
**Đánh giá cho dự án:** **không thay dense** làm tầng tìm ứng viên (MaxSim trên ~3,4 triệu vector token mỗi câu quá tốn);
dùng làm **tầng chấm lại nhanh**: hybrid Top 50 → ColBERT → Top 10 → cross-encoder (hoặc bỏ cross-encoder nếu đo đủ tốt).
Có thể giải quyết đúng vấn đề tốc độ. Chi phí: ~3,5 GB (int8) – 7 GB (float16) trên đĩa (ổ C còn 64 GB), ~5 giờ CPU dựng.
**Phương án B:** đo hybrid xong mới làm ColBERT, để báo cáo tách được đóng góp của từng kỹ thuật.

---

## 5. Hiểu câu hỏi (Query Understanding / Query Translation)
(Chi tiết đầy đủ: `bao_cao_query_understanding.md` — chương B; kế hoạch `query_understanding_plan.md`.)

### 5.1 Các kỹ thuật và vị trí
| Kỹ thuật (thuật ngữ chuẩn) | Trong dự án | Mã | LLM? |
|---|---|---|---|
| Query rewriting theo hội thoại | Viết lại "còn … thì sao?" thành câu độc lập; kiểm phủ từ ≥ 0,75 (D12, D14) | `rag/reflection.py` | Có, có kiểm |
| Routing | Ý định + lĩnh vực bằng câu ví dụ + BGE-M3, ngưỡng 0,75 | `router/semantic_router.py` | Không |
| Query decomposition | Code phát hiện câu nhiều vế → LLM tách ≤ 3 ý (D25, D29) | `agent/planner.py` | Chỉ khi nhiều vế |
| **Q1** Query structuring | Nêu rõ "Điều X + văn bản" → lấy thẳng bằng bộ lọc payload, ≤ 5 chunk thì **bỏ rerank** | `query/refs.py` | Không |
| **Q2** Query expansion | 23 cặp đời thường → thuật ngữ ("nghỉ phép năm" → "nghỉ hằng năm"), **nối thêm**, không thay | `query/terms.py` | Không |
| **Q3** Intent + chuẩn hóa chính tả | Hỏi mẫu hay hỏi luật: từ khóa → embedding (ngưỡng 0 / 0,16) → LLM vùng xám; câu sửa chính tả chỉ nhận khi giữ số và giống ≥ 0,8 | `query/intent.py` | Chỉ vùng xám |
| **Q4** Scope detection | Chủ đề **đã kiểm** là thiếu dữ liệu (thủ tục/điều kiện hưởng trợ cấp thất nghiệp) → trả lời ngay | `query/scope.py` | Không |
| **Q5** Multi-query + RAG-Fusion | LLM viết 2 cách hỏi (code chặn số/Điều mới) → mỗi cách dense Top 20 → RRF → rerank 1 lần | `query/retriever.py` | Có (công tắc riêng) |
| HyDE | **Không dùng**: đoạn luật giả chứa số/Điều bịa sẽ kéo lệch kết quả, trái N1 | — | — |

### 5.2 Vì sao
Trước QU, câu hỏi đi nguyên văn vào embedding và "hiểu câu hỏi" rải ở 6 chỗ. Lỗi thật đã gặp: lỗi chính tả trượt từ khóa
("viết đơn xin hộ trợ thất nghiệp" bị từ chối nhầm), lệch từ vựng (V05 "nghỉ phép năm"), câu nêu rõ Điều vẫn tốn ~100
giây rerank, chủ đề không có dữ liệu vẫn tra 112 giây rồi bị chặn. **Nguyên tắc QU:** LLM chỉ đề xuất, code kiểm; ưu tiên
kỹ thuật không LLM; kết quả không dùng để trả lời hay tính; LLM lỗi thì quay về luồng cũ.

### 5.3 Bằng chứng
| Đo | Kết quả | Ghi chú |
|---|---|---|
| Q3 nhận hỏi mẫu (`qu_intent.json`) | dev 31 → **39/40**; golden_forms 12/12; held-out 8/8; câu luật bắt nhầm **0/139**; 13 lần gọi LLM, ~3 nghìn token | Bộ dev đã dùng đặt ngưỡng → in-sample |
| Độ phủ Điều, QU (Q1+Q2), đủ 45 câu (`qu_retrieval_qu.json`, 23/10) | Top 20: **43/45**, Top 5: **43/45**, đủ mọi Điều ở Top 5: **42/45** — **bằng đúng** bản dense; vẫn trượt F01, H17 | Không cải thiện, không làm hỏng câu nào |
| — chi tiết | Q1 **không kích hoạt câu nào** (45/45 đi đường `dense`: không câu nào nêu "Điều X + văn bản"); Q2 đổi thứ tự Top 5 ở 4 câu (H05, V03, V07, V09), Điều đúng vẫn trong Top 5; trung vị độ trễ 95,5 → 97,9 giây | Bộ 45 câu không đo được Q1; Q2 chưa có tác dụng đo được |
| Đo lại trên GPU (30/10, `gpu_h0_{base,qu}_golden.json`) | Dense 43/43/42, vị trí 1: 37; QU 43/43/42, vị trí 1: 36 (V09 tụt khỏi vị trí 1, vẫn trong Top 5) | Q1+Q2 không cải thiện độ phủ |
| Độ phủ Điều, Q5 multi-query (30/10, GPU, `qu_retrieval_qu_mq.json`) | Top 20 **44/45**, Top 5 **44/45**, đủ Điều **43/45**, vị trí 1: 37 — **cứu được H17** (Điều 27), không mất câu nào; 44 câu dùng multi-query, 1 câu fallback | 45 lần gọi LLM, 7.583 + 2.531 token (~225 token/câu) |
| Hồi quy đầu-cuối với QU (30/10, `qu_e2e_*.json`; so `p8_*_forms1` = biểu mẫu bật, QU tắt) | golden: citation hợp lệ 14 → **16/16**, đúng 14 → **15/16**; held-out v2: citation hợp lệ 8 → **10/10**, đúng 8 → **9/10**, tính đúng 2/3 → **3/3**; golden_tools: giữ nguyên 100%; chặn nhầm 0 ở cả 3 bộ | Dấu vân tay khớp, `gpt-5.6-sol`; 131 lần gọi LLM (trước 135), ~496 nghìn token vào |
| — ca trượt mới | held-out v2 W02: số "2028" bị chấm không có nguồn (`validator_miss` 12/13). Câu này **không qua bước QU nào** (không thuật ngữ, không tra thẳng, đường `dense`) → do truy xuất/LLM dao động, không do QU | Rerank GPU ở lượt QU, CPU ở lượt so sánh; chênh FP16 nhỏ hơn dao động LLM |

---

## 6. Agent LangGraph: điều phối nhiều bước

**Là gì:** một **agent dạng đồ thị trạng thái** (không phải multi-agent): các node `rewrite, route, understand, chitchat,
form_lookup, split, tool, ask_user, plan, execute, check, synthesize, final_check`; cạnh rẽ nhánh **do code quyết định**
(`agent/graph.py`); trạng thái `AgentState` giữ các ý, kết quả rule, dữ kiện bổ sung, các phần đã tra, nhật ký bước.
**Cơ chế đáng chú ý:**
- **Hỏi lại rồi chạy tiếp:** thiếu dữ kiện → `interrupt` lưu trạng thái; người dùng trả lời cùng `thread_id` → chạy tiếp
  đúng chỗ (D23).
- **Tra lại một lần** (`check`): chưa có căn cứ nào và không có kết quả rule → tra cả câu một lần nữa.
- **Ghép bằng code** (`synthesize`): rule trước, từng phần tra cứu sau; không cho LLM viết lại phần đã kiểm.
- **Giới hạn:** tối đa 3 lượt tra + 1 bước tool, `recursion_limit` 30, hạn 900 giây.
**Vì sao đồ thị chứ không để LLM tự điều phối:** pháp lý cần đường đi kiểm tra được; LLM chỉ quyết định ở chỗ cần hiểu
ngôn ngữ (tách ý, chọn tool). Đồ án yêu cầu LangGraph (D28). Đồ thị bật mặc định từ D28 (`USE_GRAPH=1`).
**Bằng chứng (bản `final`):** câu nhiều ý hoàn thành đúng 8/10; hỏi lại đúng 10/10; không vượt giới hạn 10/10.
**Giới hạn:** mỗi câu chỉ 1 kết quả tool; các ý tra lần lượt (câu 2–3 ý mất 3–5 phút); checkpoint trong bộ nhớ (mất khi
khởi động lại server — Phần D MongoDB đã bỏ, D31).

---

## 7. Rule Engine và tool calling

**Là gì:** 7 tool, mỗi tool một rule bằng code (`be/rules/`, tính bằng `Decimal`, có `rule_id`, `rule_version`, căn cứ):
| Tool | Căn cứ | Tính được | Từ chối ("chưa hỗ trợ") |
|---|---|---|---|
| Làm thêm giờ | BLLĐ Đ.98 | 150% / 200% / 300% | Làm thêm ban đêm |
| Nghỉ hằng năm | BLLĐ Đ.113, 114 | 12/14/16 ngày, tỷ lệ tháng, thâm niên | < 12 tháng **và** thâm niên ≥ 5 năm |
| Trợ cấp thôi việc | BLLĐ Đ.46 | ½ tháng lương × năm | — |
| Trợ cấp mất việc làm | BLLĐ Đ.47 | 1 tháng × năm, tối thiểu 2 | — (không tự kết luận đủ điều kiện) |
| Lãi chậm trả | BLDS Đ.357, 468 | Lãi đơn, 365 ngày, 10%/năm mặc định | Vay có lãi; vượt trần 20% |
| Đặt cọc | BLDS Đ.328 | Trả cọc / mất cọc / gấp đôi | Có thỏa thuận riêng |
| Bảo hiểm | BLLĐ Đ.168 | **Luôn từ chối** | Dữ liệu không có bảng tỷ lệ |

**Hoạt động:** bộ chọn tool (LLM, JSON schema) chọn tool và **chép cụm từ ngắn nhất, nguyên văn** của người dùng cho từng
dữ kiện → code kiểm cụm đó **có thật** trong lời người dùng, đọc số/đơn vị/khoảng giá trị → thiếu thì hỏi lại; ca ngoài
phạm vi thì từ chối kèm căn cứ; đủ thì rule tính.
**Vì sao:** N2 — LLM tính sai và không ai chặn được; code tính đúng, giải thích được, test được (D15, D7).
**Bằng chứng (bản `final`):** chọn tool đúng 12/12; tính đúng khi đủ dữ kiện 6/6; từ chối đúng 6/6; không lạm dụng tool 100%.
**Giới hạn:** chỉ lao động và dân sự; rule chưa có chuyên gia duyệt (7 mục chờ trong `approvals.md`); trích dữ kiện có lúc
dao động (C02, C03, W13 hỏi lại thay vì tính); "nghỉ phép năm" từng trượt (V05).

---

## 8. Sinh câu trả lời có căn cứ (RAG generation)

**Hoạt động** (`rag/pipeline.py`, `rag/prompt.py`): prompt **chỉ** chứa chunk có đủ `chunk_id`, nội dung, tên văn bản,
Điều và nguồn (571 chunk không có Điều không bao giờ thành citation); LLM trả **JSON theo schema** gồm câu trả lời và các
câu trích kèm `chunk_id`; **code** dựng câu trả lời và citation từ chunk thật. System instruction cấm dùng kiến thức ngoài
`retrieved_context`, cấm tự đặt số liệu ví dụ.
**Vì sao:** N1 — citation không do LLM viết; trích dẫn phải khớp nguyên văn chunk.
**Giới hạn:** LLM đôi khi viết lại câu luật (trích không nguyên văn → bị loại: FU08, FU14, H05); đôi khi tự thêm số ví dụ
(bị validator chặn).

---

## 9. Legal Validator

**Hoạt động** (`be/validator/`): đối chiếu câu trả lời với các đoạn đã trích — mọi **con số**, **tên văn bản** (bảng tên
chính thức), **số Điều/Khoản**, câu trích **nguyên văn**, ký tự lạ; vi phạm → thay bằng "Chưa đủ căn cứ…" kèm trích dẫn hợp
lệ (D20). Chạy 2 lần: từng phần (sau RAG) và toàn văn (`final_check`).
- **D32:** câu hỏi nêu Điều không tồn tại (ví dụ "Điều 999 BLLĐ") → trả lời ngay "không có Điều này", nêu khoảng Điều văn
  bản có (đọc từ index).
- **`validate_form`:** câu trả lời biểu mẫu chỉ được trích nguyên văn từ chính mẫu đó.
**Vì sao:** N3 — lớp chặn cuối cho mọi thứ LLM viết.
**Bằng chứng:** chặn nhầm **0** ở cả 8 bộ đo cuối; không câu nào lọt con số bị chặn.
**Giới hạn:** không hiểu nghĩa (suy luận sai từ con số đúng vẫn qua); chặn cả câu trả lời thay vì chỉ câu sai (F03, F04,
W06, W09, FU04/05/10); câu "không đủ căn cứ" do LLM viết đôi khi bị chặn với thông báo khó hiểu (đề xuất B, `STATE.md`).

---

## 10. Biểu mẫu

### 10.1 Các lớp chức năng
| Lớp | Pha | Làm gì | Mã |
|---|---|---|---|
| Tra mẫu theo số + checklist + hướng dẫn **nguyên văn** | Phần I (21/10) | Ghép **chặt** ô "(n)" ↔ ghi chú "(n)" (chỉ ghép khi duy nhất cả hai phía); mẫu cắt mảnh → cảnh báo ở **đầu**; số trùng nhiều văn bản → liệt kê | `forms/parse.py, answer.py, lookup.py, index.py` |
| Tìm theo tên/nhu cầu, **bản đọc Word đầy đủ**, sao chép, **tải Word gốc** (kiểm SHA256) | Pha 8 (23/10) | Catalog Word đối chiếu nguồn; API `/api/forms/{id}`, `/download` chặn đường dẫn lạ | `forms/catalog.py, documents.py, docx_reader.py`, `api/forms.py` |
| **Trợ lý mẫu** (phương án A) | 24/10 | Mẫu khớp rõ → mở luôn (không rerank); "Gửi tới", **thông tin cần chuẩn bị** (đọc ô "Nhãn: ......" hoặc mục đánh số), ghi chú của mẫu, mẫu liên quan, lưu ý phần luật thiếu | `forms/guide.py` |
| Mẫu bổ sung + nhãn mẫu tham khảo | 24/10 | §3.2 | `forms/extra.py` |
| Nhận diện câu hỏi mẫu | 21–24/10 | Từ khóa ("mẫu số", "mẫu đề nghị", "làm/viết đơn", …) + Q3; từ chối "điền/soạn/viết giúp" kể cả đảo thứ tự; "làm đơn khiếu nại được không" giữ nhánh luật | `forms/detect.py`, `query/intent.py` |

### 10.2 Vì sao không điền, không soạn văn bản
Điều kiện 1 đã duyệt (Phần I) và gói dữ liệu ghi `generation_ready=false`: (1) quyền riêng tư — điền cần họ tên, CCCD,
địa chỉ; câu hỏi đi qua LLM bên ngoài; (2) rủi ro pháp lý — văn bản nộp cơ quan nhà nước mà sai thì người dùng chịu; (3)
dữ liệu chưa đủ (bố cục, hiệu lực). Phần điền thử ở Pha 8 đã **gỡ** (23/10). Thay vào đó: từ chối soạn hộ **nhưng vẫn đưa
mẫu và hướng dẫn** để người dùng tự điền.

### 10.3 Bằng chứng (đóng Pha 8, 24/10; `FORMS_ENABLED=1`, `QU_ENABLED=1`; `docs/phase8_results.md`)
| Bộ | Đúng loại | Đúng mẫu | Validator | Khác |
|---|---|---|---|---|
| golden_forms (12, in-sample) | 12/12 | 8/8 | 12/12 | ghi chú nguyên văn 3/3 |
| held-out (8) | 8/8 | 5/5 | 8/8 | cảnh báo cắt mảnh ở đầu 1/1 (HF06 sửa sau khi xem) |
| Pha 8 dev (12, đã xem) | 12/12 | 9/9 | 12/12 | nội dung trợ lý 2/2, nhãn mẫu tham khảo 3/3, câu luật không rẽ nhánh 1/1 |
Câu luật bị bắt nhầm sang biểu mẫu: **0/139**. API xem/tải 9 mẫu bổ sung: 9/9 khớp SHA256.

### 10.4 Giới hạn
Chưa có mẫu hòa giải tranh chấp lao động, hợp đồng thử việc riêng, mẫu thuê/mua bán/vay; mẫu tham khảo chưa đối chiếu
pháp lý (có mẫu ghi "Số CMND"); ~36% ô có ghi chú nhưng không ghép chắc chắn; danh sách ô có nhiễu; ngưỡng tự mở chọn trên
ít câu; HF02, HF06 không còn là held-out độc lập; `FORMS_ENABLED` mặc định code = 0 (chờ quyết).

---

## 11. API và giao diện
| Endpoint | Mô tả |
|---|---|
| `GET /api/health`, `/api/index-info` | Qdrant sẵn sàng, thông tin collection |
| `POST /api/chat` | `message, history?, thread_id?, model?` → `answer, sources, status, steps, tool, missing_fields, decline_reason, model, waiting_for_user, form` |
| `POST /api/chat/stream` | Như trên qua SSE: `step` từng bước, `done`, `error`; `ping` mỗi 15 giây |
| `GET /api/forms/{id}`, `/download` | Bản đọc mẫu; Word gốc (allowlist, kiểm SHA256) |

**Giao diện** (`fe/src/`): hiển thị **từng bước agent** theo thời gian thực (nhãn tiếng Việt, ví dụ "Phân tích câu hỏi",
"Tra biểu mẫu"); thẻ kết quả rule; form hỏi lại có danh sách chọn; danh sách nguồn; bản đọc biểu mẫu (bảng, sao chép, tải
Word); chọn model chính/dự phòng; lịch sử ở trình duyệt. SSE lỗi → tự chuyển `/api/chat`.
**Vì sao SSE + nhật ký bước:** câu tra cứu mất 1,5–5 phút; người dùng cần thấy hệ thống đang làm gì.

---

## 12. LLM, vận hành, an toàn dữ liệu
- **LLM:** endpoint tương thích OpenAI, `gpt-5.6-sol`, nhiệt độ 0 (D13). Model sau endpoint có thể đổi → mỗi lượt đo ghi
  `served_models` và **dấu vân tay** (D16, D17). Groq `gpt-oss-20b` chỉ là dự phòng khi hết token (D30), **chưa đo**.
- **Bí mật:** chỉ trong `be/.env` (không commit, không in giá trị).
- **Công tắc** (đọc mỗi câu hỏi; tắt = hành vi trước pha, có test):

  | Biến | Mặc định code | Máy dev | Tác dụng |
  |---|---|---|---|
  | `USE_GRAPH` | 1 | 1 | Agent LangGraph |
  | `FORMS_ENABLED` | 0 | **1** | Nhánh biểu mẫu |
  | `FORMS_PHASE8` | 1 | 1 | Bản đọc/tải Word, trợ lý mẫu |
  | `QU_ENABLED` | **1** | 1 | Hiểu câu hỏi Q1–Q4 |
  | `QU_MULTIQUERY` | **1** | 1 | Q5 |
  | `HYBRID_ENABLED` | 0 | 0 | Hybrid search |
- **An toàn index:** mọi thao tác index đều **sao lưu + checksum trước/sau** (`retrieval/checksum.py`). `legal_chunks`
  13.196 điểm, checksum `46dc7fb2…dc2e7` không đổi từ bản `final`. `legal_forms` 208 điểm (`143ce3f6…`), snapshot Qdrant
  trước mỗi lần index lại. Khôi phục: `docs/rollback_forms.md`.
- **Git:** mỗi pha có tag (`phase0-ok` … `final`, `phase8-ok`, `before-qu`, `phase8-done`, `before-hybrid`); bundle sao lưu
  `../backup-*.bundle`; **chưa push, chưa merge `mainV3`**.
- **Tài liệu cho agent lập trình:** `AGENTS.md` (cấu trúc, quy tắc), `STATE.md` (trạng thái).

---

## 13. Đánh giá: phương pháp và kết quả

### 13.1 Phương pháp
- **Bộ câu vàng** (`be/eval/golden*.json`, danh sách `docs/test_questions.md`): tách **in-sample** (dùng khi phát triển),
  **đã xem**, **held-out** (chưa dùng để chỉnh); câu hỏi held-out không được sửa (D19).
- **Ghi đủ ngữ cảnh mỗi lượt:** dấu vân tay, model thật, số lần gọi, token, thời gian.
- **Đo tầng riêng không tốn LLM** khi được: `run_forms --misused` (bắt nhầm), `run_intent` (Q3), `run_retrieval` (độ phủ Điều).
- **Nói thẳng dao động:** bộ 10–16 câu, chênh 1–2 câu giữa hai lượt là dao động (cùng mã, nhiệt độ 0 vẫn khác).

### 13.2 Bản `final` (20/10, 8 bộ, 352 lượt gọi LLM, ~1,29 triệu token vào)
| Bộ | Loại | Kết quả chính |
|---|---|---|
| golden (30) | in-sample | citation đúng 15/16; tool 10/10; tính 3/5; hỏi lại 5/5; từ chối 4/4; chặn nhầm 0/25 |
| golden_followup (14) | in-sample | citation đúng 8/14; số có nguồn 9/9 |
| golden_tools (21) | in-sample | tool 12/12; tính 6/6; hỏi lại 6/6; từ chối đúng 6/6 |
| golden_heldout (20) | đã xem | citation 4/5 (nhóm chính); tool 4/4 |
| golden_heldout_validator (18) | đã xem | citation 12/12; chặn nhầm 0/16 |
| golden_heldout_validator_v2 (16) | held-out | citation 8/10; số có nguồn 11/11; chặn nhầm 0/14 |
| golden_multistep (10) / v2 (10) | in-sample / minh họa | hoàn thành đúng 8/10 và 7/10 |
Ổn định mọi lượt: rule tính đúng khi đủ dữ kiện; validator không chặn nhầm; không lạm dụng tool. Tiến hóa Pha 0 → final:
`final_report_notes.md` §4.

### 13.3 Sau bản `final`
| Hạng mục | Kết quả | Nguồn |
|---|---|---|
| Phần I biểu mẫu (21/10) | đúng loại 12/12 + 8/8; hồi quy luật 25/29 cả bật lẫn tắt (final 26/29), node mẫu không chạy ở câu luật nào | `final_report_notes.md` phụ lục |
| Đóng Pha 8 (24/10) | §10.3 | `phase8_results.md` |
| QU Q3 (23/10) | §5.3 | `bao_cao_query_understanding.md` B.7 |
| Độ phủ Điều, bản dense | Top 20: 43/45; Top 5: 43/45; đủ mọi Điều ở Top 5: 42/45 | `qu_retrieval_base.json` |
| Độ phủ Điều, QU (Q1+Q2) | 43/45 / 43/45 / 42/45 — bằng bản dense (§5.3) | `qu_retrieval_qu.json` |
| Độ phủ Điều, QU + Q5 (GPU) | 44/45 / 44/45 / 43/45 — +1 câu (H17) so với dense | `qu_retrieval_qu_mq.json` |
| Hybrid (GPU, 4 cấu hình) | 42/45 (kém dense 1 câu, H02); bẫy số 15/15 như dense → không bật (§4.3) | `gpu_h1_*.json` |
| Hồi quy đầu-cuối QU | citation tăng ở golden, held-out v2; tools giữ 100%; chặn nhầm 0 (§5.3) | `qu_e2e_*.json` |
| ColBERT | **chưa đo** | `STATE.md` |

---

## 14. Hiệu năng
(`docs/performance_20261021.md`, đo đơn lẻ trên máy dev, không phải cam kết.)
| Thành phần (1 câu, 2 lượt tra) | Giây | Tỷ lệ |
|---|---:|---:|
| Reranker (2 lượt) | 343,9 | **~91%** |
| LLM (5 lượt) | 14,6 | ~4% |
| Embedding | 20,0 (gồm nạp ví dụ router lần đầu) | ~5% |
| Qdrant | 0,1 | ~0% |

| Loại câu | Thời gian thường thấy | Vì sao |
|---|---|---|
| Rule, biểu mẫu có số/tên rõ, chủ đề ngoài dữ liệu, câu nêu rõ Điều (Q1) | dưới 1 giây – 20 giây | **Không** chạy reranker |
| Tra cứu 1 ý | 1,5–2 phút | 1 lượt reranker |
| Nhiều ý / tra lại | 3–5 phút | 2–3 lượt, chạy lần lượt |

**Hướng tăng tốc đã đánh giá:** gọi reranker trực tiếp bỏ lượt chạy thừa (**168 → 80 giây, cùng thứ hạng, đã đo**); rerank
10 đoạn (80 → 32 giây, đã đo, rủi ro sót căn cứ); ONNX int8 / DirectML (chưa đo, cần thêm thư viện); ColBERT làm tầng
chấm lại (§4.4); gộp/song song các ý; GPU rời.

---

## 15. Quá trình phát triển
| Pha | Nội dung | Tag / commit |
|---|---|---|
| 0 | Baseline RAG, bộ câu vàng, eval (Groq) | `phase0-ok` |
| 1 | Viết lại câu nối tiếp | `phase1-ok` |
| 2 / 2b | Tool calling + Rule Engine, dấu vân tay; tên văn bản chính thức | `phase2-ok`, `phase2b-ok` |
| 3 | Legal Validator | `phase3-ok` |
| 4 | Agent LangGraph, hỏi lại | `phase4-ok`, `phase4-ok2` |
| 7 | Frontend cho agent (SSE, thẻ rule, form hỏi lại) | `phase7-ok` |
| H | Eval cuối, báo cáo | **`final`** (`c3dbe55`) |
| D32 | Câu hỏi nêu Điều không tồn tại | nhánh `post-final` |
| I | Biểu mẫu trống, `legal_forms` | `phase8-ok` |
| 8 | Tìm mẫu theo nhu cầu, bản đọc, tải Word | `65e869d` |
| QU | Hiểu câu hỏi Q1–Q5 | nhánh `query-understanding`, từ `before-qu` |
| 8 (mở rộng, đóng) | Sửa tên mẫu, trợ lý mẫu, 10 mẫu bổ sung, đo nghiệm thu | **`phase8-done`** |
| Hybrid | Dense + sparse RRF (dựng 26/10, đo 30/10: không hơn dense → giữ tắt) | từ `before-hybrid` |
| Bỏ | MongoDB (D), sửa rule (F), mở rộng lĩnh vực (G) — D31 | — |

---

## 16. Giới hạn và hướng phát triển
**Giới hạn chính** (đầy đủ: `docs/han_che.md`): chỉ 6 lĩnh vực, thiếu luật việc làm/BHXH/đất đai…; không theo dõi hiệu
lực; rule chưa duyệt chuyên gia; validator không hiểu nghĩa; tra cứu chậm (CPU); lịch sử chỉ ở trình duyệt; chỉ 1 người
dùng; model sau endpoint có thể đổi.

**Hướng phát triển theo ưu tiên** (đầy đủ: `docs/future_work.md`, quyết định đang chờ: `STATE.md` mục 6):
1. Đo hybrid → quyết định bật; rồi ColBERT làm tầng chấm lại (phương án B).
2. Gọi reranker trực tiếp (~2 lần nhanh hơn, đã đo).
3. Hồi quy đầu-cuối với QU → quyết định bật mặc định.
4. Câu "không đủ căn cứ" do code viết; bỏ riêng câu sai thay vì cả câu trả lời.
5. Bổ sung luật việc làm/BHTN/BHXH (cần văn bản từ chủ dự án).
6. Trợ lý mẫu phương án B (LLM diễn giải có validator); bộ held-out biểu mẫu mới.
7. MongoDB cho hội thoại/checkpoint; tên chính thức cho ~150 văn bản; metadata quan hệ sửa đổi/thay thế.

---

## Phụ lục A — Tính năng ↔ kỹ thuật ↔ mã ↔ quyết định
| Tính năng người dùng thấy | Kỹ thuật | Mã chính | Quyết định / tài liệu |
|---|---|---|---|
| Tra cứu có trích dẫn | Chunk theo Điều, dense (+ hybrid), cross-encoder, prompt có locator, JSON schema | `ingestion/`, `retrieval/`, `rag/` | D6, D8, chương A |
| Tính tiền/ngày | Tool calling, trích nguyên văn, rule `Decimal` | `router/tool_router.py`, `legal_tools/`, `rules/` | D4, D7, D15, D29 |
| Hỏi lại khi thiếu | LangGraph `interrupt`/resume, `thread_id` | `agent/` | D23 |
| Từ chối có lý do | Danh sách ca chưa hỗ trợ trong runner | `legal_tools/runner.py` | D15 |
| Câu nhiều ý | Decomposition (code phát hiện + LLM tách), plan, ghép bằng code | `agent/planner.py`, `nodes.py` | D25, D29 |
| Câu nối tiếp | Query rewriting có kiểm phủ từ | `rag/reflection.py` | D12, D14 |
| Không bịa căn cứ | Legal Validator, D32 | `validator/` | D20, D21, D32 |
| Hiểu câu hỏi tốt hơn | Q1–Q5 (structuring, expansion, intent, scope, multi-query + RRF) | `query/` | chương B |
| Tìm/xem/tải mẫu, hướng dẫn | Parser ghép chặt, catalog SHA256, bản đọc Word, trợ lý mẫu | `forms/`, `api/forms.py` | FM1, `form_map.md`, `phase8_results.md` |
| Thấy tiến trình | SSE + nhật ký bước | `api/main.py`, `fe/src/` | Phần E |
| Kết quả đáng tin về đo lường | Dấu vân tay, held-out, ghi token | `eval/` | D16, D17, D19 |

## Phụ lục B — Tài liệu nguồn (giữ để tra chi tiết)
| File | Nội dung | Trạng thái so với bản này |
|---|---|---|
| `cau_truc_du_an.md` | Cấu trúc theo chương báo cáo | Gộp; một số số liệu cũ (test 156, F8 "tắt mặc định") |
| `bao_cao_du_lieu.md` (chương A) | Ingestion, chunking, metadata | Gộp tóm tắt; chi tiết vẫn tham chiếu |
| `bao_cao_query_understanding.md` (chương B) | QU Q1–Q5 | Gộp; mục B.7.2 cũ (bản này có số đo nền) |
| `final_report_notes.md` | Số liệu bản `final`, phụ lục Phần I | Bảng cũ giữ nguyên, không sửa |
| `form_map.md`, `phase8_plan.md`, `phase8_results.md` | Biểu mẫu | `phase8_results.md` cập nhật 24/10 |
| `query_understanding_plan.md` | Kế hoạch QU | Kế hoạch, không phải kết quả |
| `performance_20261021.md` | Đo độ trễ | Nguồn số liệu §14 |
| `han_che.md`, `van_ban_ho_tro.md`, `bieu_mau_ho_tro.md` | Giới hạn, danh sách văn bản/mẫu | Cập nhật 24/10 |
| `decisions.md`, `decisions_2.md` | Quyết định D1–D32 (+ các quyết định sau `final`) | Nguồn lý do |
| `progress.md` | Nhật ký theo thời gian | Cập nhật 24/10 |
