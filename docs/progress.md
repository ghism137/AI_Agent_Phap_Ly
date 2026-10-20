# Tiến độ

Kế hoạch: `docs/agent_plan.md` (Pha 0–2), `docs/agent_plan_full.md` (Phần B–H). Quyết định: `docs/decisions.md`.
Không push; nhánh và tag chỉ ở máy. Bản an toàn: tag `stable-before-agent` = `d2a8d36` (`mainV3`).

| Pha / Phần | Nội dung | Nhánh | Commit cuối | Tag | Trạng thái |
|---|---|---|---|---|---|
| Pha 0 | Baseline, bộ câu hỏi vàng, eval | `phase-0` | `8ff045f` | `phase0-ok` | Xong |
| Pha 1 | Viết lại câu nối tiếp | `phase-1` | `f44415a` | `phase1-ok` | Xong |
| Pha 2 | Tool calling + Rule Engine, model fingerprint, tối ưu nhánh tool (C9) | `phase-2` | `75c5356` | `phase2-ok` | Xong (chờ duyệt đóng) |
| Pha 2b | Gói gọn tài liệu pháp lý, tên văn bản chính thức (`doc_title`), không đổi rule | `phase-3` | `f1c2b3c` | `phase2b-ok` | Xong |
| Phần B (Pha 3) | Legal Validator | `phase-3` | (tag) | `phase3-ok` | Xong (eval đo trên `07844ae`, sửa sau đo ở `c09a296`) |
| Pha 3b (Phần I) | Hỗ trợ điền biểu mẫu (collection riêng) | — | — | — | Mẫu trắng đã commit `e71c0c8` (chưa index); làm sau Phần G, trước Phần H |
| Phần C (Pha 4) | Agent LangGraph (`USE_GRAPH`, mặc định tắt) | `phase-4` | (tag) | `phase4-ok`, `phase4-ok2` | Xong; sửa sau duyệt D25, đo D26–D27; chưa đạt điều kiện bật mặc định |
| Phần D (Pha 5) | MongoDB hội thoại/trace | `phase-5` | — | — | Chưa làm |
| Phần E (Pha 7) | Frontend cho agent | `phase-7` | — | — | Chưa làm |
| Phần F (Pha 2b rules) | Sửa rule, chỉ mục `APPROVED` trong `docs/approvals.md` | `phase-2b-rules` | — | — | Chờ duyệt pháp lý |
| Phần G (Pha 6) | Mở rộng lĩnh vực | `phase-6-<tên>` | — | — | Chưa làm |
| Phần H | Kết thúc, eval cuối | — | — | — | Chưa làm |

## Nhật ký
- 2026-10-19: tạo file; gắn tag `phase0-ok`, `phase1-ok`, `phase2-ok`, `phase2b-ok`; bắt đầu Phần B.
- 2026-10-19: xong Phần B (validator, kiểm tra từng trích dẫn, đọc "\n" dạng chữ trong câu trích, chỉ số mới, held-out
  validator). Eval cuối 5 bộ một lần. `golden_heldout_validator.json` nay là "đã xem" (sửa V10, D21): cần bộ mới trước
  lượt đo sau. Chủ dự án cho phép sang Phần C ngay sau báo cáo Phần B.
- 2026-10-20: xong Phần C (agent LangGraph 1.2.12, hỏi lại bằng `interrupt`/`thread_id`, planner, ghép bằng code).
  Đo bộ con bật/tắt đồ thị cùng buổi (D24). Dùng held-out validator **v2** (`golden_heldout_validator_v2.json`); v1 đã
  "đã xem". `USE_GRAPH` để tắt mặc định, chờ chủ dự án quyết. Thứ tự tiếp: Phần E → D (có thể bỏ) → I → H; F/G chỉ
  khi có mục `APPROVED`.
- 2026-10-20: sửa sau duyệt Phần C (D25: không lọt văn bản bị chặn + `final_check`, bộ đọc Điều/Khoản, chữ lạ, planner
  chỉ cho câu nhiều ý). Đo lại (D26, D27): không rò rỉ, tools 100%, held-out v2 không chặn nhầm; multistep TB 7,0/10 (bật)
  so với 6,5/10 (tắt), chưa đạt ngưỡng 9/10 → `USE_GRAPH` tắt. Tag `phase4-ok2`. Chờ chủ dự án.
