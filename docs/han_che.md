# Khả năng và hạn chế còn tồn đọng

Rà soát ngày 23/10/2026, trên mã hiện có trong thư mục làm việc (gồm Pha 8 biểu mẫu chưa commit). Mỗi mục ghi **làm
được gì**, **không làm được gì** và **bằng chứng** (số đo, ca lỗi, file). Số đo lấy từ lượt đánh giá đã lưu, không chọn
lượt đẹp; mỗi bộ chỉ chạy 1 lần nên chênh 1–2 câu giữa các lượt là dao động bình thường.

> Hệ thống **chỉ mang tính tham khảo**, không thay thế tư vấn pháp lý. Rule và dữ liệu chưa được chuyên gia pháp lý
> xác nhận.

## Tóm tắt

| Mảng | Làm được | Hạn chế chính |
|---|---|---|
| Dữ liệu luật | 6 lĩnh vực, ~154 văn bản, 13.196 đoạn | Ngoài 6 lĩnh vực thì không trả lời; không theo dõi sửa đổi/hết hiệu lực |
| Agent điều phối | Phân loại, tách ý, chọn tool, hỏi lại rồi chạy tiếp | Mỗi câu chỉ 1 tool; tối đa 3 lượt tra; không phải multi-agent |
| Tool tính toán | 6 phép tính lao động/dân sự bằng code | Nhiều ca "chưa hỗ trợ"; bảo hiểm luôn từ chối; chỉ lao động và dân sự |
| Tra cứu (RAG) | Top 20 → rerank Top 5, trích nguyên văn | Chậm (1,5–3 phút/câu); chỉ tìm theo nghĩa, đôi khi trích sai Điều |
| Validator | Chặn số, tên văn bản, Điều/Khoản không có căn cứ | Không hiểu nghĩa; chặn cả câu trả lời thay vì chỉ câu sai |
| Biểu mẫu | 165 mẫu (gồm 1 mẫu chính thức + 9 mẫu tham khảo bổ sung 24/10), 71 mẫu có Word gốc, trợ lý mẫu liệt kê thông tin cần chuẩn bị | Không điền/soạn; mẫu tham khảo không bắt buộc; tắt mặc định |
| Vận hành | Giao diện web, SSE, model dự phòng | 1 người dùng; không lưu server; câu hỏi gửi tới LLM bên ngoài |

## 1. Phạm vi dữ liệu luật

Danh sách đầy đủ: [van_ban_ho_tro.md](van_ban_ho_tro.md).

| Lĩnh vực | Văn bản / đoạn | Văn bản chính |
|---|---|---|
| Lao động | 18 / 2.058 | Bộ luật Lao động 2019 (VBHN 2026), NĐ 145/2020… |
| Dân sự | 9 / 1.535 | Bộ luật Dân sự 2015 |
| Hình sự | 32 / 1.775 | Bộ luật Hình sự (VBHN), nghị quyết HĐTP, công văn TANDTC |
| Tố tụng dân sự | 12 / 1.298 | Bộ luật Tố tụng dân sự (VBHN) |
| Tố tụng hình sự | 28 / 2.033 | Bộ luật Tố tụng hình sự (VBHN) |
| Hàng hải | 55 / 4.497 | Bộ luật Hàng hải (VBHN) |

Hạn chế:
- **Không có lĩnh vực khác**: hành chính, thuế, doanh nghiệp, đất đai, hôn nhân và gia đình, Luật BHXH/BHYT/BHTN…
  Câu hỏi thuộc các lĩnh vực này nhận "chưa tìm thấy căn cứ" (mất ~4 phút vì tra 2 lần).
- **Trợ cấp thất nghiệp**: dữ liệu luật **không có Luật Việc làm** và nghị định hướng dẫn bảo hiểm thất nghiệp (Nghị định
  374/2025 chỉ có trong dữ liệu biểu mẫu). Hệ thống tìm được **mẫu** đề nghị hưởng trợ cấp thất nghiệp (374/2025 Mẫu 10)
  nhưng **không trả lời được** điều kiện hưởng, thời hạn nộp, thành phần hồ sơ, nơi nộp. Tool "trợ cấp mất việc làm"
  (BLLĐ Điều 47, công ty trả) khác trợ cấp thất nghiệp (quỹ BHTN trả). Hướng xử lý: bổ sung văn bản vào `DATA/` rồi
  index thêm (mục 9).
- **Hiệu lực**: mọi đoạn mang `status = in_force` theo xác nhận của chủ dự án. Chưa có metadata quan hệ sửa đổi/thay thế,
  nên hệ thống **không phát hiện** văn bản hết hiệu lực hay mâu thuẫn giữa các văn bản. Ngày hiệu lực nhiều văn bản để
  trống và chưa đối chiếu nguồn chính thức.
- **Tên văn bản**: chỉ 3 văn bản có tên chính thức (`be/config/official_doc_names.json`); còn lại hiện mã file, ví dụ
  `135_VBHN-VPQH_672275`.
- **Đoạn không có Điều**: 571 đoạn không xác định được Điều nên không được dùng làm trích dẫn (nhiều nhất ở hàng hải).
- **Trùng/đếm hai lần**: Pháp lệnh 05/2024, Nghị quyết 01/2025, 05/2018 nằm ở cả hai lĩnh vực tố tụng; có một file trùng
  `01_2025_TTLT-…_666453 (1)`. README đếm 155 văn bản theo file, danh sách này đếm ~154 theo tên văn bản.

## 2. Agent điều phối (LangGraph)

Luồng: `rewrite → route → (chitchat | form_lookup | split) → tool → [ask_user] → plan → execute* → check → synthesize →
final_check`. Sơ đồ: [graph.md](graph.md).

Làm được:
- **route** (embedding, không gọi LLM): chào hỏi / câu hỏi luật / câu hỏi biểu mẫu / hỏi Điều không tồn tại.
- **split**: code phát hiện câu nhiều vế, chỉ khi đó mới gọi LLM tách ý.
- **tool**: LLM chọn tool và chép nguyên văn dữ kiện; code kiểm dữ kiện có thật trong lời người dùng rồi tính.
- **ask_user**: thiếu dữ kiện thì dừng, hiện form hỏi lại, chạy tiếp đúng chỗ (cùng `thread_id`).
- **check**: chưa có căn cứ nào thì tra lại 1 lần với cả câu.
- **synthesize / final_check**: code ghép kết quả, validator kiểm lần cuối.

Hạn chế:
- **Mỗi câu hỏi chỉ 1 kết quả tool**: ý đầu tiên có tool nhận; các ý sau đi tra cứu (ghi `shortcut` trong
  `agent/nodes.py`). Câu "tính trợ cấp thôi việc và tính lãi chậm trả" chỉ tính được một phần.
- **Tối đa 3 lượt tra + 1 bước tool** mỗi câu (`MAX_RETRIEVE = 3`); trần 30 bước đồ thị và 900 giây (`AGENT_TIMEOUT_S`).
  Quá hạn thì trả phần đã có kèm thông báo thiếu.
- **Tách ý dựa vào từ nối**: câu nhiều ý viết không có "và/ngoài ra/?" có thể không được tách (ca V09).
- **Phân loại theo câu ví dụ**: ngưỡng tin cậy 0,75; dưới ngưỡng mặc định coi là câu hỏi luật.
- **Không phải multi-agent**: các node là bước của một đồ thị, không phải agent LLM tự chủ; LLM không tự quyết toàn bộ
  luồng (chủ ý, để mọi phép tính và căn cứ kiểm tra được).
- **Các lượt tra chạy lần lượt**, không song song: câu 2 ý mất gấp đôi thời gian.
- **Câu đang chờ hỏi lại mất khi khởi động lại backend** (checkpoint trong bộ nhớ, chưa có MongoDB).

## 3. Tool tính toán (rule bằng code)

| Tool | Căn cứ | Tính được | Từ chối ("chưa hỗ trợ") |
|---|---|---|---|
| Làm thêm giờ | BLLĐ Điều 98 | Ngày thường 150%, nghỉ hằng tuần 200%, lễ/Tết 300% | Làm thêm ban đêm |
| Nghỉ hằng năm | BLLĐ Điều 113, 114 | 12/14/16 ngày, theo tỷ lệ tháng, cộng thâm niên | Chưa đủ 12 tháng **và** thâm niên ≥ 5 năm |
| Trợ cấp thôi việc | BLLĐ Điều 46 | ½ tháng lương × số năm tính trợ cấp | — |
| Trợ cấp mất việc làm | BLLĐ Điều 47 | 1 tháng lương × số năm, tối thiểu 2 tháng | — (không tự kết luận đủ điều kiện) |
| Lãi chậm trả | BLDS Điều 357, 468 | Lãi đơn, năm 365 ngày, mặc định 10%/năm | Vay có lãi; lãi suất vượt trần 20%/năm |
| Đặt cọc | BLDS Điều 328 | Trả lại cọc / mất cọc / trả gấp đôi | Hai bên có thỏa thuận riêng |
| Bảo hiểm | BLLĐ Điều 168 | **Luôn từ chối** | Dữ liệu không có bảng tỷ lệ đóng |

Hạn chế:
- **Chỉ lao động và dân sự**; hình sự, tố tụng, hàng hải không có tool (không tính án phí, thời hạn kháng cáo, tạm giam…).
- **Rule chưa được chuyên gia duyệt**; 7 mục chờ duyệt trong [approvals.md](approvals.md).
- **Trợ cấp mất việc làm** không xác định người lao động có đủ điều kiện hay không, chỉ tính "nếu đủ điều kiện".
- **Trích dữ kiện dao động**: cùng câu, LLM có lúc trích thiếu nên hệ thống hỏi lại thay vì tính (C02, C03 hỏi lại; W13
  có lượt thiếu `termination_reason`).
- **Bộ chọn tool trượt cách nói khác**: "nghỉ phép năm" từng không được nhận (V05).
- Tool chỉ tính số; **không tư vấn** hướng xử lý tranh chấp.

## 4. Tra cứu luật (RAG)

Làm được: BGE-M3 tìm 20 đoạn trong Qdrant → reranker `bge-reranker-v2-m3` chọn 5 → LLM trả lời chỉ từ 5 đoạn đó, trích
nguyên văn kèm tên văn bản, Điều/Khoản.

Hạn chế:
- **Chậm**: reranker chạy CPU chiếm ~90% thời gian; mỗi lượt tra 80–170 giây ([performance_20261021.md](performance_20261021.md)).
- **Chỉ tìm theo nghĩa (dense)**, chưa có hybrid search, nên dễ lẫn số/Điều gần giống: F04 lấy "120 ngày" thay vì Điều 35
  "45 ngày"; FU13, H17 trích Điều khác; MS02, MS04 thiếu Điều mong đợi.
- **Trích không nguyên văn**: LLM đôi khi viết lại câu luật (FU08, FU14, H05) và đoạn đó bị loại.
- **LLM tự thêm số ví dụ** (ví dụ "lương 10 triệu") khiến validator chặn.
- Câu hỏi nối tiếp phụ thuộc bước viết lại; citation đúng ở bộ câu nối tiếp chỉ 8/14 (bản final).

## 5. Validator

Làm được: kiểm con số, tên văn bản, số Điều/Khoản, chữ trích phải có trong đoạn được trích; câu hỏi về Điều không tồn
tại thì báo ngay; biểu mẫu chỉ được trích nguyên văn từ chính mẫu đó. Chặn nhầm 0 ở cả 8 bộ đo cuối.

Hạn chế:
- **Không hiểu nghĩa**: suy luận sai từ con số đúng vẫn có thể lọt.
- **Chặn cả câu trả lời** khi có một con số sai, thay vì chỉ bỏ câu đó → người dùng nhận "chưa đủ căn cứ" (F03, F04, W06,
  W09, FU04/05/10).
- Kiểm trên toàn văn đoạn, không trên câu trích, nên con số nằm ở phần đoạn không được trích vẫn qua (F03 bản final).
- Không kiểm xung đột giữa các văn bản hay hiệu lực theo thời điểm.

## 6. Biểu mẫu

Danh sách mẫu: [bieu_mau_ho_tro.md](bieu_mau_ho_tro.md). Thiết kế: [form_map.md](form_map.md); Pha 8:
[phase8_results.md](phase8_results.md); khôi phục: [rollback_forms.md](rollback_forms.md).

Làm được (khi `FORMS_ENABLED=1`):
- Tra **165 mẫu** (155 mẫu kèm 15 văn bản + 10 mẫu bổ sung 24/10) theo số mẫu, tên hoặc nhu cầu; số mẫu trùng giữa nhiều
  văn bản thì liệt kê để chọn.
- **Trợ lý mẫu** (24/10, `be/forms/guide.py`): mẫu khớp rõ thì mở luôn, kèm "Gửi tới", danh sách thông tin cần chuẩn bị (đọc
  từ các ô "Nhãn: ......" hoặc mục đánh số), ghi chú của mẫu, mẫu liên quan; câu nhờ soạn hộ bị từ chối nhưng vẫn kèm mẫu.
- Checklist các mục cần điền; hướng dẫn chính thức của từng ô **trích nguyên văn**; nói rõ ô không có hướng dẫn.
- Pha 8: xem toàn văn, sao chép, **tải Word gốc** (71 mẫu có DOCX đã kiểm SHA256: 62 + 9 bổ sung).
- Câu trả lời dựng bằng code, không gọi LLM (dưới 1 giây khi có số mẫu hoặc tên mẫu).

**Mẫu bổ sung 24/10** (`DATA/legal_forms/extra/sources.json`, chủ dự án cho phép thu thập):
- **Chính thức (1):** Đơn khởi kiện, Mẫu số 23-DS (Nghị quyết 01/2017/NQ-HĐTP), lấy từ PDF trên trang Tòa án; chỉ có bản
  text (không có Word).
- **Tham khảo của bên thứ ba (9, LuatVietnam):** đơn xin nghỉ việc, thông báo chấm dứt HĐLĐ, thỏa thuận chấm dứt HĐLĐ,
  biên bản thanh lý HĐLĐ, HĐLĐ xác định / không xác định thời hạn, đơn xin nghỉ phép, đơn xin nghỉ không lương, đơn khiếu
  nại. Đây là các nhu cầu **pháp luật không ban hành mẫu**; câu trả lời và bản đọc luôn ghi "Mẫu tham khảo của bên thứ ba,
  không phải mẫu do cơ quan nhà nước ban hành; pháp luật không bắt buộc dùng mẫu này".
- Nghị định 24/2018/NĐ-CP (khiếu nại về lao động) **không có mẫu đơn** — chỉ quy định nội dung đơn (Điều 6); nghị định này
  cũng chưa có trong dữ liệu luật.

Hạn chế:
- **Không điền, không soạn văn bản** ("điền giúp/soạn giúp" bị từ chối). Phần điền thử ở Pha 8 đã gỡ ngày 23/10/2026
  ([phase8_filling.md](phase8_filling.md)). Gói dữ liệu cũng ghi `generation_ready=false`.
- **Phạm vi:** lao động, việc làm, BHXH/BHYT, cộng đơn khởi kiện. **Chưa có:** hợp đồng thuê/mua bán/vay, đơn yêu cầu
  bồi thường, đơn yêu cầu hòa giải tranh chấp lao động (không tìm được nguồn dùng được: Thư Viện Pháp Luật chặn truy cập
  tự động — HTTP 403 — và không bị vượt qua; LuatVietnam không có), hợp đồng lao động thử việc riêng, các mẫu tố tụng khác.
- **Mẫu tham khảo của bên thứ ba** chưa được đối chiếu pháp lý; có mẫu đăng từ 2019–2022 (ví dụ đơn khiếu nại ghi "Số
  CMND"), có thể dùng thuật ngữ cũ. Tình trạng hiệu lực của mọi mẫu: `PENDING_REVIEW`.
- `.doc` của LuatVietnam được Microsoft Word 16 chuyển sang `.docx` (tắt macro) để hiển thị; file gốc giữ trong
  `DATA/legal_forms/extra/original/`. Trang HTML đầy đủ của bên thứ ba chỉ dùng để tìm link, không đưa lên Git.
- **Danh sách ô của trợ lý mẫu** là các nhãn đứng trước chỗ trống, lấy nguyên văn: có lẫn câu văn hoặc dấu "(n)" ở một số
  mẫu; mẫu không có chấm để điền và không có mục đánh số thì danh sách ngắn hoặc trống.
- **131 đoạn phụ lục không được index**; hỏi về phụ lục thì báo chưa hỗ trợ.
- **Ghép ô–hướng dẫn**: 60% ô ghép chắc chắn, 36% mơ hồ (chỉ hiện ở ghi chú chung), 4% không có hướng dẫn. Kiểm tay 22/22
  cặp đúng.
- **Tên mẫu**: sửa 24/10 (65 tên trong index, 17 trong catalog Word); còn 1 mẫu chưa đọc được tên (145/2020 Mẫu 07/PLIII).
- **Mẫu không có Word** chỉ xem dạng văn bản phẳng: bảng bị nối bằng `|`, mất định dạng; vài mẫu bị cắt mảnh.
- **Nhận diện câu hỏi về mẫu bằng từ khóa**: "mẫu số", "mẫu đơn", "mẫu đề nghị", "làm/viết đơn", "đơn đề nghị", "tờ khai",
  "xem/tải mẫu…". Cách nói khác có thể đi sang tra luật. Câu hỏi vừa hỏi mẫu vừa hỏi thủ tục chỉ nhận phần mẫu.
- **Tìm theo nhu cầu đôi khi trượt**: tìm theo nghĩa cộng khớp từ đặc trưng trong tên mẫu (thêm 23/10); ngưỡng rerank 0,3
  đặt trên ít câu. HF02 (held-out) trượt ở bản đo 21/10 và đạt sau lần sửa 23/10; nhưng lần sửa được chỉnh sau khi đã
  xem HF02, nên HF02 không còn là held-out độc lập.
- **Bộ đo biểu mẫu** (24/10): bộ chấm nhận kiểu trả lời Pha 8, thêm bộ dev `golden_forms_phase8.json`; cả 3 bộ đạt hết
  (`docs/phase8_results.md`). HF02 và HF06 đã bị xem trước khi sửa nên không còn là held-out độc lập; cần bộ held-out mới
  nếu muốn đo khách quan.
- **Công tắc `FORMS_ENABLED` mặc định trong code vẫn 0** (bật qua `be/.env`): GF06/HF02 nay đã đạt, việc bật mặc định chờ chủ
  dự án quyết. Hiệu lực của mẫu chưa kiểm tra pháp lý.

## 7. Chất lượng đo được (bản final, 2026-10-20)

| Chỉ số | Kết quả |
|---|---|
| Citation đúng — golden / follow-up / held-out v2 | 15/16 · 8/14 · 8/10 |
| Chọn tool đúng / tính đúng khi đủ dữ kiện (golden_tools) | 12/12 · 6/6 |
| Câu nhiều ý hoàn thành đúng | 8/10 (v2: 7/10) |
| Validator chặn nhầm | 0 ở cả 8 bộ |
| Biểu mẫu: đúng loại câu hỏi / câu luật bị bắt nhầm | 12/12 + 8/8 · 0/139 |

Chi tiết và ca trượt: [final_report_notes.md](final_report_notes.md). Danh sách câu test: [test_questions.md](test_questions.md).

## 8. Vận hành và hạ tầng

- **Độ trễ**: tra cứu 1,5–3 phút; câu nhiều ý hoặc ngoài dữ liệu 3–4 phút; tính toán 5–20 giây; câu đầu sau khi bật
  server thêm ~30 giây nạp model.
- **Chỉ một người dùng thử nghiệm**; chưa đo tải đồng thời. Cần ~8 GB RAM, chạy CPU.
- **Không lưu trữ phía server**: lịch sử chỉ ở trình duyệt (`localStorage`).
- **Quyền riêng tư**: câu hỏi được gửi tới endpoint LLM bên ngoài; không nhập thông tin cá nhân.
- **Rerank GPU qua Kaggle** (tùy chọn, `RERANK_URL`, D39): câu hỏi và đoạn luật đi qua Cloudflare tới Kaggle; URL đổi
  mỗi lần chạy notebook, phiên Kaggle có giới hạn → chỉ hợp demo; Kaggle lỗi thì chấm lại bằng CPU (chậm như cũ). Mới
  so CPU/GPU trên 2 câu.
- **Model sau endpoint trung gian có thể đổi**; mỗi lượt đo ghi `served_models` nhưng không chứng minh được model thật.
- **Token trả trước có thể hết**; Groq `gpt-oss-20b` chỉ là dự phòng và **chưa được đo** trên bộ đánh giá.
- `DATA/word/` và catalog Pha 8 chưa được Git theo dõi: cần đóng gói kèm khi chuyển máy.

## 9. Hướng khắc phục đã xác định

Theo thứ tự ưu tiên (chi tiết: [future_work.md](future_work.md)):
1. Reranker gọi trực tiếp, bỏ lượt chạy thừa: nhanh ~2 lần, kết quả giống hệt (đã đo).
2. Bỏ tra lại khi chắc chắn không có; nạp model sẵn khi khởi động; thêm từ đồng nghĩa cho bộ chọn tool.
3. Trích nguyên văn bằng code; validator chỉ bỏ câu sai thay vì cả câu trả lời.
4. Hybrid search (dense + sparse của BGE-M3), đo trước ở tầng tìm kiếm.
5. Nhiều tool mỗi câu; MongoDB lưu hội thoại; bổ sung nguồn mẫu (khiếu nại, tố tụng, bồi thường); chuyên gia duyệt rule.
6. **Bổ sung dữ liệu luật về việc làm và bảo hiểm thất nghiệp** (Luật Việc làm, nghị định hướng dẫn BHTN, Luật BHXH):
   thêm văn bản vào `DATA/`, sao lưu và so checksum `legal_chunks` trước/sau, index thêm, đo lại các bộ cũ. Cần chủ dự án
   cung cấp văn bản và duyệt trước.
