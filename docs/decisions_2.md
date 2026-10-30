# Quyết định của chủ dự án (tiếp theo)

Tiếp nối `docs/decisions.md` (D1–D21; file đó gần giới hạn 300 dòng). Kế hoạch: `docs/agent_plan_full.md`.
Tiến độ: `docs/progress.md`.

## 2026-10-19 — Duyệt Phần C (Pha 4, agent LangGraph)

### D22. Phiên bản LangGraph và thử nghiệm C0
- Chủ dự án duyệt LangGraph 1.2.14 **và** "mọi gói phụ thuộc trực tiếp đã ra ít nhất 2 tuần". Hai điều kiện mâu thuẫn:
  1.2.14 (ra 2026-10-06) cần `langgraph-sdk>=0.4.6`, bản này cũng ra 2026-10-06 — mới 13 ngày tính đến 2026-10-19
  (trợ lý đã tính nhầm một ngày khi nói 1.2.14 "khoảng 2 tuần"). 1.2.13 (ra 2026-10-05 17:51 UTC) cũng chưa đủ 14 ngày.
- Chọn **LangGraph 1.2.12** (ra 2026-09-21), cùng ràng buộc phụ thuộc với 1.2.13/1.2.14 ở các gói chính. Ghim trong
  `be/requirements.txt`: `langgraph==1.2.12`, `langchain-core==1.6.6` (2026-09-29), `langgraph-checkpoint==4.2.0`
  (2026-08-07), `langgraph-prebuilt==1.1.0` (2026-05-12), `langgraph-sdk==0.4.5` (2026-09-21). Gói phụ thuộc gián tiếp
  (langsmith, orjson…) không ghim (chỉ yêu cầu gói trực tiếp).
- Thử nghiệm trên Python 3.14.6 (venv hiện tại): đồ thị 2 node; `interrupt` dừng và trả giá trị qua khóa
  `__interrupt__`; `Command(resume=...)` cùng `thread_id` chạy tiếp (node chạy lại từ đầu, đúng tài liệu); `InMemorySaver`;
  `recursion_limit` gây `GraphRecursionError`; `get_graph().draw_mermaid()` có. `pip check`: không lỗi. 104/104 test
  offline vẫn đạt. **Không cần venv Python 3.12/3.13.**
- API sẽ dùng (đọc từ docstring/mã nguồn bản đã cài, không theo trí nhớ): `StateGraph`, `add_node`, `add_edge`,
  `add_conditional_edges(source, path, path_map)`, `START`/`END`, `compile(checkpointer=...)`, `interrupt(value)`,
  `Command(resume=...)`, `invoke(..., config={"configurable": {"thread_id": ...}, "recursion_limit": N})`,
  `get_state(config).next`, `InMemorySaver`, `GraphRecursionError`, `get_graph().draw_mermaid()`.
- Checkpointer: `InMemorySaver` (có sẵn trong `langgraph-checkpoint`; tài liệu ghi chỉ dành cho thử nghiệm/phát triển).
  Hệ quả: khởi động lại server thì mất các hội thoại đang chờ trả lời câu hỏi lại. Chấp nhận cho đồ án; lưu bền vững
  thuộc Phần D (MongoDB) hoặc thêm `langgraph-checkpoint-sqlite` sau khi duyệt. Không thêm phụ thuộc mới ở Phần C.
- Không dùng wrapper LLM của LangChain; gọi adapter hiện có (giữ `ModelMismatchError`, đếm token). LangSmith tracing
  phải tắt (không đặt `LANGSMITH_TRACING`/`LANGCHAIN_TRACING_V2`): không gửi dữ liệu ra dịch vụ ngoài chưa cho phép.

### D23. Thiết kế đồ thị (Phần C)
- Lý do dùng LangGraph (yêu cầu bắt buộc của đồ án): cần dừng chờ người dùng rồi chạy tiếp (`interrupt` + checkpointer),
  vòng lặp có giới hạn và rẽ nhánh khai báo rõ; viết tay sẽ phải tự quản lý trạng thái chờ giữa hai request.
- Bước tool luôn chạy trước planner (giữ D7: mọi câu pháp lý qua bộ chọn tool). Planner chỉ thêm bước tra cứu; các mục
  `tool`, `ask_user`, `retrieve_again` do LLM đề xuất bị bỏ và ghi lại, vì code mới là nơi kích hoạt chúng (danh sách
  bước vẫn là danh sách đóng 5 loại theo kế hoạch C3).
- Tổng hợp bằng code, không gọi LLM: các phần đã qua validator được ghép lại, nên không có câu chữ mới chưa kiểm.
  Câu một ý cho kết quả giống hệt pipeline cũ.
- Mỗi câu hỏi mới một luồng checkpoint; `thread_id` hội thoại chỉ dùng để tiếp tục câu đang chờ (tránh lẫn kết quả).
- Khi không có `thread_id` (frontend hiện tại), hỏi lại vẫn hoạt động như cũ qua lịch sử hội thoại.
- Đo cuối Phần C theo yêu cầu: bộ con (multistep, tools, followup, held-out validator v2) với `USE_GRAPH` bật rồi tắt
  trong cùng buổi, có dấu vân tay; không chạy 5 bộ đầy đủ.

## 2026-10-20 — Kết quả đo Phần C

### D24. Đồ thị bật và tắt (cùng buổi, commit `ab620ef`, dấu vân tay khớp cả 8 lượt, model phục vụ `gpt-5.6-sol`)

| Bộ | Chỉ số | Bật | Tắt |
|---|---|---|---|
| multistep (10) | hoàn thành đúng / hỏi lại đúng / không vượt giới hạn | 9/10 / 10/10 / 10/10 | 5/10 / 9/10 / 10/10 |
| tools (21) | mọi chỉ số (tool, tính, hỏi lại, từ chối, validator) | 100% | 100% |
| followup (14) | citation đúng / validator chặn nhầm | 12/14 / 11/12 | 10/14 / 12/12 |
| held-out v2 (16) | citation đúng / tính đúng / validator chặn nhầm, bỏ sót | 10/10 / 3/3 / 0, 0 | 8/10 / 2/3 / 0, 0 |
| Chi phí | lượt gọi LLM; token vào/ra; thời gian | 221; 1,49M/55k; 3 giờ 4 phút | 144; 0,70M/39k; 1 giờ 27 phút |

- Mỗi bộ chạy một lần: chênh lệch ở followup/held-out phần lớn là dao động của LLM (câu một ý đi cùng đường với pipeline).
  Chênh lệch có lý do rõ: multistep (planner tra thêm ý thứ hai, hỏi lại giữ đúng luồng).
- C9 giữ đúng: câu rule đã tính xong không tra cứu (0 lookup). Chậm hơn vì mỗi câu pháp lý thêm một lượt gọi planner
  (30–70 giây qua endpoint) và câu bị từ chối/không có tool được planner thêm tra cứu (~100 giây mỗi lần).
- Phát hiện, chưa sửa (ngoài phạm vi đo; sửa cần đo lại):
  1. Ghép phần: phần tra cứu `validation_failed` vẫn đưa câu "Chưa đủ căn cứ… (con số 230…)" vào câu trả lời (D01); câu
     "Chưa tìm thấy đủ căn cứ… cho một phần câu hỏi" có thể lặp (D05). Nên coi phần đó là phần thiếu.
  2. Validator chặn nhầm FU03: câu trả lời nêu "Điều 173", căn cứ ghi dạng liệt kê "các điều 123, …, 173, …" (Bộ luật
     Hình sự Điều 12 khoản 2) nên không nhận ra. Lỗi của validator (Pha 3), không do đồ thị.
  3. MS04 trượt: thiếu Điều 35 (thời hạn báo trước); lượt tra đầu bị validator chặn.
- `USE_GRAPH` vẫn **tắt** mặc định: chất lượng không kém (tốt hơn ở câu nhiều ý) nhưng chậm 2–5 lần và còn lỗi ghép (1).
  Bật hay không do chủ dự án quyết; đề xuất sửa (1), (2) rồi bật.

## 2026-10-20 — Sửa sau duyệt Phần C (chỉ dựa trên ca in-sample; không xem held-out v2)

### D25. Các thay đổi
- **(a) Không lọt văn bản bị chặn** (ca D01, D05 của `golden_tools`).
  - `_combine`: phần tra cứu không ở trạng thái `answered` (bị chặn, không có căn cứ, sai trích) không đóng góp câu chữ
    nào, kể cả câu thông báo của validator; chỉ thêm **một** câu "Chưa tìm thấy đủ căn cứ… cho một phần câu hỏi" dù
    nhiều phần hỏng (D05 từng lặp hai lần). Không có tool và không phần nào có căn cứ → câu `INSUFFICIENT`.
  - `describe()` (dùng chung cho pipeline và đồ thị) chỉ nêu **loại** thiếu ("có con số không tìm thấy trong căn
    cứ"), không nêu giá trị bị chặn: D01 từng hiện "(con số 230 …)". Giá trị vẫn ghi trong `validation.problems` để
    tra vết. Lý do sửa chung: con số bị chặn cũng lọt ở pipeline một bước.
  - Node cuối `final_check` (`validate_final`): chạy lại validator trên toàn văn đã ghép với hợp các căn cứ (nội dung
    chunk được trích + metadata, `tool_call`, `TOOL_SPECS`, lời người dùng kể cả câu trả lời hỏi lại). Không qua →
    `validation_failed`, câu "Chưa đủ căn cứ…" nêu loại thiếu, giữ trích dẫn nguyên văn hợp lệ (phương án c).
  - Test: D01 (tool từ chối + một tra cứu bị chặn), D05 (ba tra cứu, hai hỏng), ca không tool mọi phần hỏng; câu bị
    chặn chứa "230" không bao giờ xuất hiện; `validate_final` chặn con số chưa kiểm trong văn bản ghép.
- **(b) Bộ đọc số Điều/Khoản tổng quát** (ca FU03 của `golden_followup`). `validator.numbers.references()` đọc một
  tham chiếu hoặc một chuỗi: "Điều 12, 13 và 14", "các điều: 123, 124, 173", "khoản 1 và khoản 2", khoảng "từ Điều 5
  đến Điều 8" (ở căn cứ thì điền đủ 5–8, tối đa 100; ở câu trả lời chỉ lấy hai đầu). Số đứng trước đơn vị kết thúc chuỗi
  ("Điều 12, 30 ngày" chỉ là Điều 12). `check()` so khớp theo tập (loại, số) thay cho so chuỗi con (trước đây "điều 17"
  khớp nhầm vào "điều 173").
  - Giữ quy tắc: chữ số của tham chiếu Điều/Khoản **không** được dùng làm con số. `all_numbers` trước đây gộp mọi chữ
    số của căn cứ (sửa V10), nên "30 ngày" qua được khi căn cứ chỉ có "Điều 30"; nay bỏ chữ số trong tham chiếu trước khi
    gộp (vẫn giữ số hiệu văn bản, số thứ tự). V10 ("các điều: 123, 134") vẫn qua nhờ đọc danh sách.
  - Kiểm tra lại không gọi LLM trên câu trả lời đã lưu của các lượt in-sample (p2final/p3final main, followup, tools;
    p4 followup/tools bật và tắt): chỉ FU03 đổi (bị chặn → qua); không ca nào mới bị chặn. Test cả hai chiều.
- **(c) Chữ lạ** (ca FU03, đồ thị bật: "cần xác định конкрет thể…"). `check()` thêm lỗi loại `script` khi văn bản có chữ
  cái không thuộc bảng chữ Latin (Cyrillic, CJK…; chữ Việt có dấu đều là Latin trong Unicode). Câu trả lời đó bị chặn
  như mọi lỗi khác (phương án c); thông báo chỉ nêu "có ký tự ngoài bảng chữ Latin". Kiểm tra lại trên câu trả lời đã
  lưu: chỉ FU03 đổi.
- **(d) MS04** (phân tích dữ liệu đã lưu, không gọi LLM): lượt tra đầu bị chặn vì con số "120" (thông báo cũ còn lộ
  giá trị). Quét Qdrant: 120 ngày báo trước chỉ có ở Nghị định 145/2020 Điều 7; Điều 35 BLLĐ có 45/30/03 ngày. Chặn
  đúng, **không** cùng nguyên nhân với (b) → ghi vào `future_work.md`. Bản ghi không lưu truy vấn con/trích dẫn của từng
  phần nên chưa xác định đoạn nào đã được trích.
- **(e1) Chỉ gọi planner khi câu có nhiều ý** (nhận dạng bằng code, `planner.needs_plan`): hai chỗ hỏi ("bao nhiêu",
  "bao lâu", "… không?", "gì", "thế nào"…) nằm hai bên "và"/"còn"/";"/"?", hoặc câu hỏi mở ("được những gì",
  "quyền lợi gì"). Còn lại: kế hoạch giống pipeline một bước (không tool → một tra cứu với cả câu; tool đã trả lời → không
  tra), không gọi LLM. Kiểm tra trên `golden_multistep`: 7 câu nhiều ý (MS01–04, 06, 07, 09) đều gọi planner; 3 câu bỏ
  qua (MS05 tool đã tính, MS08 chào, MS10 từ chối) không cần thêm bước → số câu bị bỏ qua mà cần thêm bước = 0. Trên
  câu đã lưu của `golden_tools`/`golden_followup`: 0 câu gọi planner; `golden.json`: L02, M02 (đúng là hai ý). Tiết kiệm
  một lượt gọi LLM (10–70 giây) cho mọi câu một ý.
- **(e2) "~100 giây" ở câu bị từ chối/không tool là gì.** Đường đi cũ trong đồ thị: `tool` (từ chối) → `plan` (LLM đề
  xuất tra cứu) → `execute` = `answer_with_rag`: Qdrant + reranker trên CPU (~100 giây) + một lượt LLM viết câu trả lời.
  Pipeline một bước trả câu từ chối ngay, không tra. Ở `golden_tools` lượt trước, 5/6 câu từ chối có lượt tra bị chặn hoặc
  không có căn cứ (D01–D04, D06) nên chỉ tốn thời gian. Sau (e1), câu từ chối một ý không gọi planner và không tra
  (giống pipeline; có test). Câu từ chối nhiều ý vẫn tra cho ý còn lại (cần thiết). Câu không có tool (N01–N03) vẫn tra
  một lần như pipeline; phần chậm thêm trước đây là lượt gọi planner, nay đã bỏ cho câu một ý. Hệ thống không có intent
  "ngoài phạm vi" riêng nên không có nhánh nào khác để bỏ. Không đổi code ở bước này.

### D26. Đo lại sau D25 (đồ thị bật, 2026-10-20, commit `98c7189`; dấu vân tay khớp, `gpt-5.6-sol`)
Dừng giữa chừng vì hết token của endpoint: xong multistep, tools, followup; **held-out v2 chưa đo** (log đổi tên
`INCOMPLETE_stopped_tokens_*`). Đo bù held-out v2 khi chủ dự án mua thêm token.

| Bộ | Chỉ số | Sau sửa | Buổi trước (bật) | Thời gian; gọi LLM; token vào |
|---|---|---|---|---|
| multistep | hoàn thành đúng / hỏi lại đúng | **7/10** / 9/10 | 9/10 / 10/10 | 41 phút (42); 39 (42); 193k (320k) |
| tools | mọi chỉ số, validator chặn nhầm | 100%, 0 | 100%, 0 | **16 phút (44)**; 36 (57); 193k (429k) |
| followup | citation đúng / validator chặn nhầm | 10/14 / 0 | 12/14 / 1 | **31 phút (52)**; 48 (65); 225k (436k) |

- Kiểm tra rò rỉ (thông báo nội bộ, giá trị bị chặn, câu "chưa tìm thấy" lặp, chữ lạ, `final_check` thất bại mà vẫn gửi,
  `numbers_grounded_v2`): **0 ca** ở cả 3 bộ (buổi trước: D01, D02, D05, D06, FU01, FU03, MS04, MS07).
- Ca trượt, phân tích từ dữ liệu đã lưu: MS01 bộ chọn tool lần này trả "none" (dao động LLM; khi tắt đồ thị MS01 cũng
  trượt); MS06, FU05, FU14 trích không nguyên văn (`invalid_grounding`, khâu có từ trước); MS04 như D25 (d); FU01 model
  thêm số minh họa 10.000.000/8.500.000 không có trong căn cứ → chặn đúng. FU04 hỏi lại thay vì trả lời (giống khi tắt).
  Không ca nào do D25 gây ra; câu một ý nay đi đúng đường pipeline nên followup ≈ kết quả khi tắt (10/14).
- Điều kiện bật mặc định: tools 100% ✓; chặn nhầm trên `golden_tools` = 0 ✓; không lọt ✓ (3/4 bộ); multistep ≥ 9/10 ✗
  (7/10). **`USE_GRAPH` giữ tắt.** Chưa gắn `phase4-ok2`: chờ đo held-out v2. Nhận xét: mỗi bộ chạy một lần, 10 câu;
  dao động 2 câu giữa hai buổi cùng mã cho thấy cần chạy lặp (2–3 lần) trước khi kết luận theo ngưỡng 9/10.

### D27. Đo bù và đo lặp (2026-10-20, commit `a6a262c`; dấu vân tay khớp mọi lượt, `gpt-5.6-sol`)
- **Held-out v2, đồ thị bật** (lần đầu đo sau D25): citation đúng 9/10, tính đúng 3/3, từ chối đúng 2/2 (cả bản chặt),
  `numbers_grounded_v2` 12/12, validator chặn nhầm 0/14, bỏ sót 0/12; 18 phút, 34 lượt gọi LLM, 187k token vào.
- **Multistep lặp** (hoàn thành đúng): bật 7, 6, 8 → **TB 7,0/10**; tắt 6, 7 → TB 6,5/10 (buổi D24: 5/10 → TB 3 lần
  tắt 6,0). Theo câu: MS03 bật 3/3, tắt 0/2 (tắt chỉ tính bằng tool, bỏ ý thời hiệu); MS04 1/3 với 0/2; MS06 2/3 với
  2/2; MS01, MS02 trượt nhiều ở cả hai. Thời gian bật 23–41 phút/lượt (~40 lượt gọi, ~190k token), tắt 11–12 phút.
- Nguồn trượt khi bật (dữ liệu đã lưu): bộ chọn tool trả "none" cho câu tính toán có hai ý (MS01 ×3, MS02 ×2, MS07 ×1)
  → mất kết quả rule; trích không nguyên văn (`invalid_grounding`); MS04 như D25 (d). Không ca nào do đồ thị hay D25.
- Kiểm tra rò rỉ: 0 ca ở held-out v2 và cả 3 lượt multistep bật.
- **Kết luận:** điều kiện "multistep ≥ 9/10" không đạt ở lượt nào (7, 6, 8) → **`USE_GRAPH` giữ tắt** theo đúng điều kiện.
  Các điều kiện còn lại đạt (tools 100%, chặn nhầm `golden_tools` 0, không lọt). Đồ thị hơn pipeline ~0,5–1 câu/10 ở
  multistep, không kém ở bộ khác, chậm hơn ~2 lần ở multistep. Gắn tag `phase4-ok2`.
- Đề xuất (cần chủ dự án quyết): (1) điều kiện bật theo trung bình nhiều lượt và so với pipeline thay cho ngưỡng 9/10 một
  lượt; (2) bộ chọn tool ổn định hơn với câu nhiều ý (ví dụ chỉ đưa ý tính toán vào bộ chọn tool) — thay đổi Pha 2, cần duyệt.

## 2026-10-20 — Duyệt Pha 4 (tag `phase4-ok2`)

### D28. Bật `USE_GRAPH` mặc định
- Chủ dự án duyệt Pha 4 và quyết định **bật đồ thị mặc định vì đồ án bắt buộc dùng LangGraph**, không phải vì đạt điều
  kiện đo. Điều kiện "multistep ≥ 9/10" ghi ở D26 **giữ nguyên, không sửa**: điều kiện đó **không đạt**.
- Số liệu đủ 5 lượt multistep sau D25 (commit `98c7189`/`a6a262c`, hoàn thành đúng): bật 7/10, 6/10, 8/10 (TB 7,0);
  tắt 6/10, 7/10 (TB 6,5). Trước D25 (D24, `ab620ef`): bật 9/10, tắt 5/10.
- `api/main.py`: `USE_GRAPH` mặc định `"1"`; `USE_GRAPH=0` chạy pipeline một bước (giữ để so sánh và tái lập).
- Việc tiếp theo được duyệt: bộ đo mới `golden_multistep_v2.json` (tạo trước khi sửa code), định tuyến từng ý qua bộ
  chọn tool (không đổi `tool_router`), Phần E, D, I nếu còn thời gian, Phần H cuối.

### D29. Định tuyến từng ý qua bộ chọn tool (sau D28)
- Lý do (D27): bộ chọn tool trả "none" cho câu tính toán có hai ý (MS01, MS02, MS07) vì nhận cả câu. Không đổi
  `router/tool_router.py` (chỉ thị); đổi cách đồ thị gọi nó.
- Node mới `split` (trước `tool`): câu nhiều ý (`needs_plan`, code) → planner tách tối đa 3 ý con; câu một ý → chính câu
  hỏi, không gọi LLM. `tool` đưa **từng ý** vào `answer_with_tool` (dữ kiện vẫn trích từ toàn bộ lời người dùng); ý đầu
  tiên được tool nhận là phần rule; khi tiếp tục sau hỏi lại chỉ chạy lại ý đó. `plan` chỉ còn code: các ý còn lại đem tra.
  Prompt planner: bỏ hai luật về "kết quả công cụ" (planner nay chạy trước tool), thêm "ý cần tính cũng là một bước riêng".
- Giới hạn có chủ đích (`shortcut:` trong code): một kết quả rule mỗi câu; ý tính toán thứ hai (nếu có) được tra cứu.
- Câu một ý đi đúng đường cũ → `tool_not_misused` trên `golden_tools` không đổi về thiết kế (đo lại để xác nhận).
- Bộ đo `golden_multistep_v2.json` tạo và commit (`9dc649f`) trước code này. V09 không được `needs_plan` nhận là nhiều ý
  ("cần ai đồng ý" không có trong danh sách từ hỏi); giữ nguyên, không chỉnh bộ nhận diện theo bộ đo.
- **Đo D29** (commit `f217189`, 2026-10-20; dấu vân tay khớp, `gpt-5.6-sol`; mỗi bộ 1 lượt):

  | Bộ | Đồ thị bật (D29) | Pipeline (`USE_GRAPH=0`) | Ghi chú |
  |---|---|---|---|
  | `golden_multistep_v2` hoàn thành đúng | **7/10** (42 phút, 49 gọi, 233k) | 1/10 (14 phút, 23 gọi, 130k) | 5 câu tính hai ý: bật 4/5 (V05 trượt), tắt 0/5 |
  | `golden_multistep` hoàn thành đúng | 8/10 (27 phút, 39 gọi, 187k) | (D27: 6, 7) | lượt trước D29: 7, 6, 8 |
  | `golden_tools` | tool/calc/ask-back 100%, **`tool_not_misused` 3/3**, chặn nhầm 0; `decline_correct` 5/6 | — | D06 đi đường một ý (không đổi): bộ chọn tool lần này không chắc "cho vay" → hỏi lại thay vì từ chối (dao động Pha 2) |

  Kiểm tra rò rỉ: 0 ca ở cả 3 bộ bật. Ca trượt v2: V02 (lượt tra Điều 360 bị loại vì trích không nguyên văn), V05 (bộ
  chọn tool không nhận "nghỉ phép năm" là `lao_dong.leave` ở cả hai chế độ → không hỏi lại), V09 (không được nhận là
  nhiều ý, như đã ghi). Multistep cũ trượt MS01 (planner chỉ tách 1 ý, không tool), MS06 (trích không nguyên văn).

### D30. Model dự phòng Groq (chủ dự án đề xuất, 2026-10-20)
- Mục đích: chỉ để hệ thống vẫn chạy khi model chính (`gpt-5.6-sol`) hết token hoặc lỗi; không cần chất lượng ngang
  model chính, nên **không đo trên bộ eval** (mọi số liệu đánh giá vẫn là của `gpt-5.6-sol`).
- `ChatRequest.model`: `"sol"` (mặc định) | `"groq"` (giá trị khác → 422). Dùng adapter `llm/groq.py` có sẵn từ Pha 0
  (`openai/gpt-oss-20b`, khóa `GROQ_API_KEY` trong `be/.env`). Đổi theo từng request dưới `_lock`; **không tự chuyển** khi
  model chính lỗi (người dùng chọn). Phản hồi có `model` = model thật đã trả lời.
- Giao diện: ô chọn model cạnh nút gửi; cảnh báo "đừng nhập thông tin cá nhân" chuyển thành biểu tượng ⓘ (theo ý chủ
  dự án) và nói thêm câu hỏi được gửi tới dịch vụ AI bên ngoài; thẻ lỗi 502 gợi ý đổi model.
- Lưu ý dữ liệu: chọn Groq thì câu hỏi được gửi tới Groq (dịch vụ đã dùng ở baseline Pha 0).

## 2026-10-20 — Phạm vi kết thúc đồ án

### D31. Bỏ Phần D, F, G; Phần I không làm
- **Bỏ Phần D (MongoDB).** Hệ quả: lịch sử hội thoại chỉ lưu trong trình duyệt (`localStorage`, mất khi xóa dữ liệu
  trình duyệt hoặc đổi máy); checkpoint LangGraph trong RAM (`InMemorySaver`) nên câu đang chờ hỏi lại **mất khi khởi
  động lại server**; không có danh sách hội thoại phía server (E4 chỉ còn cảnh báo ⓘ).
- **Bỏ Phần F** (chưa mục nào trong `approvals.md` được duyệt) và **Phần G** (lĩnh vực mới cần rule được duyệt trước).
- **Phần I (biểu mẫu):** chỉ thị đặt điều kiện `LÀM_PHẦN_I = CÓ` và `FORM-MAP = ĐÃ DUYỆT`; hai công tắc gửi đến vẫn để
  trống (`[CÓ hoặc KHÔNG]`, `[ĐÃ DUYỆT hoặc CHƯA DUYỆT]`) → coi là không đạt, không làm. Dữ liệu mẫu trắng vẫn ở
  `DATA/legal_forms` (commit `e71c0c8`), chưa index; collection luật không bị đụng tới.
- Các mục tối ưu đã phát hiện ghi vào `future_work.md` theo thứ tự ưu tiên, không làm trong đồ án.

## 2026-10-21 — Sau bản `final` (nhánh `post-final`, tag `final` giữ nguyên)

### D32. Câu hỏi nêu Điều không tồn tại
- Lỗi chủ dự án phát hiện khi thử tay (câu bẫy "Theo Điều 999 Bộ luật Lao động thì người lao động được gì?"): hệ thống
  trả nội dung Điều 112 như thể trả lời Điều 999. Không bịa số (mọi trích dẫn nguyên văn), nhưng **không nói tiền đề sai**:
  truy xuất theo nghĩa bỏ qua số Điều; validator chỉ kiểm câu trả lời, không kiểm câu hỏi.
- Sửa (code, không LLM): khi khởi động, `QdrantStore.articles_by_doc()` đọc danh sách Điều của 142 văn bản đã index
  (0,4 giây, chỉ payload). Node `route` dùng `validator.checks.unknown_articles`: đọc số Điều trong câu hỏi (bộ đọc D25 b),
  xác định văn bản được nhắc (`rag.doc_names.mentioned_docs`: tên/bí danh trong danh mục hoặc số hiệu "145/2020"); Điều
  không có trong văn bản đó (hoặc trong mọi văn bản nếu không nêu văn bản) → trả lời ngay "Dữ liệu không có Điều N của
  <văn bản> (văn bản này có từ Điều a đến Điều b)", trạng thái `insufficient_context`, bước `reference_check`, không tra cứu.
  Không đọc được danh sách Điều thì bỏ qua kiểm tra (chat vẫn chạy).
- Kiểm tra: test offline 122/122 (cả chiều không chặn nhầm: Điều 112 BLLĐ, "Điều 300" không nêu văn bản vì BLDS có, Điều 46
  NĐ 145/2020, câu có "30 ngày"); thử thật: Điều 999 BLLĐ, Điều 300 BLLĐ, Điều 999 → báo không có (2,5 giây khi đã nạp
  model); Điều 112 BLLĐ → tra cứu bình thường. **Không chạy lại eval**; số liệu ở `final_report_notes.md` là của bản `final`.
- Phát hiện phụ: chỉ 3/151 văn bản có tên chính thức trong `official_doc_names.json` (D8); 148 văn bản còn lại hiển thị
  mã file (ví dụ `56_2026_TT-BXD_713655`). Ghi vào `future_work.md`.

## 2026-10-21 → 24/10 — Các quyết định tiếp theo (ghi lại 24/10)

### D33. Phần I biểu mẫu: A + B2 và công tắc `FORMS_ENABLED`
- Chủ dự án chọn A (loại 14 đoạn "mục lục" khỏi index, giữ trong dữ liệu gốc) và B2 (Thông tư 11/2022 Mẫu 02 giữ 2 nguồn,
  cả hai cảnh báo cắt mảnh). Biểu mẫu nằm sau `FORMS_ENABLED` (mặc định 0). Chi tiết: `approvals.md` FM1, `form_map.md`.

### D34. Pha 8 (tìm theo nhu cầu, bản đọc, tải Word) và gỡ phần điền
- Pha 8 thêm catalog Word đối chiếu SHA256, bản đọc, tải file gốc; phần điền thử bị gỡ theo yêu cầu (23/10,
  `phase8_filling.md`). Lý do giữ "không điền, không soạn": quyền riêng tư, trách nhiệm pháp lý, `generation_ready=false`.

### D35. Hiểu câu hỏi (Pha QU)
- Chủ dự án đồng ý dùng kỹ thuật query translation (23/10): Q1–Q5 sau `QU_ENABLED` / `QU_MULTIQUERY` (mặc định 0); không
  dùng HyDE. Chủ dự án bật `QU_ENABLED=1` trên máy dev (23/10); mặc định code chờ hồi quy đầu-cuối. Chi tiết: chương B.

### D36. Mở rộng biểu mẫu và mẫu tham khảo của bên thứ ba (24/10)
- Chủ dự án cho phép triển khai phương án A (trợ lý mẫu) và thu thập mẫu; với nhu cầu không có mẫu chính thức, cho phép
  lấy từ bên thứ ba uy tín (LuatVietnam, Thư Viện Pháp Luật, báo pháp luật…). Thực hiện: sửa tên mẫu, `forms/guide.py`,
  1 mẫu chính thức (23-DS) + 9 mẫu LuatVietnam, sổ nguồn `DATA/legal_forms/extra/sources.json`. Ràng buộc tự đặt: nhãn
  "mẫu tham khảo của bên thứ ba, không bắt buộc" ở mọi câu trả lời; tôn trọng robots/chặn truy cập (TVPL trả 403 → không
  dùng); trang HTML đầy đủ không đưa lên Git.

### D37. Đóng Pha 8 (tag `phase8-done`)
- Bộ chấm `run_forms` chấp nhận kiểu trả lời của Pha 8 cho cùng ý định; **kỳ vọng trong `golden_forms*.json` không sửa**.
  "Cảnh báo cắt mảnh ở đầu" chỉ đòi khi mẫu hiển thị là bản cắt mảnh (mở Word đầy đủ thì cảnh báo đó sai). HF02, HF06 bị
  xem trước khi sửa → không còn held-out độc lập. Kết quả: `phase8_results.md`.

### D38. Hybrid search, ColBERT phương án B
- Chủ dự án quyết định thêm hybrid search (24/10): dense + sparse BGE-M3 gộp RRF trong Qdrant, collection riêng
  `legal_chunks_hybrid` (không ghi `legal_chunks`), công tắc `HYBRID_ENABLED` (mặc định 0). ColBERT/multi-vector: đánh giá
  là tầng chấm lại (không thay dense); chọn **phương án B** — đo hybrid trước, làm ColBERT sau, chưa thực thi.

### D39. Rerank GPU từ xa (Kaggle) sau `RERANK_URL`, nạp sẵn model sau `PRELOAD_MODELS` (26–30/10)
- Chủ dự án đồng ý thử rerank trên GPU Kaggle (26/10). `RERANK_URL` (mặc định rỗng = tắt): `CrossEncoderReranker.score`
  gửi câu hỏi (dạng reranker nhận: đã viết lại / mở rộng thuật ngữ / từng ý) + nội dung ứng viên (≤20 đoạn luật, hoặc mô
  tả mẫu ≤800 ký tự) qua Cloudflare tunnel tới notebook `be/remote_rerank/` — **cùng model `bge-reranker-v2-m3`, FP16**.
  Bảo vệ bằng `RERANK_TOKEN` (Kaggle Secrets). Mọi lỗi (quá `RERANK_TIMEOUT_S`, mặc định 30 giây; HTTP ≠ 200; JSON/số
  lượng/điểm không hợp lệ) → chấm lại bằng CPU như cũ; log chỉ ghi loại lỗi. Model CPU luôn được nạp.
- Lần gọi GPU đầu từng quá 10 giây (khởi động GPU) → notebook chấm thử một cặp ngay sau khi nạp model; thời gian chờ mặc
  định nâng 10 → 30 giây (Kaggle tắt hẳn vẫn chuyển CPU sau ~1 giây vì tunnel trả lỗi ngay).
- Kiểm nhanh 3 câu golden (chưa đủ bằng chứng): 2 câu Top 5 trùng tập và thứ tự, lệch điểm tối đa 4,9e-4 và 1,29e-3;
  rerank 90–127 s → ~1,4 s. Còn phải so đủ 47 câu + ngưỡng biểu mẫu 0,3 trước khi đưa số vào báo cáo.
- `PRELOAD_MODELS=1` (mặc định 0): nạp model/pipeline khi khởi động backend (luồng nền), câu đầu không chờ ~70 giây.
- Kaggle chỉ cho demo/thử nghiệm (phiên giới hạn, URL đổi mỗi lần, cần mạng); bản nộp và số đo cũ vẫn là CPU.
