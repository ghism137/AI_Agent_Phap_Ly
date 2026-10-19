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
