# Chạy RAG

Tại thư mục `be/` (dùng venv ở thư mục gốc repo):

```powershell
python -m pip install -r requirements.txt
python -m rag.pipeline "Điều kiện có hiệu lực của hợp đồng dân sự là gì?" --collection legal_chunks
```

Lệnh cần Qdrant có collection đã index và hai model BGE-M3/reranker.
Model có thể được tải lần đầu. Không cần tạo lại chunk hay re-index chỉ để dùng RAG.
Bỏ câu hỏi khỏi lệnh để CLI hỏi tại terminal.

Tạo hoặc sửa file `be/.env`:

```dotenv
BASE_URL=https://<endpoint tương thích OpenAI>/v1
API_KEY=
MODEL=gpt-5.6-sol
QDRANT_URL=http://localhost:6333
```

Điền key thật sau `API_KEY=` trong `be/.env` trên máy của bạn. Không commit file
này. Key chỉ đọc từ file, không lấy từ biến môi trường shell hay nội suy `${...}`.
Model được cấu hình trong cùng file. Pipeline gửi câu hỏi và context đủ citation
trong Top 5 tới endpoint LLM đã cấu hình khi bạn chạy lệnh.

Luồng thực thi:

1. Reflection chuẩn hoá Unicode/xuống dòng/khoảng trắng ngoài câu hỏi. Nếu có `history`
   (tối đa 6 tin, đã cắt khối căn cứ, mỗi tin tối đa 1000 ký tự), LLM viết lại câu nối
   tiếp thành câu độc lập. Code kiểm tra câu viết lại: số và lượng viết bằng chữ phải có
   trong tin của người dùng; từ có nghĩa phải phủ ít nhất 75%. Không đạt hoặc LLM lỗi thì
   dùng nguyên văn "câu user trước + câu hiện tại". Không có history thì không gọi LLM.
2. Router phân loại intent/domain. Confidence thấp không tự hard-filter domain.
   Câu `legal_question`/`legal_tool` đi qua `router/tool_router.py`: LLM chọn một trong 7 tool hoặc "none" và chép
   nguyên văn dữ kiện của người dùng; `legal_tools/runner.py` kiểm tra, chuẩn hóa số bằng code rồi gọi rule.
   Kết quả: `tool_result` (số do rule tính), `need_more_info` (hỏi gộp các dữ kiện thiếu) hoặc `tool_declined`
   (trường hợp chưa hỗ trợ, kèm căn cứ). Câu trả lời do code dựng (`legal_tools/render.py`). "none" thì đi tiếp RAG.
3. Retriever lấy tối đa 20 chunk từ Qdrant; reranker chọn tối đa 5.
4. Prompt Builder chọn các chunk có tên văn bản, Điều và nguồn trong Top 5.
5. LLM trả JSON theo schema `{sufficient, answer, evidence}`: đánh giá đủ căn cứ,
   viết phần giải thích `answer` và chọn trích đoạn nguyên văn làm `evidence`.
6. Code đối chiếu chunk_id và từng trích đoạn với context, rồi gắn tên văn bản,
   Điều, Khoản/Điểm nếu có, nguồn từ metadata. Không cho LLM viết citation.

Kiểm tra code bảo đảm nguồn và nguyên văn của phần trích dẫn. Phần giải thích
`answer` do LLM viết và **chưa được kiểm chứng** (ví dụ có thể chứa con số không
có trong trích đoạn); đánh giá mức đủ/liên quan của căn cứ vẫn dựa vào LLM, chưa
thay thế Legal Validator về hiệu lực/xung đột pháp luật.
Không suy ra tên văn bản chính thức từ tên file; nếu `doc_name` hiện là số hiệu
hoặc tên file, citation sẽ giữ đúng giá trị metadata đó.

Thiếu context/citation hoặc đầu ra không hợp lệ thì trả:
“Không tìm thấy đủ thông tin trong dữ liệu để trả lời câu hỏi này.”
LLM báo thiếu căn cứ thì trả phần `answer` của LLM, không kèm citation.
Chitchat trả lời chào cố định. Tính toán do rule trong `rules/` thực hiện; trợ cấp
thôi việc/mất việc chỉ trả số tiền "nếu đủ điều kiện", chưa quyết định điều kiện hưởng.

Xem query, route, Top 20, Top 5, chunk đã gửi LLM, chunk bị loại vì thiếu
metadata, câu trả lời và citation:

```powershell
python -m rag.pipeline "Câu hỏi của bạn" --collection legal_chunks --json
```

Các filter `--domain`, `--doc-type`, `--year`, `--status` giống CLI retrieval.
`--domain` là filter chủ động do người dùng chọn.

Kiểm tra offline (không gửi dữ liệu, không tải model):

```powershell
python -m unittest discover -s tests -p test_rag.py -v
```

Adapter `llm/openai_compat.py` yêu cầu `response_format` kiểu `json_schema` (strict) qua `/chat/completions`.
