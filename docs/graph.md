# Đồ thị agent (Pha 4, LangGraph 1.2.12)

Mã: `be/agent/` (`state.py`, `planner.py`, `nodes.py`, `graph.py`). Bật mặc định (D28); `USE_GRAPH=0` chạy pipeline một bước cũ.
Quyết định: `docs/decisions_2.md` (D22, D23, D28).

## Sơ đồ

Sinh tự động bằng `build_graph(...).get_graph().draw_mermaid()` (nét liền: cạnh cố định; nét đứt: cạnh có điều kiện).

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	rewrite(rewrite)
	route(route)
	understand(understand)
	chitchat(chitchat)
	split(split)
	tool(tool)
	ask_user(ask_user)
	plan(plan)
	execute(execute)
	check(check)
	synthesize(synthesize)
	final_check(final_check)
	form_lookup(form_lookup)
	__end__([<p>__end__</p>]):::last
	__start__ --> rewrite;
	ask_user --> tool;
	check -.-> execute;
	check -.-> synthesize;
	execute -.-> check;
	form_lookup -.-> __end__;
	form_lookup -.-> split;
	plan -.-> execute;
	plan -.-> synthesize;
	rewrite --> route;
	route -.-> __end__;
	route -.-> chitchat;
	route -.-> understand;
	split --> tool;
	synthesize --> final_check;
	tool -.-> ask_user;
	tool -.-> plan;
	understand -.-> __end__;
	understand -.-> form_lookup;
	understand -.-> split;
	chitchat --> __end__;
	final_check --> __end__;
	execute -.-> execute;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc
```

## Node (mỗi node bọc code đã có, không viết lại logic)

| Node | Bọc code | Việc |
|---|---|---|
| `rewrite` | `rag.reflection.rewrite_followup` (Pha 1) | Viết lại câu nối tiếp thành câu độc lập |
| `route` | `SemanticRouter` + `reflect_route` | Phân loại intent/domain; câu hỏi nêu Điều không có trong văn bản được nhắc (hoặc trong mọi văn bản) → trả lời ngay bằng code (bước `reference_check`), không tra cứu |
| `chitchat` | — | Câu chào cố định |
| `split` | `agent.planner` (code nhận câu nhiều ý; LLM + code kiểm tra) | Câu một ý: chính câu hỏi, không gọi LLM. Câu nhiều ý: LLM tách thành tối đa 3 ý con (D29) |
| `tool` | `RagPipeline.answer_with_tool` (Pha 2 + validator Pha 3) | Đưa **từng ý** vào bộ chọn tool (không đổi `tool_router`); ý đầu tiên có tool là phần tính bằng rule; khi tiếp tục sau hỏi lại chỉ chạy lại ý đó |
| `ask_user` | `langgraph.types.interrupt` | Dừng, chờ người dùng trả lời câu hỏi lại; tiếp tục bằng `Command(resume=...)` cùng `thread_id` |
| `plan` | — (code) | Mọi ý tool không nhận → một bước tra cứu; câu một ý đã có kết quả rule → không tra |
| `execute` | `RagPipeline.answer_with_rag` (RAG + validator) | Chạy một bước tra cứu; lặp đến hết kế hoạch hoặc quá thời gian |
| `check` | — (code) | Chưa có phần nào có căn cứ và không có kết quả tool: thêm một `retrieve_again` với cả câu hỏi |
| `synthesize` | — (code) | Ghép kết quả tool và các phần tra cứu đã qua validator; phần bị chặn/không có căn cứ chỉ thành một câu "chưa tìm thấy đủ căn cứ"; không gọi LLM |
| `final_check` | `validator.checks.validate_final` | Kiểm tra lại toàn văn đã ghép (số, tên văn bản, Điều/Khoản, chữ lạ) với mọi căn cứ của các phần; không qua → "chưa đủ căn cứ" + trích dẫn hợp lệ |
| `form_lookup` | `forms.answer.answer_for` + `validator.checks.validate_form` (Phần I, chỉ khi `FORMS_ENABLED=1`) | Câu hỏi biểu mẫu (từ khóa): trả lời bằng code từ `legal_forms` (mục cần điền, ô có/không có hướng dẫn, nguồn); "điền giúp" → từ chối; phụ lục → chưa hỗ trợ; không thấy mẫu → ghi chú rồi đi đường luật |

## Cạnh có điều kiện (quyết định bằng code, không bằng LLM)

- `route`: Điều được hỏi không tồn tại (D32) → kết thúc; intent `chitchat` → `chitchat`; còn lại → `split` → `tool` (D7, D29).
- `tool`: trạng thái `need_more_info` → `ask_user`; còn lại (kết quả, từ chối, hoặc không có tool) → `plan`.
- `plan`: có bước tra cứu → `execute`; không (rule đã trả lời đủ) → `synthesize`.
- `execute`: còn bước và chưa quá thời gian → `execute`; hết → `check`.
- `check`: vừa thêm `retrieve_again` → `execute`; còn lại → `synthesize` → `final_check` → kết thúc.

## Giới hạn

- Tối đa 4 bước làm việc (1 tool + 3 tra cứu, hoặc thêm 1 `retrieve_again` khi chưa có tra cứu nào có căn cứ).
- `recursion_limit = 30` (vượt → trạng thái `step_limit`); hạn giờ `AGENT_TIMEOUT_S` (mặc định 900 giây; mỗi tra cứu
  mất ~100 giây cho reranker trên CPU) → dừng tra cứu thêm, trả phần đã có và nói rõ.
- Checkpointer `InMemorySaver`: mỗi câu hỏi một luồng checkpoint riêng; `thread_id` của hội thoại chỉ trỏ tới luồng
  đang chờ trả lời. Khởi động lại server thì mất các câu đang chờ (lưu bền vững: Phần D).

## LangGraph mang lại gì cho dự án

- **Dừng giữa chừng và chạy tiếp** (`interrupt` + checkpointer): câu hỏi lại không cần frontend gửi lại toàn bộ ngữ
  cảnh; dữ kiện người dùng trả lời được ghép đúng vào bước tool đang chờ.
- **Vòng lặp và rẽ nhánh khai báo rõ** (conditional edges), có giới hạn số bước (`recursion_limit`) có sẵn.
- **Nhật ký từng bước** (`steps`) để giao diện hiển thị "đang tra…", "đang tính…" (Phần E).
- Sơ đồ sinh tự động từ mã, luôn khớp với hành vi thật.
