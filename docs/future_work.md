# Việc hoãn (future work)

Lý do chung: các kết luận pháp lý mới được một trợ lý AI đối chiếu sơ bộ với nguồn thứ cấp, **chưa có chuyên gia pháp lý
xác nhận**, và đồ án có hạn nộp. Trích dẫn đầy đủ: `docs/phase2b_backlog.md`; quyết định: `docs/decisions.md` (D18).
Hiện trạng chung: các ca dưới đây được tool **chặn** ("chưa hỗ trợ" kèm căn cứ) hoặc chỉ trả kết quả có điều kiện.

| Mục | Trích nguyên văn (từ `be/ingestion_output.json`) | Ví dụ số | Lý do hoãn | Điều kiện để làm |
|---|---|---|---|---|
| B1. Tăng ca ban đêm (NĐ 145 Điều 57) + câu hỏi "có tăng ca ban ngày trước đó không" (chỉ ngày thường) | Điều 57 K1 điểm b1: "ít nhất bằng 100% … đối với trường hợp người lao động không làm thêm giờ vào ban ngày của ngày đó …; ít nhất bằng 150% … đối với trường hợp người lao động có làm thêm giờ vào ban ngày của ngày đó" | Lương giờ 100.000 đ × 2 giờ: hệ số 2,0 / 2,1 / 2,7 / 3,9 → 400 / 420 / 540 / 780 nghìn đ | Cần chuyên gia; hạn nộp | Chuyên gia xác nhận công thức M + 0,3 + 0,2 × D |
| B2. Phép năm chưa đủ 12 tháng (NĐ 145 Điều 66 K1), quy tắc tháng chưa đủ (K2), làm tròn | K1: "lấy số ngày nghỉ hằng năm cộng với số ngày được nghỉ tăng thêm theo thâm niên (nếu có), chia cho 12 tháng, nhân với số tháng làm việc thực tế trong năm"; K2: "chiếm tỷ lệ từ 50% số ngày làm việc bình thường trong tháng … thì tháng đó được tính là 01 tháng làm việc" | 6 tháng, thâm niên 5 năm: 6,5 ngày (code cũ 7); 6 tháng, 10 năm: 7 (code cũ 8) | Chưa chắc áp dụng cho người thâm niên dài nghỉ không lương (H20) | Chuyên gia xác nhận; quyết định làm tròn (tạm: để số thập phân) |
| B3. Lãi khi chậm trả khoản vay có lãi (BLDS Điều 466 K5) + "trừ trường hợp có thỏa thuận khác" như đặt cọc | K5 b: "Lãi trên nợ gốc quá hạn chưa trả bằng 150% lãi suất vay theo hợp đồng tương ứng với thời gian chậm trả, trừ trường hợp có thỏa thuận khác." | 100.000.000 đ, lãi 12%/năm, quá hạn 30 ngày: 100.000.000 × 18% × 30 / 365 = 1.479.452,05 đ | Phần (a) dễ tranh luận; chỉ áp dụng vay không phải hợp đồng tín dụng (NQ 01/2019/NQ-HĐTP Điều 2 K2) | Chuyên gia xác nhận phần (b); phần (a) bỏ hoặc có hướng dẫn |
| B4. Bảng tỷ lệ đóng bảo hiểm | BLLĐ Điều 168 K1: "Người sử dụng lao động, người lao động phải tham gia bảo hiểm xã hội bắt buộc, bảo hiểm y tế, bảo hiểm thất nghiệp" (không có tỷ lệ) | Chưa lập được | Dữ liệu không có văn bản quy định tỷ lệ | Bổ sung vào `DATA/`: luật về bảo hiểm xã hội, bảo hiểm y tế, bảo hiểm thất nghiệp (và văn bản hướng dẫn) bản còn hiệu lực — số hiệu do chủ dự án chọn, không điền từ trí nhớ |
| B5. Rule xác định điều kiện hưởng trợ cấp (Điều 34 → Điều 46/47) | Điều 40 K1: "Không được trợ cấp thôi việc."; Điều 41 K2: "người sử dụng lao động phải trả trợ cấp thôi việc theo quy định tại Điều 46"; Điều 46 K2: "trừ đi thời gian … đã được người sử dụng lao động chi trả trợ cấp thôi việc, trợ cấp mất việc làm" | 72 tháng, BHTN 24, lương 15.000.000 đ, lý do K1: 30.000.000 đ; lý do K8 (sa thải): 0 đ | "Đủ điều kiện lương hưu" là kết luận pháp lý ngoài dữ liệu; K9/K10 phụ thuộc chấm dứt đúng hay trái luật | Chuyên gia xác nhận bảng ánh xạ và cách hỏi dữ kiện thực tế (không hỏi kết luận) |
| B6. Trần lãi suất thành bảng cấu hình có ngày hiệu lực | BLDS Điều 468 K1: "Căn cứ tình hình thực tế và theo đề xuất của Chính phủ, Ủy ban thường vụ Quốc hội quyết định điều chỉnh mức lãi suất nói trên" | 20%/năm → mức không thỏa thuận 10%/năm | Dữ liệu chỉ có một mức | Khi có văn bản điều chỉnh mức trần |
| B7. Nhập lương 6 tháng để code tự tính bình quân | BLLĐ Điều 46 K3: "tiền lương bình quân của 06 tháng liền kề theo hợp đồng lao động"; Điều 90 K1: "bao gồm mức lương theo công việc hoặc chức danh, phụ cấp lương và các khoản bổ sung khác" | 14, 14, 15, 15, 16, 16 triệu → 15.000.000 đ | Hạn nộp; nhiều hợp đồng kế tiếp (NĐ 145 Điều 8 K5 b) chưa hỗ trợ | Duyệt cách hỏi 6 con số |
| Suy luận `worked_months` khi thâm niên ≥ 1 năm (liên quan H12) | BLLĐ Điều 113 K1: "Người lao động làm việc đủ 12 tháng cho một người sử dụng lao động thì được nghỉ hằng năm" | Thâm niên 3 năm, bình thường: 12 ngày (hiện tool hỏi lại số tháng) | Cần chắc người dùng không nghỉ không lương/ốm dài trong năm | Chuyên gia xác nhận; thêm câu hỏi xác nhận "năm nay làm đủ 12 tháng?" |

## Validator (Pha 3) — chưa làm
- Kiểm tra xung đột giữa các đoạn luật: dữ liệu chỉ có `status` (toàn bộ 13.196 đoạn là `in_force`), `effective_date`,
  `related_documents`; không có trường quan hệ sửa đổi/thay thế → chưa đủ để phát hiện xung đột. Điều kiện: bổ sung
  metadata quan hệ văn bản khi ingest.
- ~~Bộ held-out validator mới~~: đã có `golden_heldout_validator_v2.json` (Phần C).
- MS04 (`golden_multistep`, phân tích D25 d): lượt tra đầu bị chặn vì "120" (ngày báo trước). Trong dữ liệu, 120 chỉ
  có ở Nghị định 145/2020 Điều 7 (ngành nghề đặc thù); Điều 35 BLLĐ chỉ có 45/30/03 ngày. Model đưa con số từ đoạn
  không được trích → chặn **đúng**, khác nguyên nhân với (b); nhưng cả phần mất nên thiếu Điều 35. Hướng sửa sau, cần
  duyệt: (1) bỏ riêng câu chứa con số không nguồn thay vì bỏ cả phần (chỉ khi câu còn lại vẫn đúng nghĩa); (2) prompt
  yêu cầu trích mọi đoạn có con số được nêu. Ghi thêm truy vấn con và trích dẫn của từng phần vào trace để phân tích
  không cần chạy lại (bản ghi hiện chỉ có trạng thái từng phần).

## Các pha đã hoãn khác (kế hoạch `docs/agent_plan.md`)
- Pha 3 (Legal Validator): chưa làm; module `be/rag/doc_names.py` đã sẵn cho kiểm tra tên văn bản.
- Pha 5 (MongoDB cho hội thoại/metadata): hoãn — không có người dùng thật, hạn nộp.
- Pha 6 (mở rộng tool/lĩnh vực): hoãn — mỗi rule mới phải đề xuất công thức + căn cứ và được duyệt trước.

## Sau đồ án (D31, 2026-10-20)

### Phần đã bỏ
- **Phần D — MongoDB:** lưu hội thoại phía server và checkpoint bền vững (`langgraph-checkpoint` dạng DB) để câu đang chờ
  hỏi lại không mất khi khởi động lại server; danh sách hội thoại (E4).
- ~~**Phần I — biểu mẫu (Pha 3b):**~~ **đã làm** (21/10, tag `phase8-ok`; mở rộng Pha 8, `phase8-done`). collection riêng cho `DATA/legal_forms`, locator `form_no`, node tra biểu mẫu, mở rộng
  validator, `golden_forms.json` + held-out tạo trước khi chạy. Điều kiện bắt đầu: chủ dự án đặt `LÀM_PHẦN_I = CÓ` và
  duyệt bảng ánh xạ biểu mẫu (FORM-MAP); sao lưu index và checksum 13.196 điểm luật trước khi đụng tới index.
- **Phần F** (sửa rule, chờ mục `APPROVED`), **Phần G** (lĩnh vực mới).

### Tối ưu theo thứ tự ưu tiên (đã phát hiện, chưa làm)
1. **Độ trễ reranker** (~80/100 giây mỗi lần tra, CPU fp32, 20 đoạn × 512 token). Đo sơ bộ 17 câu: 256 token ~44 giây,
   chỉ Top 10 ~40 giây, giữ hạng gần như nguyên; GPU (ví dụ Kaggle) <1 giây nhưng gửi câu hỏi ra dịch vụ ngoài → cần
   duyệt. Đo đủ 32 câu bằng `bench_retrieval` trước khi đổi.
2. **Câu ngoài dữ liệu bị tra 2 lần** (~4 phút): bỏ `retrieve_again` khi lượt đầu không có đoạn nào vượt ngưỡng.
3. **Bộ chọn tool không ổn định** (Pha 2): "nghỉ phép năm" không nhận là `lao_dong.leave` (V05); D06 lúc từ chối lúc hỏi lại.
4. **Trích không nguyên văn** (`invalid_grounding`, nguyên nhân trượt nhiều nhất ở multistep/followup): nhắc chép
   nguyên văn chặt hơn hoặc thử lại một lần khi trích sai.
5. **Bỏ cả phần vì một con số sai** (MS04): bỏ riêng câu chứa con số không nguồn khi phần còn lại vẫn đúng nghĩa.
6. **Bộ nhận diện câu nhiều ý** (`needs_plan`) sót dạng hỏi "cần ai…" (V09).
7. **Truy xuất hybrid** dense + sparse BGE-M3 — **đang làm** (24/10, `retrieval/hybrid.py`, collection riêng, chờ đo).
   Tiếp theo (phương án B): **ColBERT/multi-vector làm tầng chấm lại** (hybrid Top 50 → ColBERT → Top 10 → cross-encoder),
   ~3,5–7 GB đĩa, ~5 giờ dựng; thử `AITeamVN/Vietnamese_Reranker`.
8. **Validator hiểu nghĩa**: LLM chấm từng ý (chỉ cảnh báo, không chặn) bổ sung cho kiểm tra chữ/số hiện có.
9. **Tên chính thức cho 148 văn bản** chưa có trong `be/config/official_doc_names.json` (chỉ có BLLĐ, BLDS, BLHS): câu trả
   lời đang hiện mã file (`56_2026_TT-BXD_713655`). Mỗi mục cần bằng chứng từ tiêu đề chính file `.docx` như D8 (ví dụ
   Thông tư 56: "Số: 56/2026/TT-BXD, Hà Nội, ngày 06 tháng 7 năm 2026", Bộ Xây dựng) và chưa đối chiếu nguồn chính thức.
10. ~~**Phần I bị chặn ở khóa trùng (2026-10-21):**~~ **đã xử lý** bằng quyết định A + B2 (D33). 14 đoạn "mục lục danh sách mẫu" mang nhãn như chính mẫu (Nghị định
    374/2025 Mẫu 05, 06, 07, 08, 09, 13, 25, 26, 27, 31, 35; Nghị định 146/2018 Mẫu 1, 4, 8) và Thông tư 11/2022 Mẫu 02 có
    2 nguồn cắt phần khác nhau. Cần chủ dự án chọn cách xử lý trước khi index (xem báo cáo ngày 2026-10-21).
11. **Biểu mẫu — diễn giải bằng ngôn ngữ đơn giản**, có validator chặn ý không có trong ghi chú gốc (Phần I chỉ trích
    nguyên văn, không để LLM viết lại hay diễn giải).
12. **Độ trễ reranker — gọi trực tiếp** bỏ lượt chạy dò cỡ lô của FlagEmbedding: 168 → 80 giây, cùng thứ hạng (đã đo,
    `performance_20261021.md`); ONNX int8 / DirectML trên GPU tích hợp: chưa đo, cần thêm thư viện.
13. **Câu "không đủ căn cứ" do code viết** khi không có trích dẫn nào (tránh thông báo "có con số không tìm thấy" khó hiểu).
14. **Hồi quy đầu-cuối với `QU_ENABLED=1`** (~500 nghìn token) trước khi bật mặc định; bộ held-out biểu mẫu mới (HF02, HF06
    đã bị xem).
15. **Biểu mẫu còn thiếu:** đơn yêu cầu hòa giải tranh chấp lao động, hợp đồng thử việc riêng, mẫu thuê/mua bán/vay; dùng
    metadata v1.1 (`DATA/legal_forms/v1.1`) để gom mẫu.
16. **Dữ liệu luật việc làm/BHTN/BHXH** (Luật Việc làm, nghị định BHTN, Luật BHXH, NĐ 24/2018) — cần chủ dự án cung cấp.
