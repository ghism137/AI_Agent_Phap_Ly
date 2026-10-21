# Ghi chú cho báo cáo đồ án (bản cuối, 2026-10-20)

Số liệu lấy từ file kết quả đã lưu (`be/eval/results/`, không commit); không chọn lượt đẹp. Quyết định: `docs/decisions.md`
(D1–D21), `docs/decisions_2.md` (D22–D31). Tiến độ: `docs/progress.md`. Việc chưa làm: `docs/future_work.md`.

## 1. Mục tiêu và phạm vi
- Trợ lý tra cứu pháp luật Việt Nam trên 13.196 đoạn luật (lao động, dân sự, hình sự, tố tụng, hàng hải; toàn bộ văn bản
  được chủ dự án xác nhận còn hiệu lực). Trả lời **có căn cứ trích nguyên văn**, không bịa citation.
- Phép tính pháp lý do **rule bằng code** (7 tool: làm thêm giờ, nghỉ hằng năm, bảo hiểm, trợ cấp thôi việc, trợ cấp mất
  việc làm, lãi chậm trả, đặt cọc); LLM chỉ chọn tool và trích dữ kiện nguyên văn từ lời người dùng.
- Agent LangGraph: tách câu nhiều ý, hỏi lại khi thiếu dữ kiện rồi chạy tiếp, giới hạn bước và thời gian.
- Ngoài phạm vi: tư vấn pháp lý thay luật sư; các ca rule "chưa hỗ trợ" (làm thêm ban đêm, vay có lãi, lãi vượt trần,
  cọc có thỏa thuận riêng, bảo hiểm chưa có bảng tỷ lệ duyệt, chia tỷ lệ phép theo thâm niên).

## 2. Kiến trúc
FastAPI (`be/api`) → agent LangGraph (`be/agent`) → [rule engine `be/rules` + `be/legal_tools`] / [Qdrant + BGE-M3 +
reranker `bge-reranker-v2-m3`, Top 20 → Top 5] → LLM (endpoint tương thích OpenAI, `gpt-5.6-sol`; Groq `gpt-oss-20b`
chỉ là dự phòng, D30) → validator (`be/validator`) → frontend React (`fe/`, SSE). Sơ đồ đồ thị sinh từ mã
(`docs/graph.md`; nét đứt: cạnh có điều kiện, do code quyết định):

```mermaid
graph TD;
	__start__([start]) --> rewrite;
	rewrite --> route;
	route -.-> chitchat;
	route -.-> split;
	split --> tool;
	tool -.-> ask_user;
	ask_user --> tool;
	tool -.-> plan;
	plan -.-> execute;
	plan -.-> synthesize;
	execute -.-> execute;
	execute -.-> check;
	check -.-> execute;
	check -.-> synthesize;
	synthesize --> final_check;
	chitchat --> __end__([end]);
	final_check --> __end__;
```

## 3. Các pha đã làm và vì sao
| Pha | Làm gì | Vì sao |
|---|---|---|
| 0 | Baseline RAG + bộ câu vàng + eval (Groq) | Có mốc đo trước mọi thay đổi |
| 1 | Viết lại câu nối tiếp (ngưỡng phủ từ 0.75) | Câu "còn … thì sao?" truy xuất sai khi đứng một mình |
| 2 | Tool calling + rule engine, dấu vân tay model | LLM không được tự tính kết quả pháp lý; endpoint trung gian có thể đổi model |
| 2b | Tên văn bản chính thức (`doc_title`), gói tài liệu pháp lý | Hiển thị đúng tên văn bản; không đổi rule |
| 3 | Legal Validator (số, tên văn bản, Điều/Khoản; trích từng đoạn) | Chặn câu có con số/căn cứ không có trong đoạn được trích (phương án c: "chưa đủ căn cứ") |
| 4 | Agent LangGraph: planner, `interrupt`/resume, `final_check`, định tuyến từng ý (D29) | Câu nhiều ý và hỏi lại cần trạng thái giữa các lượt; đồ án yêu cầu LangGraph |
| 7 | Frontend cho agent: SSE + dự phòng, `thread_id`, thẻ rule/hỏi lại/từ chối, chọn model | Người dùng thấy tiến trình, điền dữ kiện thiếu, chạy tiếp đúng chỗ |
| Bỏ | D (MongoDB), F (sửa rule chờ duyệt), G (lĩnh vực mới), I (biểu mẫu) — D31 | Không có người dùng thật / chưa có duyệt pháp lý / công tắc chưa bật |

## 4. Kết quả eval cuối (Phần H)
Lượt duy nhất 2026-10-20 20:35–23:36, code đóng băng ở `d7bfeb5` (nhánh `phase-7`), đồ thị bật, không gián đoạn. Dấu vân
tay khớp ở cả 8 bộ; model thật trả lời: `gpt-5.6-sol`. Tổng: 352 lượt gọi LLM, 1.285.826 token vào / 101.498 token ra,
2 giờ 56 phút. Độ trễ: trung vị / tối đa mỗi câu.

| Bộ (n) | Loại | Chỉ số chính | Độ trễ (giây) | Gọi / token vào |
|---|---|---|---|---|
| golden (30) | in-sample | citation đúng 15/16; số có nguồn v1 17/18, v2 17/18; tên văn bản 15/15; tool 10/10; tính 3/5; hỏi lại 5/5; từ chối 4/4 (chặt 4/4); không lạm dụng tool 16/16; chặn nhầm 0/25; bỏ sót 1/17 | 102 / 241 | 66 / 240k |
| golden_followup (14) | in-sample | citation hợp lệ 9/14, đúng 8/14; số v1 9/9, v2 9/9; tên 12/12; không lạm dụng tool 14/14; chặn nhầm 0/12; bỏ sót 0/9 | 104 / 122 | 49 / 151k |
| golden_tools (21) | in-sample | citation 3/3; tool 12/12; tính 6/6; hỏi lại 6/6; từ chối đúng 6/6; không lạm dụng 3/3; số v2 9/9; chặn nhầm 0/21; bỏ sót 0/9 | 5 / 102 | 34 / 136k |
| golden_heldout, nhóm chính (13) | đã xem | citation 4/5; tool 4/4; tính 2/2; hỏi lại 2/2; từ chối 2/2 (chặt 2/2); từ chối tool đúng 2/2; số v2 6/6; chặn nhầm 0/10 | 91 / 107 | 42 / 160k (cả bộ) |
| golden_heldout, `needs_review` (7) | đã xem | citation hợp lệ 2/2, đúng 1/2; tool 4/4; tính 3/3; hỏi lại 1/1; từ chối tool 1/1; chặn nhầm 0/6 | 5 / 204 | (chung bộ trên) |
| golden_heldout_validator (18) | đã xem (V10) | citation 12/12; số v1 14/15, v2 15/15; tên 12/12; tính 3/3; từ chối 2/2 (chặt 2/2); chặn nhầm 0/16; bỏ sót 0/15 | 97 / 107 | 39 / 159k |
| golden_heldout_validator_v2 (16) | chưa dùng để chỉnh | citation 8/10; số v2 11/11; tên 10/10; tính 3/3; từ chối 2/2 (chặt 2/2); chặn nhầm 0/14; bỏ sót 0/11 | 96 / 117 | 35 / 142k |
| golden_multistep (10) | in-sample (đã dùng chẩn đoán D27/D29) | hoàn thành đúng 8/10; hỏi lại đúng 10/10; không vượt giới hạn 10/10 | 145 / 218 | 40 / 139k |
| golden_multistep_v2 (10) | minh họa (dựng sau chẩn đoán) | hoàn thành đúng 7/10; hỏi lại đúng 9/10; không vượt giới hạn 10/10 | 180 / 198 | 47 / 158k |

Mẫu số khác nhau giữa các chỉ số vì mỗi chỉ số chỉ chấm những câu thuộc loại của nó (ví dụ citation chỉ chấm câu tra cứu).

### Ca trượt và nguyên nhân đã biết (không sửa sau khi đóng băng)
- **golden:** C02, C03 hỏi lại (thiếu `debt_type` / `custom_agreement`) thay vì tính, giống Pha 3 (ca đã biết của rule).
  F04 bị validator chặn "45" vì truy xuất lấy Nghị định 145 Điều 7 (120 ngày, nghề đặc thù) thay vì điều về báo trước
  45 ngày. F03 "bỏ sót": "05 ngày" có trong toàn văn đoạn được trích (NĐ 145 Điều 8) nhưng không nằm trong câu trích;
  validator kiểm toàn văn đoạn (D20), chỉ số kiểm câu trích → lệch phạm vi giữa chỉ số và validator, không phải số bịa.
- **followup:** FU04, FU05, FU10 bị validator chặn (chặn nhầm 0/12, tức là chặn đúng theo cách chấm); FU08, FU14 trích
  không nguyên văn; FU13 trích Điều khác điều mong đợi.
- **heldout:** H05 trích không nguyên văn; H17 (`needs_review`) trích Điều khác. **v2:** W06, W09 bị validator chặn
  (chặn nhầm 0/14). **held-out validator v1:** V08 chỉ trượt `numbers_grounded` bản cũ (bản v2 đạt).
- **multistep:** MS02, MS04 thiếu Điều mong đợi (MS04: con số "120" từ đoạn không được trích, D25 d). **v2:** V02 lượt tra
  Điều 360 bị loại (trích không nguyên văn); V05 bộ chọn tool không nhận "nghỉ phép năm"; V09 không được nhận là nhiều ý.

### So với các pha trước (số đã đo, không chạy lại)
| Bộ | Pha 0 (Groq) | Pha 1 | Pha 3 | Pha 4 | Cuối |
|---|---|---|---|---|---|
| golden: citation đúng | 15/16 | 16/16 | 16/16 | — | 15/16 |
| golden: số có nguồn (v1) | 12/22 | 16/22 | 16/19 | — | 17/18 |
| golden: tool / tính | 0/10 / 0/5 | 0/10 / 0/5 | 10/10 / 3/5 | — | 10/10 / 3/5 |
| followup: citation đúng | — | 9/14 | 10/14 | 12/14 (D24), 10/14 (D26) | **8/14** |
| tools: tính / từ chối đúng | — | — | 5/6 / 6/6 | 6/6 / 6/6 (D26); 6/6 / 5/6 (D29) | 6/6 / 6/6 |
| heldout (cả bộ): citation đúng | — | — | 6/7 | — | 5/7 |
| held-out validator v1: citation / chặn nhầm | — | — | 11/12 / 1 | — | 12/12 / 0 |
| held-out v2: citation đúng | — | — | — | 10/10 (D24), 9/10 (D27) | **8/10** |
| multistep: hoàn thành đúng | — | — | — | bật 9 (D24, trước sửa); 7, 6, 8 (D26–27); 8 (D29) — tắt 5, 6, 7 | 8/10 |
| multistep_v2 | — | — | — | bật 7/10, tắt 1/10 (D29) | 7/10 |
| Độ trễ trung vị golden / followup | 71 / — | 91 / 105 | 106 / 129 | followup 228 (D24) | 102 / 104 |

- Pha 0 đo bằng Groq `gpt-oss-20b`, các pha sau bằng `gpt-5.6-sol`: không so trực tiếp (D13). `validator_miss` của Pha 3
  được chấm trước khi thu hẹp phạm vi chỉ số (D21) nên không đặt cạnh số cuối.
- **Kém đi, nêu thẳng:** followup citation đúng 8/14 là thấp nhất trong mọi lượt (9–12/14 trước đó); held-out v2 8/10
  thấp hơn hai lượt Pha 4 (10/10, 9/10); golden citation 15/16 (F04) và heldout 5/7 thấp hơn Pha 3 một câu.
- **Dao động:** cùng mã, multistep dao động 6–8/10 giữa các lượt; followup 8–12/14. Bộ 10–16 câu, mỗi câu là 6–10 điểm
  phần trăm; chênh 1–2 câu giữa hai lượt chưa đủ kết luận tốt lên hay kém đi.
- **Ổn định qua mọi lượt:** rule tính đúng khi đủ dữ kiện; validator không chặn nhầm (0 ở cả 8 bộ cuối); không lạm dụng
  tool (100%); không câu nào lọt thông báo nội bộ hay con số bị chặn (kiểm tra rò rỉ D26–D29).

## 5. Hạn chế
- **Model qua endpoint trung gian có thể đổi** phía sau (từng lộ tên "gpt-5.6-luna"); mỗi lượt đo ghi `served_models` và
  dấu vân tay nhưng không chứng minh được model thật (D17).
- **Kết quả dao động giữa các lượt** dù cùng mã và nhiệt độ 0; mỗi bộ cuối chỉ chạy một lần.
- **Rule chưa có chuyên gia pháp lý xác nhận** (Pha 2b do trợ lý AI đối chiếu sơ bộ với nguồn thứ cấp); 7 mục trong
  `approvals.md` vẫn chờ duyệt. Nhiều ca "chưa hỗ trợ" (mục 1).
- **Tên văn bản chính thức chưa đối chiếu nguồn chính thức** (Công báo/CSDL quốc gia); lấy từ dữ liệu và đối chiếu sơ bộ.
- **Validator chỉ đối chiếu chữ và số**, không hiểu nghĩa: câu suy luận sai từ con số đúng vẫn qua.
- **Độ trễ:** tra cứu 1,5–3 phút (reranker CPU ~80 giây/lần); câu ngoài dữ liệu ~4 phút (tra 2 lần); tính toán 5–20 giây.
- **Không có MongoDB:** lịch sử chỉ ở trình duyệt; câu đang chờ hỏi lại mất khi khởi động lại server (D31).
- **`golden_multistep_v2` được dựng sau khi chẩn đoán lỗi** (D29) nên chỉ minh họa khả năng, không phải held-out độc lập.
- Groq chỉ là dự phòng, **chưa đo** trên bộ eval (D30).

## 6. Hướng phát triển
1. Pha 2b: sửa rule theo các mục được duyệt trong `approvals.md` (cần chuyên gia).
2. MongoDB: lưu hội thoại và checkpoint bền vững (Phần D); biểu mẫu (Phần I, `DATA/legal_forms`).
3. Mở rộng lĩnh vực và tool (Phần G), mỗi rule mới đề xuất công thức + căn cứ và được duyệt trước.
4. Tối ưu theo thứ tự ưu tiên (`future_work.md`): độ trễ reranker; bỏ tra lại khi không có đoạn nào; bộ chọn tool với
   "nghỉ phép năm"; trích không nguyên văn; bỏ riêng câu chứa số sai; bộ nhận diện câu nhiều ý; truy xuất hybrid;
   validator hiểu nghĩa.

## 7. Lưu ý trình bày
- **Tính pháp lý:** chỉ mang tính tham khảo, không thay thế tư vấn pháp lý; chưa có chuyên gia xác nhận.
- **Đo lường:** báo riêng in-sample, "đã xem", held-out; held-out chia nhóm chính / `needs_review` (D19).
- Kịch bản demo và thời gian quan sát: `docs/demo_script.md`.

## Phụ lục — Phần I: biểu mẫu trống (2026-10-21, sau bản final)
Các bảng ở trên là số của bản `final` và **không đổi**. Phần I nằm sau công tắc `FORMS_ENABLED` (**mặc định tắt**, xem
I.4); collection riêng `legal_forms` (198 điểm = 212 − 14 đoạn danh sách bị loại, quyết định A + B2 trong
`approvals.md` FM1); `legal_chunks` giữ nguyên 13.196 điểm, checksum `46dc7fb2…dc2e7` trước/sau mọi bước.
Câu trả lời biểu mẫu do code dựng từ nội dung mẫu (không gọi LLM), qua `validate_form`.

### I.1 Bộ biểu mẫu (FORMS_ENABLED=1, endpoint `gpt-5.6-sol`)
| Bộ | kind_correct | key_correct | notes_verbatim | fragment_warning_first | refusal_with_privacy | validator_ok | LLM / token / thời gian |
|---|---|---|---|---|---|---|---|
| golden_forms (12, in-sample) | 12/12 | 8/8 | 3/3 | 1/1 | 1/1 | 11/12 | 10 lần, 36.722+1.992 token, 212 giây |
| golden_forms_heldout (8) | 8/8 | 4/5 | 1/1 | 1/1 | 1/1 | 8/8 | 11 lần, 39.577+2.031 token, 270 giây |

- **GF06** (Mẫu số 99/PLIII không tồn tại): báo "Không tìm thấy" đúng, rồi đi đường tra luật; câu trả lời luật bị
  validator chặn (con số không có trong căn cứ) nên trả câu từ chối an toàn. Lỗi nằm ở đường luật, không ở mẫu.
- **HF02** (held-out, "đề nghị hỗ trợ học nghề"): top 3 là 88/2020 #03, 23/2021 #03, 88/2020 #07; mẫu kỳ vọng
  61/2020 #03 không có. Không chỉnh theo held-out.
- Câu hỏi biểu mẫu trả lời trong 0,3–1,2 giây khi có số mẫu; ~30 giây khi phải tìm theo nội dung (rerank CPU).
- `form_not_misused` (offline, 8 bộ cũ): **139/139**, không câu luật nào bị bắt nhầm là câu hỏi mẫu.
- Ghép ghi chú: mẫu kiểm 22/22 cặp đúng (`form_samples_check.md`); độ phủ ô: 60% có hướng dẫn, 36% mơ hồ (không ghép),
  4% không có hướng dẫn.

### I.2 Hồi quy luật (USE_GRAPH bật, mỗi bộ chạy một lần)
| Bộ | final | FORMS_ENABLED=1 | FORMS_ENABLED=0 |
|---|---|---|---|
| golden — citation_valid | 15/16 | 14/16 (F03 bị chặn) | 15/16 (F04 bị chặn) |
| golden_tools — citation_valid | 3/3 | 3/3 | 2/3 (N02 bị chặn) |
| golden_heldout_validator_v2 — citation_valid | 8/10 | 8/10 | 8/10 |
| Tổng | 26/29 | 25/29 | 25/29 |
| Lần gọi LLM / token vào (golden, tools, hv2) | — | 65/34/36; 236k/136k/147k | 66/34/35; 240k/136k/142k |

- Node `form_lookup` **không chạy ở câu nào** trong 67 câu hồi quy khi bật (kiểm trong `steps`), nên đường đi giống
  hệt bản tắt. Các khác biệt (F03/F04/N02 bị chặn vì cùng đoạn "khoản 1, 2, 3… Điều 34"; W13 có lượt thiếu
  `termination_reason`) là dao động của LLM giữa các lượt, xuất hiện ở cả hai chế độ.
- Thời gian: lượt hv2 bật ghi 35.438 giây vì máy ngủ giữa chừng; trung vị mỗi câu ~74–115 giây như bản final.
- File: `be/eval/results/p8_*.json|log`.

### I.3 Demo qua API (cổng 8001, FORMS_ENABLED=1)
145/2020 Mẫu 04/PLIII (12 ô có hướng dẫn, 31 giây câu đầu do nạp model); 88/2020 Mẫu 11 (7 ô, 0,4 giây);
"Mẫu số 01" → liệt kê 6 văn bản; 09/2020 Mẫu 01 → "không có hướng dẫn"; "Điền giúp tôi…" → từ chối kèm cảnh báo
thông tin cá nhân.

### I.4 Vì sao công tắc vẫn tắt mặc định
Điều kiện duyệt là chỉ bật mặc định khi mọi kiểm tra đạt. Còn hai kiểm tra chưa đạt: GF06 `validator_ok` và HF02
`key_correct`. Bật bằng `FORMS_ENABLED=1` trong `be/.env` khi chủ dự án chấp nhận. Hạn chế: tiêu đề vài mẫu lấy chưa
đúng (ví dụ 23/2021 Mẫu 01 "THỦ TRƯỞNG ĐƠN VỊ"); ngưỡng rerank 0,3 đặt trên ít câu; hiệu lực của mẫu chưa kiểm tra pháp lý.
