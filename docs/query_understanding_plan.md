# Kế hoạch: Hiểu câu hỏi (Query Understanding, Pha QU)

Ngày 23/10/2026. Nhánh `query-understanding`, tag điểm xuất phát `before-qu` (= `21dd755`). Chủ dự án đồng ý dùng
kỹ thuật query translation cho phần hiểu câu hỏi và cho triển khai.

## 1. Vấn đề

Hiện không có bước hiểu câu hỏi thống nhất; xử lý câu hỏi rải ở 6 chỗ (chuẩn hóa Unicode, viết lại câu nối tiếp,
phân loại embedding, regex biểu mẫu, tách ý, bộ chọn tool). Câu hỏi được đưa nguyên văn vào embedding. Hậu quả đã thấy:

| Hiện tượng | Ca |
|---|---|
| Lỗi chính tả / cách nói lạ trượt từ khóa | "viết đơn xin hộ trợ thất nghiệp" bị từ chối (23/10) |
| Từ đời thường khác thuật ngữ luật | V05 "nghỉ phép năm" ≠ "nghỉ hằng năm"; "tăng ca", "đuổi việc", "mất việc" |
| Người dùng nêu rõ "Điều 35 BLLĐ" vẫn tìm theo nghĩa + rerank ~100 s | — |
| Chủ đề biết trước là thiếu dữ liệu vẫn tra 112 s rồi bị chặn | Thủ tục hưởng trợ cấp thất nghiệp (23/10) |
| Tìm sót Điều đúng | F04, FU13, H17, MS02, MS04 |

## 2. Thiết kế

Gói mới `be/query/`, node mới `understand` (sau `rewrite`, trước `route`) và một lớp bọc retriever. Mọi thứ sau công
tắc `QU_ENABLED` (mặc định **0** đến khi đo xong; `QU_ENABLED=0` = hành vi `before-qu`). Q5 có công tắc riêng
`QU_MULTIQUERY`.

| # | Kỹ thuật | Cách làm | LLM? | File |
|---|---|---|---|---|
| Q1 | Query structuring: bóc tham chiếu → tra thẳng | Câu nêu **cả văn bản và Điều** có thật (ví dụ "Điều 35 Bộ luật Lao động") → lấy thẳng các đoạn của Điều đó bằng bộ lọc payload Qdrant; ≤ 5 đoạn thì bỏ reranker | Không | `query/refs.py`, `query/retriever.py` |
| Q2 | Dịch từ đời thường → thuật ngữ pháp lý | Bảng từ điển bằng code; thuật ngữ được **nối thêm** vào câu tra (không thay câu gốc) | Không | `query/terms.py` |
| Q3 | Chuẩn hóa chính tả + phân loại ý định "hỏi mẫu" | Bậc thang: từ khóa (có sẵn) → embedding so với câu ví dụ → LLM chỉ cho vùng xám; LLM trả `{form_request, normalized}`, code kiểm câu chuẩn hóa gần câu gốc và không thêm số | Chỉ vùng xám | `query/intent.py` |
| Q4 | Nhận diện chủ đề nằm ngoài dữ liệu | Danh sách **hẹp**, mỗi chủ đề kèm lý do đã kiểm trên dữ liệu; câu một ý khớp thì trả lời ngay bằng code, gợi ý mẫu nếu có | Không | `query/scope.py` |
| Q5 | Multi-query + RRF (RAG-fusion) | LLM viết 2 cách hỏi bằng thuật ngữ pháp lý (code kiểm không thêm số/Điều); mỗi cách lấy 20 đoạn (rẻ), gộp RRF, **rerank 1 lần** | Có (1 lần/lượt tra) | `query/retriever.py` |
| — | Không làm: HyDE | Đoạn luật giả có thể chứa số/Điều bịa, kéo lệch kết quả tìm | — | — |

Nguyên tắc: LLM chỉ đề xuất, code kiểm; phiếu hiểu câu hỏi **không** dùng để trả lời hay tính toán; dữ kiện cho tool
vẫn lấy từ lời người dùng; LLM lỗi/hết token → quay về luồng cũ. Quyết định từ chối "điền/soạn hộ" giữ bằng code.

Phạm vi Q4 đã kiểm trên dữ liệu (`be/ingestion_output.json`): NĐ 283/2026 có 33 đoạn về **xử phạt** liên quan bảo hiểm
thất nghiệp, nên chỉ câu hỏi về **điều kiện/thủ tục/hồ sơ/mức hưởng trợ cấp thất nghiệp** là ngoài dữ liệu; câu hỏi
về phạt, trốn/chậm đóng vẫn đi tra cứu. Các chủ đề khác (BHYT, đất đai, ly hôn, khiếu nại…) đều có đoạn trong dữ liệu
nên **không** đưa vào danh sách.

## 3. Đo lường (trước khi bật mặc định)

| Đo | Bộ | Chi phí |
|---|---|---|
| Độ phủ Điều: Điều đúng trong top 20 / top 5 | 62 câu tra cứu có `articles` (golden, followup, heldout, validator v1/v2) | 0 token; reranker CPU ~1,5–2 giờ mỗi cấu hình |
| Nhận diện "hỏi mẫu": đúng / bắt nhầm | 139 câu luật cũ + 12 câu golden_forms + bộ biến thể mới `golden_query_variants.json` (dev) | 0 token (bậc 1–2); vùng xám có LLM |
| Hồi quy đầu-cuối | golden, golden_tools, golden_heldout_validator_v2, QU bật | ~500 nghìn token, ~1 giờ — **hỏi chủ dự án trước khi chạy** |

`golden_forms_heldout.json` chỉ dùng để đo, không chỉnh ngưỡng theo nó (HF02 đã bị xem, ghi trong `han_che.md`).

## 4. Các bước

1. Kế hoạch này; nhánh, tag.
2. Script đo độ phủ Điều `eval/run_retrieval.py`; chạy nền đo nền (QU tắt).
3. Q2 + Q1 + Q4 (thuần code) + test offline.
4. Q3 + bộ biến thể + test; đo nhận diện.
5. Q5 + test; đo độ phủ Điều có/không Q5.
6. Node `understand`, lớp bọc retriever trong API sau công tắc; test công tắc tắt = hành vi cũ.
7. Ghi kết quả vào `docs/query_understanding_results.md`, cập nhật `han_che.md`, README.
8. Hồi quy đầu-cuối (sau khi chủ dự án đồng ý chi phí), rồi mới quyết định bật mặc định.

## 5. Hoàn tác

`QU_ENABLED=0` (và `QU_MULTIQUERY=0`) rồi khởi động lại backend. Không ghi index: `legal_chunks`, `legal_forms` không đổi
(kiểm checksum trước/sau). Mã: `git diff before-qu`.
