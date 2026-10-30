# Chương bổ sung A — Dữ liệu, tiền xử lý, chunking và metadata

> **Bản tổng hợp mới nhất:** `docs/bao_cao_tong_hop.md` (24/10/2026) gộp file này cùng các báo cáo khác; khi số liệu khác nhau, theo bản tổng hợp.

Phần của báo cáo đồ án (đi kèm `docs/cau_truc_du_an.md`, mục 3.3). Mã: `be/ingestion/` (loader → cleaner → legal_parser
→ chunker → indexer), `be/retrieval/qdrant_store.py`, `be/embeddings/`. Mọi số liệu đếm trực tiếp từ
`be/ingestion_output.json` (13.196 bản ghi) và thư mục `DATA/` ngày 23/10/2026.

## A.1 Nguồn dữ liệu

### A.1.1 Tổ chức thư mục
```
DATA/
├── <Lĩnh_vực>/<loại_văn_bản>/<tệp>.docx    ← dữ liệu luật, được ingest vào legal_chunks
│     Lĩnh vực: Dan_Su, Hang_Hai, Hinh_Su, Lao_Dong, To_Tung_Dan_Su, To_Tung_Hinh_Su
│     Loại: luat, nghi_dinh, nghi_quyet, thong_tu, quyet_dinh, cong_van, phap_lenh, van_ban_huong_dan, danhmucnganhnghe
├── legal_forms/v1, v1.1/                    ← biểu mẫu trống dạng JSONL (đã tách sẵn), index vào legal_forms
└── word/                                    ← DOCX luật + 63 tệp "Mẫu số…" (chưa theo dõi Git), chỉ dùng cho biểu mẫu Pha 8
```
Cấu trúc thư mục **chính là metadata**: lĩnh vực và loại văn bản được suy ra từ 2 cấp thư mục đầu (A.3.1). Tên tệp
theo mẫu `<số>_<năm>_<ký hiệu>_<mã>.docx` (ví dụ `145_2020_ND-CP_459400.docx`), cho phép lấy năm từ tên tệp.

### A.1.2 Thống kê theo lĩnh vực
| Lĩnh vực (`domain`) | Văn bản | Theo loại | Số chunk | Chunk không có Điều |
|---|---:|---|---:|---:|
| Lao động (`lao_dong`) | 18 | 1 luật (BLLĐ 2019, VBHN 2026), 10 NĐ, 6 TT, 1 danh mục nghề | 2.058 | 155 |
| Dân sự (`dan_su`) | 9 | 1 luật (BLDS 2015), 5 NĐ, 3 NQ | 1.535 | 10 |
| Hình sự (`hinh_su`) | 32 | 1 luật (BLHS, VBHN), 18 NQ, 9 công văn, 3 NĐ, 1 TTLT | 1.775 | 85 |
| Hàng hải (`hang_hai`) | 55 | 1 luật (VBHN), 26 NĐ, 23 TT, 5 QĐ | 4.497 | 269 |
| Tố tụng dân sự (`to_tung_dan_su`) | 12 | 1 luật, 6 NQ, 1 pháp lệnh, 2 TT, 2 VB hướng dẫn | 1.298 | 23 |
| Tố tụng hình sự (`to_tung_hinh_su`) | 29 | 1 luật, 19 TT, 5 NĐ, 3 NQ, 1 pháp lệnh | 2.033 | 29 |
| **Tổng** | **155** | | **13.196** | **571** |

Mỗi văn bản sinh từ 1 đến 777 chunk (trung vị 37). Hàng hải có nhiều chunk nhất nhưng không có rule tính toán; Lao động
có ít văn bản hơn nhưng có đủ rule và biểu mẫu (xem `cau_truc_du_an.md` mục 1.3).

## A.2 Quy trình xử lý (pipeline ingestion)
```mermaid
flowchart LR
  A[DATA/*.docx, *.doc] --> B[discover_documents<br/>quét, sắp xếp ổn định]
  B --> C[load_document<br/>đọc body theo thứ tự + suy metadata]
  C --> D[clean_text<br/>chuẩn hóa thận trọng]
  D --> E[parse_structure<br/>tách Chương/Điều/Khoản/Điểm]
  E --> F[gom theo Điều,<br/>tách Điều dài theo Khoản]
  F --> G[ingestion_output.json<br/>13.196 chunk]
  G --> H[build_retrieval_text<br/>+ BGE-M3 1024 chiều]
  H --> I[(Qdrant legal_chunks<br/>cosine, ID uuid5)]
```
Hai lệnh, tách riêng để kiểm tra kết quả chunk trước khi tốn thời gian embedding:
```powershell
cd be
..\venv\Scripts\python.exe -m ingestion.chunker [--data-dir ..\DATA] [--limit N]   # → be/ingestion_output.json
..\venv\Scripts\python.exe -m ingestion.indexer                                     # → Qdrant legal_chunks
```

### A.2.1 Phát hiện tài liệu (`loader.discover_documents`)
- Quét đệ quy mọi `.docx`/`.doc`; nếu một `.doc` có bản `.docx` cùng tên thì chỉ lấy `.docx`.
- Sắp xếp theo đường dẫn (không phân biệt hoa thường) để thứ tự, và vì thế số thứ tự chunk, ổn định giữa các lần chạy.
- Lỗi từng tệp được gom lại và in ra cuối (mã thoát 1), **không bỏ qua âm thầm**; các tệp khác vẫn được xử lý.

### A.2.2 Đọc văn bản (`loader._read_docx`)
- Duyệt trực tiếp XML `body` của DOCX để **giữ đúng thứ tự đoạn văn và bảng** (python-docx tách riêng hai loại nếu đọc
  bằng `document.paragraphs`).
- Đoạn văn: lấy text, bỏ đoạn rỗng. Bảng: mỗi hàng thành một dòng, các ô nối bằng `" | "`, bỏ hàng rỗng.
- `.doc` cũ (chỉ có `Lao_Dong/danhmucnganhnghe/attachfile001.doc`): chuyển sang DOCX bằng LibreOffice (`soffice
  --headless`) trong thư mục tạm; thiếu LibreOffice thì báo lỗi kèm hướng dẫn.

### A.2.3 Làm sạch (`cleaner.clean_text`) — thận trọng có chủ đích
Chỉ: chuẩn hóa Unicode **NFC** (dấu tiếng Việt dựng sẵn, để so khớp chuỗi ổn định), thống nhất xuống dòng `\n`, bỏ
khoảng trắng cuối dòng, gộp nhiều dòng trống liền nhau, bỏ dòng trống đầu/cuối.
**Không** xóa số Điều, chú thích, ngày tháng, nội dung "được sửa đổi/bãi bỏ" (quy tắc trong `AGENTS.md`): văn bản pháp
luật phải được trích nguyên văn, nên mọi phép làm sạch mạnh hơn đều có nguy cơ làm sai căn cứ.

## A.3 Parser cấu trúc pháp lý (`legal_parser.py`)

### A.3.1 Metadata cấp văn bản (`loader.load_document`)
| Trường | Cách lấy | Ví dụ |
|---|---|---|
| `domain` | Thư mục cấp 1, chuẩn hóa (chữ thường, ký tự lạ → `_`) qua bảng alias | `Lao_Dong` → `lao_dong` |
| `doc_type` | Thư mục cấp 2, qua bảng alias (sửa cả lỗi chính tả thư mục) | `van_an_huong_dan` → `van_ban_huong_dan` |
| `doc_name` | Tên tệp bỏ đuôi | `145_2020_ND-CP_459400` |
| `year` | Số năm 19xx/20xx đầu tiên trong tên tệp; không có thì trong 3.000 ký tự đầu | `2020` |
| `effective_date` | Regex "có hiệu lực (thi hành) (kể từ) ngày dd/mm/yyyy" hoặc "ngày d tháng m năm yyyy", lần khớp **đầu tiên** | `2021-01-01` |
| `status` | Gán `in_force` cho mọi văn bản (chủ dự án xác nhận) | `in_force` |
| `document_role`, `related_documents` | Mặc định `primary`, `[]`; ngoại lệ được khai báo tay cho cặp TT 11/2020 ↔ phụ lục `attachfile001.doc` | `supplementary` / `supplements` |
| `source_file`, `source_path` | Tên tệp, đường dẫn tuyệt đối khi ingest | `VBPLHN2026.docx` |

Kết quả trên 155 văn bản: `year` có ở 155/155; `effective_date` chỉ tìm được ở **84/155**. Vì `year` ưu tiên tên tệp,
văn bản hợp nhất `VBPLHN2026` (BLLĐ 2019) mang năm 2026.

### A.3.2 Nhận diện cấp cấu trúc (duyệt từng dòng)
| Cấp | Biểu thức (rút gọn) | Điều kiện | Nhãn lưu |
|---|---|---|---|
| Chương | `^Chương <số/chữ>` (+ tiêu đề sau `:` `.` `-`) | Luôn | `Chương VI` (+ tiêu đề) |
| Điều | `^Điều \d+[a-z]?` | Luôn | `Điều 98`, `Điều 12a` |
| Khoản | `^\d{1,3}[.)]` | **Chỉ sau khi đã gặp một Điều** (tránh nhầm danh sách đánh số ở phần mở đầu) | `Khoản 1` |
| Điểm | `^[a-zđ][.)]` | **Chỉ khi đã có Điều và Khoản** | `Điểm a` |

Mỗi dòng tiêu đề mở một đoạn (segment) mới và **được giữ lại trong nội dung**; dòng thường được nối vào đoạn hiện tại.
Mỗi đoạn ghi `start_offset`/`end_offset` (vị trí ký tự trong văn bản đã làm sạch) để truy ngược về nguồn.

### A.3.3 Gom đoạn thành chunk
1. **Phần mở đầu** (quốc hiệu, số hiệu, "Căn cứ…") chưa thuộc Chương/Điều nào → một chunk riêng, không dính vào Điều 1.
2. **Tiêu đề Chương/Mục đứng một mình** → gộp vào Điều ngay sau nó (tiêu đề lẻ không có giá trị tìm kiếm).
3. **Gom tất cả đoạn của cùng một Điều.** Nếu tổng ≤ `MAX_CHUNK_CHARS` = **2.000 ký tự** → **1 chunk = 1 Điều**; khi
   đó `clause`/`point` để trống vì chunk trải nhiều Khoản.
4. **Điều dài hơn 2.000 ký tự** → tách theo ranh giới **Khoản**, mỗi chunk giữ nhãn `clause` đúng của nó.
5. **Khoản vẫn quá 2.000 ký tự** → cắt cửa sổ 2.000 ký tự, lùi về **cuối dòng** hoặc **cuối câu** (`". "`) gần nhất;
   không bao giờ cắt giữa từ nếu tìm được ranh giới. Các mảnh giữ cùng nhãn Điều/Khoản.
6. Không có tiêu đề nào (văn bản không chia Điều, ví dụ công văn) → cả văn bản thành các chunk không có `article`.

Lý do chọn đơn vị **Điều**: citation pháp lý được nêu theo Điều/Khoản; một chunk đúng bằng một Điều giúp trích dẫn
khớp locator và LLM thấy đủ ngữ cảnh của Điều. Giới hạn 2.000 ký tự giữ chunk vừa cửa sổ của reranker (512 token).

### A.3.4 Kết quả chunking
| Loại chunk | Số lượng | Ghi chú |
|---|---:|---|
| Nguyên một Điều (`clause` = null) | 5.650 | Điều ≤ 2.000 ký tự |
| Một Khoản (hoặc mảnh của Khoản) | 6.975 | Từ các Điều dài |
| Không có Điều (mở đầu, phụ lục, văn bản không chia Điều) | 571 | **Không** được đưa vào ngữ cảnh trích dẫn (A.5) |
| Có nhãn `point` (Điểm) | 0 | Điểm luôn nằm chung chunk với Khoản nên nhãn Điểm không được ghi |
| Có nhãn `chapter` | 9.833 | |

Độ dài nội dung: nhỏ nhất 3, trung vị 510, trung bình 705, phân vị 90 là 1.802, lớn nhất 2.000 ký tự.

## A.4 Cấu trúc metadata của chunk

### A.4.1 Bản ghi đầy đủ (`be/ingestion_output.json`)
Ví dụ thật (rút gọn `content`, `source_path`):
```json
{
 "chunk_id": "lao_dong:luat:VBPLHN2026:2026:0b46717f07c90ac9:00122",
 "domain": "lao_dong", "doc_type": "luat", "doc_name": "VBPLHN2026", "year": 2026,
 "chapter": "Chương VI", "article": "Điều 98", "clause": null, "point": null,
 "content": "Điều 98. Tiền lương làm thêm giờ, làm việc vào ban đêm\n1. Người lao động làm thêm giờ được trả lương …",
 "effective_date": "2021-01-01", "status": "in_force",
 "document_role": "primary", "related_documents": [],
 "source_file": "VBPLHN2026.docx", "source_path": "…/DATA/Lao_Dong/luat/VBPLHN2026.docx",
 "start_offset": 84911, "end_offset": 85907
}
```
| Nhóm | Trường | Dùng ở đâu |
|---|---|---|
| Định danh | `chunk_id` = `domain:doc_type:doc_name:year:document_id:STT(5 chữ số)`; `document_id` = 16 ký tự đầu SHA-256 của `source_path|doc_name` | Khóa ổn định, sinh ID điểm Qdrant |
| Văn bản | `domain`, `doc_type`, `doc_name`, `year` | Bộ lọc tìm kiếm, hiển thị nguồn |
| Locator | `chapter`, `article`, `clause`, `point` | Citation; Q1 tra thẳng theo Điều |
| Nội dung | `content` (nguyên văn, gồm cả dòng tiêu đề) | Embedding, rerank, trích dẫn, validator |
| Hiệu lực | `effective_date`, `status` | Lọc `status`; hỗ trợ lịch sử hiệu lực về sau |
| Quan hệ | `document_role`, `related_documents[{source_file, relationship}]` | Liên kết văn bản – phụ lục |
| Truy vết | `source_file`, `source_path`, `start_offset`, `end_offset` | Đối chiếu vị trí trong tệp gốc |

### A.4.2 Payload trong Qdrant (`qdrant_store.LAW_PAYLOAD_KEYS`)
Chỉ 12 trường được lưu cùng vector: `chunk_id, content, domain, doc_type, doc_name, year, chapter, article, clause,
point, status, source_file`. ID điểm = `uuid5(NAMESPACE_URL, "legal-chunk:" + chunk_id)`: cùng chunk luôn cùng ID nên
upsert lại **ghi đè, không nhân đôi**. Danh sách Điều của từng văn bản (`articles_by_doc`) được đọc từ payload, dùng cho
kiểm tra "Điều không tồn tại" (D32) và Q1.

### A.4.3 Văn bản đem đi embedding (`indexer.build_retrieval_text`)
Ghép các dòng tiêu đề metadata trước nội dung, để vector mang cả ngữ cảnh "đây là Điều nào của văn bản nào":
```
Loại văn bản: luat
Tên văn bản: VBPLHN2026
Năm: 2026
Chương: Chương VI
Điều: Điều 98
Hiệu lực: in_force
Điều 98. Tiền lương làm thêm giờ, làm việc vào ban đêm …
```
BGE-M3 dense (1024 chiều, `max_length` 2.048 token, FP32, batch 8), khoảng cách cosine. Vector được lưu đệm ở
`be/embeddings_output/embeddings.npy` kèm tệp SHA-256 của danh sách văn bản: văn bản đổi thì tự tính lại, không dùng
nhầm vector cũ. Reranker chỉ chấm `content` (không có dòng metadata).

### A.4.4 Tên hiển thị chính thức
`doc_name` là mã tệp. Bảng `be/config/official_doc_names.json` ánh xạ sang tên chính thức + bí danh cho 3 văn bản
(BLLĐ 2019, BLDS 2015, NĐ 145/2020), lấy bằng chứng từ bảng tiêu đề trong chính tệp DOCX (D8); 152 văn bản còn lại
hiện mã tệp. Validator dùng bảng này để chấp nhận tên văn bản LLM nêu ("Bộ luật Lao động năm 2019").

## A.5 Dữ liệu được dùng khi trả lời
- Truy xuất: Qdrant Top 20 (bộ lọc `domain` khi router đủ tin cậy ≥ 0,75; không ra kết quả thì tìm lại không lọc) →
  reranker Top 5.
- `rag/prompt.build_prompt` **chỉ** đưa vào ngữ cảnh chunk có đủ `chunk_id`, `content`, `doc_name`, `article` và nguồn
  (`source_path`/`source_file`); chunk thiếu được ghi vào `excluded_context` kèm lý do. Đây là lý do 571 chunk không có
  Điều không bao giờ thành citation.

## A.6 Dữ liệu biểu mẫu (tóm tắt)
| Nguồn | Xử lý | Kết quả |
|---|---|---|
| `DATA/legal_forms/v1/form_chunks.jsonl` (212 chunk mẫu, 15 văn bản; 131 chunk phụ lục riêng) | `forms/parse.py`: lấy số mẫu, tiêu đề, mục cần điền, ghi chú "(n)" và ghép **chặt** ô ↔ ghi chú; `forms/index.py`: kiểm khóa trùng trước khi ghi, loại 14 đoạn mục lục | `legal_forms`: 198 điểm, 156 khóa; checksum `legal_chunks` kiểm trước/sau |
| `DATA/word/` 63 tệp "Mẫu số…" | `forms/docx_reader.py` đọc XML DOCX thành khối đoạn/bảng (giữ tab, ngắt dòng, căn lề, ô gộp); `forms/build_catalog.py` ghi catalog có SHA-256 | `be/config/phase8_forms.json`: 62 bản đọc có cấu trúc + 1 bản hạn chế (hình/hộp chữ) |

## A.7 Hạn chế và rủi ro của khâu dữ liệu
- **Không có metadata quan hệ sửa đổi/thay thế** giữa văn bản (chỉ có cặp TT 11/2020 – phụ lục) → không phát hiện văn
  bản hết hiệu lực hay mâu thuẫn; `status` là giá trị gán, không suy ra.
- `effective_date` theo regex lần khớp đầu, có thể là ngày hiệu lực của văn bản được nhắc tới; thiếu ở 71 văn bản.
- Nhãn Điểm không được ghi; Khoản chỉ có ở chunk tách từ Điều dài → citation thường ở mức Điều.
- Bảng chỉ còn chữ (ô nối bằng `|`), mất cấu trúc ô gộp; hình ảnh, hộp chữ trong DOCX luật không được đọc.
- **Chạy lại `ingestion.chunker` trên `DATA/` hiện tại sẽ quét cả `DATA/word/`** (77 tệp ở độ sâu 3 cấp sẽ thành
  `domain = "word"`, 24 tệp nông hơn báo lỗi). Cần chỉ định `--data-dir` hoặc loại `word/` trước khi ingest lại.
- `document_id` băm từ `source_path` tuyệt đối của máy đã ingest (`C:/Users/Admin/Downloads/vbPLsua1/…`): ingest lại ở
  thư mục khác sẽ ra `chunk_id`/ID điểm khác, upsert vào collection cũ sẽ **nhân đôi** dữ liệu. Index hiện tại không bị
  ảnh hưởng (đã được sao lưu và kiểm checksum `46dc7fb2…dc2e7`).
