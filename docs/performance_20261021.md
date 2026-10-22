# Đo tốc độ và thử phương án tối ưu — 2026-10-21

## Phạm vi

Đo trên máy dự án, không thay đổi luồng phục vụ, prompt production, dữ liệu hay index.
Chỉ thêm `be/eval/bench_latency.py` và báo cáo này. Các can thiệp nằm trong tiến trình benchmark riêng.

Ca chính: “Thời gian thử việc tối đa theo luật là bao lâu và tiền lương thử việc được tính thế nào?”
Căn cứ kỳ vọng lấy từ dữ liệu hiện có: `VBPLHN2026`, Điều 25 và Điều 26; không phải đánh giá pháp lý độc lập.

Máy: Ryzen 7 PRO 5850U, khoảng 32 GB RAM; Python 3.14.6, torch 2.14.1+cpu, 8 luồng, không CUDA.
Một tiến trình eval hồi quy khác đang chạy nền. Không dừng hay sửa tiến trình đó.
Các thời gian dưới đây là quan sát đơn lẻ, có tải nền và có thể chịu nhiệt độ/nhịp CPU khác nhau;
không dùng làm P50/P95 hoặc cam kết tốc độ chung. Chưa đo hiệu năng trên nhiều người dùng.

## 1. Luồng hiện tại: 378,693 giây

| Thành phần | Tổng thời gian (giây) |
|---|---:|
| Embedding, gồm nạp vector ví dụ router lần đầu | 19,9863 |
| Qdrant, hai truy vấn | 0,1041 |
| Reranker, hai lượt | 343,8695 |
| LLM, năm lượt trong câu chính | 14,5949 |
| Toàn bộ câu chính | 378,693 |

Reranker chiếm khoảng 90,8% thời gian. Qdrant không phải nút thắt trong ca này.
Thời gian khởi tạo model 68,702 giây được ghi riêng, không nằm trong 378,693 giây.
42 câu ví dụ router được embedding một lần trong mỗi tiến trình; chi phí này không lặp lại ở mọi câu hỏi.

Agent tách hai ý và chạy hai lookup tuần tự. Ý thời gian được trả lời; ý tiền lương bị chặn.
Nguyên nhân đã tái hiện: LLM tự thêm ví dụ “10 triệu” và “8,5 triệu”, dù người dùng không đưa mức lương.
Validator phát hiện hai số không có căn cứ. Đây không phải thiếu Điều 26 trong retrieval.
Khi ghép, phần tiền lương bị loại nhưng trạng thái cuối vẫn `answered`, có thông báo thiếu một phần.

## 2. So reranker trên cùng Top 20 của câu hỏi gộp

Không gọi LLM trong phép đo này. Giữ model FP32, 8 luồng CPU và cùng candidate đầu vào.
Thời gian không bao gồm embedding, Qdrant, nạp model hoặc warmup một cặp ngắn.

| Cấu hình | Giây | Top 5 so với hiện tại | Có cả Điều 25/26 |
|---|---:|---|---|
| Thư viện hiện tại: Top 20, 512 token, batch 128 | 168,308 | Mốc | Có |
| Tính trực tiếp: Top 20, 512 token, batch 20 | 79,979 | Cùng thứ tự 5/5 | Có |
| Tính trực tiếp: Top 10, 512 token, batch 10 | 31,640 | Cùng thứ tự 5/5 | Có |
| Tính trực tiếp: Top 20, 256 token, batch 20 | 44,245 | Cùng tập 5, đổi thứ tự | Có |

Implementation đang cài của FlagEmbedding thực hiện forward để dò batch size, rồi forward lại để lấy điểm.
Với 20 candidate nằm trong một batch, đã đo được hai forward `[20, 20]` mất 83,30 và 84,73 giây.
Đường tính trực tiếp bỏ lượt dò, chỉ forward một lần; dùng cùng tokenizer/model và giữ thứ tự đầu vào/đầu ra.
Chênh điểm tối đa ở cấu hình Top 20/512 chỉ khoảng 3,45e-8, không đổi thứ hạng trong ca này.

Giảm Top K hoặc độ dài có thể bỏ sót căn cứ ở câu khác. Kết quả này chưa đủ để đổi mặc định toàn dự án.
Không cắt nội dung chunk gốc hoặc context dành cho LLM trong các phép thử.

## 3. Thử câu trả lời gộp: 65,743 giây

Chỉ thử trên câu hỏi quy định chung đã xác định ở trên:

1. Một lookup cho cả câu, thay vì hai lookup tuần tự; không gọi planner hoặc tool selector.
2. Giữ Top 20, 512 token và FP32; dùng đường tính trực tiếp, batch 4.
3. Bổ sung lời nhắc trong bộ nhớ của tiến trình benchmark: không tự đặt mức lương, ví dụ số hoặc tự tính tiền.

| Thành phần | Giây |
|---|---:|
| Embedding, gồm khởi tạo vector ví dụ router | 7,5669 |
| Qdrant | 0,0372 |
| Reranker | 52,0268 |
| LLM sinh câu trả lời | 6,0799 |
| Toàn bộ câu chính | 65,743 |

Kết quả: `answered`, `validation.ok=true`; có citation hợp lệ cho Điều 25, 26 và 24.
Câu trả lời có cả phần thời gian và phần lương, không thêm ví dụ mức lương tự đặt.
Thời gian nạp model riêng: 71,488 giây. Giảm quan sát khoảng 82,6% so với lượt luồng cũ.
Đây là thử nghiệm phối hợp ba thay đổi, không phải A/B cô lập từng thay đổi trong toàn bộ hệ thống.
Đường thử dùng validator RAG hiện có; chưa phải phiên bản agent production đã chỉnh sửa.

Hai lượt online đều chạy fingerprint: 6/6 ca khớp; `served_models=["gpt-5.6-sol"]` do endpoint tự báo.
Thông tin này không chứng minh được model thực phía sau proxy.
Câu chính: luồng cũ 16.227 token vào / 1.132 ra; phương án gộp 4.014 vào / 561 ra.
Tổng cả hai phép thử online và fingerprint: 20 lượt gọi, 75.747 token vào / 4.726 ra.
Không quy đổi tiền vì chưa có giá tính phí của endpoint trung gian.

## 4. Thứ tự triển khai đề nghị

1. Tối ưu adapter reranker trước: tránh bỏ phí forward dò batch, giữ Top 20/512/FP32 làm mốc an toàn.
   Không sửa trực tiếp package trong `venv`; cần đối chiếu điểm/thứ hạng trên bộ câu rộng hơn và giữ xử lý thiếu bộ nhớ.
2. Thêm đường tra cứu gộp cho nhiều ý cùng chủ đề khi context hỗ trợ đủ từng ý. Không bỏ tool selector chỉ vì
   router trả `legal_question`; phải giữ nhánh rule cho câu yêu cầu tính trên dữ kiện cá nhân và nhánh hỏi lại.
3. Cấm ví dụ số tự đặt trong câu hỏi quy định chung. Giữ validator chặn số không nguồn;
   bổ sung test hồi quy cho ca thử việc và các câu follow-up, không nới validator để cho ví dụ lọt qua.
4. Sau khi có mốc chất lượng, mới thử Top 10/256 token rộng hơn. Đo lại lúc CPU rảnh, lặp nhiều lượt,
   ghi P50/P95, độ phủ căn cứ từng ý và tỷ lệ bị validator chặn. Không mặc định mọi câu đều đạt 65,7 giây.
5. Khởi tạo model/router trước khi nhận câu đầu để chuyển chi phí cold start sang khởi động dịch vụ.
   Sau tối ưu CPU mới cân nhắc phần cứng. Chưa có bằng chứng cần thay Qdrant hoặc đổi LLM cho ca này.

## 5. Kiểm tra và tái chạy

- `python -m py_compile eval/bench_latency.py`: đạt sau các lần sửa.
- `python -m unittest discover -s tests -p "test_*.py"`: 130/130 đạt.
  Có ResourceWarning sẵn trong `test_forms.py` về file fixture chưa đóng.
- Chạy `--help` thành công; cả ba phép đo hoàn tất, file Python mới dưới 300 dòng.

Trong `be/`, dùng Python của `venv` ở gốc repo, chọn tên output mới:

```powershell
..\venv\Scripts\python.exe -X utf8 -u -m eval.bench_latency trace --out eval/results/my_trace.json
..\venv\Scripts\python.exe -X utf8 -u -m eval.bench_latency sweep --case-ids probation_combined --out eval/results/my_sweep.json
..\venv\Scripts\python.exe -X utf8 -u -m eval.bench_latency trace --merged --out eval/results/my_merged.json
```

`trace` gọi endpoint LLM trong `be/.env`; `sweep` không gọi LLM, chỉ đọc Qdrant và chạy model cục bộ.
Model phải có sẵn trong cache; script đặt chế độ Hugging Face offline, không tự tải model.
Output đã tồn tại sẽ bị từ chối. Report đang chạy được cập nhật dần; không dùng report thiếu `completed=true` làm số cuối.
Raw JSON được giữ tại `be/eval/results/latency_20261021_{trace,sweep,merged}.json`, được Git ignore theo quy tắc sẵn có.
