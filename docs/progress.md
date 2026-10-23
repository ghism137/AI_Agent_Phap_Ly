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
| Pha 3b (Phần I) | Hỗ trợ điền biểu mẫu | — | — | — | Không làm (D31: công tắc chưa điền); mẫu trắng ở `e71c0c8`, chưa index |
| Phần C (Pha 4) | Agent LangGraph (`USE_GRAPH`, mặc định tắt) | `phase-4` | (tag) | `phase4-ok`, `phase4-ok2` | Xong; sửa sau duyệt D25, đo D26–D27; chưa đạt điều kiện bật mặc định |
| Phần D (Pha 5) | MongoDB hội thoại/trace | — | — | — | Bỏ (D31) |
| Phần E (Pha 7) | Frontend cho agent: SSE + dự phòng, `thread_id`, thẻ rule/hỏi lại/từ chối, tiến trình, chọn model (D30) | `phase-7` | `98c73f8` | `phase7-ok` | Xong; chủ dự án đã thử trên trình duyệt |
| Phần F (Pha 2b rules) | Sửa rule, chỉ mục `APPROVED` | — | — | — | Bỏ (D31): chưa mục nào được duyệt |
| Phần G (Pha 6) | Mở rộng lĩnh vực | — | — | — | Bỏ (D31) |
| Phần H | Eval cuối (8 bộ, một lượt), báo cáo, README, sao lưu | `phase-7` | (tag) | `final` | Xong; chưa push, chưa merge (chờ chủ dự án) |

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
- 2026-10-20: duyệt Pha 4 (D28: bật `USE_GRAPH` mặc định vì yêu cầu đồ án; điều kiện 9/10 giữ nguyên, không đạt).
  `golden_multistep_v2` + định tuyến từng ý (D29): v2 bật 7/10, tắt 1/10; `tool_not_misused` 100%. Phần E trên nhánh
  `phase-7`: `/api/chat/stream`, frontend agent; kịch bản demo `docs/demo_script.md`. Tiếp theo: D (có thể bỏ), I, H.
- 2026-10-20 — **Giai đoạn 1 xong** (đóng dấu Phần E): tag `phase7-ok` (`98c73f8`), bundle `../backup-phase7.bundle`;
  chạy lại 6 câu demo qua API thật (đều đúng), cập nhật `docs/demo_script.md`. D31: bỏ D, F, G; Phần I không làm.
  **Kế tiếp: giai đoạn 3 (Phần H, eval cuối)** — đóng băng code từ commit giai đoạn 1.
- 2026-10-20 20:35 — **Giai đoạn 3 (Phần H) đang chạy.** Code đóng băng ở `d7bfeb5` (nhánh `phase-7`); test offline đạt;
  Qdrant 13.196 điểm. Eval đầy đủ một lần, đồ thị bật, từng bộ một → `be/eval/results/final_<bộ>.json|.log` theo thứ
  tự: golden, golden_followup, golden_tools, golden_heldout, golden_heldout_validator, golden_heldout_validator_v2,
  golden_multistep, golden_multistep_v2. **Nếu gián đoạn:** chạy lại vòng lặp trong `be/` (bỏ qua bộ đã có `.json`):
  `run_eval --golden <bộ>.json --out final_<bộ>` cho 6 bộ đầu, `run_multistep --golden <bộ>.json --out final_<bộ>` cho
  2 bộ multistep; ghi rõ bộ nào chạy ở lượt nối tiếp. Sau đó: bảng số liệu (giai đoạn 3.4), giai đoạn 4.
- 2026-10-20 23:36 — **Giai đoạn 3 xong:** eval đầy đủ một lượt, không gián đoạn, code `d7bfeb5`, 8/8 bộ, dấu vân tay
  khớp, `gpt-5.6-sol`; 352 lượt gọi, 1,29M token vào, 2 giờ 56 phút. Bảng số liệu và so sánh: `docs/final_report_notes.md` §4.
- 2026-10-20 — **Giai đoạn 4 xong:** `final_report_notes.md`, README mới (bản cũ: `docs/README_cu.md`), `requirements.txt`
  ghim phiên bản. Vệ sinh repo: không có khóa thật trong cây làm việc hay lịch sử (file `.env` cũ ở `98a30a8` chỉ có giá
  trị rỗng; README cũ có khóa mẫu `gsk_xxx…`); `be/ingestion_output.json` (21 MB) đã commit từ trước, không bí mật.
  Tag `final`, bundle `../backup-final.bundle`. **Chưa push, chưa merge vào `mainV3`: chờ chủ dự án quyết.**
- 2026-10-21 — **Phần I (biểu mẫu) DỪNG ở bước 2 (index), chờ chủ dự án** (nhánh `post-final`, tag `before-forms` = `2d659ab`).
  Đã xong: kiểm tra Git (`final` = `phase-7` = `c3dbe55` không đổi); `docs/rollback_forms.md`; sao lưu index luật
  `..\backup-index-20261021\` (snapshot + `embeddings_output`, SHA256); checksum `legal_chunks` 13.196 / `46dc7fb2…dc2e7`;
  sửa file đệm vector (mỗi bộ dữ liệu một file, có checksum nội dung); mục 0 (`be/forms/parse.py`, ghép chặt,
  `docs/form_samples_check.md`: 22/22 cặp khớp, độ phủ theo mẫu 60% ghép / 36% mơ hồ / 4% không hướng dẫn; mẫu 03 Thông tư
  11/2022 lấy được số); FORM-MAP = APPROVED (FM1); bộ đo `golden_forms.json` (12) + `golden_forms_heldout.json` (8).
  **Dừng vì điều kiện 5:** `python -m forms.index --check` thấy **15 khóa trùng giữa các bản khác nội dung**: 14 khóa có
  thêm một đoạn "mục lục danh sách mẫu" (26–773 ký tự, Nghị định 374/2025 và 146/2018) và 1 mẫu lấy từ 2 nguồn bị cắt khác
  nhau (Thông tư 11/2022 Mẫu 02). **Không ghi gì vào index**: `legal_chunks` vẫn 13.196 / `46dc7fb2…`, `legal_forms` chưa
  tạo. Quy tắc tự động thử (độ dài + có "Mẫu số" khác) bắt nhầm 5 đoạn thật → không tự chọn. `FORMS_ENABLED` chưa có trong code.
- 2026-10-21 — **Phần I tiếp tục (A + B2 được duyệt).** Loại 14 đoạn mục lục (`form_map.md` §9), Thông tư 11/2022 Mẫu 02 giữ 2
  nguồn (`#02@full`, `#02@5c10d6e2`). Khôi phục thử snapshot vào `restore_check`: 13.196 điểm, checksum trùng; đã xóa.
  Index `legal_forms`: **198 điểm = kỳ vọng**, 156 khóa; `legal_chunks` không đổi sau mỗi bước. Đã có: `be/forms/`
  (parse, detect, lookup dense+rerank, answer bằng code, index), node `form_lookup` sau công tắc `FORMS_ENABLED`
  (**mặc định 0** đến khi đo xong), `validate_form`, trường `form` ở API, thẻ checklist ở frontend, `eval/run_forms.py`.
  `form_not_misused` ngoại tuyến **139/139**. Test offline 130/130. **Đang đo** (nền): `p8_golden_forms*`, hồi quy
  `p8_{golden,golden_tools,golden_heldout_validator_v2}_forms{1,0}` trong `be/eval/results/`. Nếu gián đoạn: chạy lại vòng
  lặp (bỏ qua bộ đã có `.json`). Sau đo: bật mặc định nếu đạt, phụ lục báo cáo, README, demo, tag `phase8-ok`, bundle.
- 2026-10-21 — **Phần I xong, tag `phase8-ok`.** golden_forms 12/12 đúng loại (validator_ok 11/12: GF06 bị chặn ở đường
  luật), held-out 8/8 đúng loại, key 4/5 (HF02). Hồi quy citation tổng 25/29 cả khi bật lẫn tắt (final 26/29); node mẫu
  không chạy ở câu luật nào. **`FORMS_ENABLED` vẫn mặc định 0** vì còn 2 kiểm tra chưa đạt; phụ lục trong
  `final_report_notes.md`, demo F1–F5 trong `demo_script.md`. Bundle `../backup-phase8.bundle`. Chưa push, chưa merge.
- 2026-10-23 — **Pha 8** (commit `65e869d`): tìm mẫu theo tên/nhu cầu, bản đọc Word đầy đủ, sao chép, tải Word gốc kiểm
  SHA256 (63 file "Mẫu số…"); phần điền thử đã gỡ. Sửa nhận diện biểu mẫu ("mẫu đề nghị", "làm/viết đơn", lỗi "hộ trợ",
  từ chối "viết đơn giúp"). `docs/han_che.md` (khả năng và hạn chế) liên kết từ README.
- 2026-10-23 — **Pha QU** (nhánh `query-understanding`, từ `before-qu`): Q1 tra thẳng Điều, Q2 thuật ngữ, Q3 nhận hỏi mẫu
  (bậc thang, dev 39/40, bắt nhầm 0/139), Q4 chủ đề ngoài dữ liệu, Q5 multi-query + RRF; node `understand`; công tắc
  `QU_ENABLED`/`QU_MULTIQUERY` (mặc định 0, máy dev bật QU). Độ phủ Điều bản dense: 43/45. Hồi quy đầu-cuối chưa chạy.
- 2026-10-24 — `AGENTS.md` viết lại cho agent lập trình; tạo `STATE.md` (trạng thái hiện tại).
- 2026-10-24 — **Mở rộng và đóng Pha 8** (tag `phase8-done`): sửa tên mẫu (65 + 17), trợ lý mẫu (`forms/guide.py`), 1 mẫu
  chính thức + 9 mẫu tham khảo LuatVietnam (`DATA/legal_forms/extra/`), `legal_forms` 208 điểm; đo 3 bộ biểu mẫu: đúng loại
  32/32, đúng mẫu 22/22, validator 32/32. Bundle `../backup-phase8-done.bundle`.
- 2026-10-24 — **Hybrid search** (từ `before-hybrid`): code xong (`retrieval/hybrid.py`, `HYBRID_ENABLED` mặc định 0), bộ
  dev 15 câu bẫy số; đang dựng sparse cho `legal_chunks_hybrid` (~5 giờ CPU). ColBERT: phương án B (sau hybrid).
- 2026-10-24 — **Báo cáo tổng hợp** `docs/bao_cao_tong_hop.md` gộp các báo cáo rời; quyết định D33–D38 ghi vào `decisions_2.md`.
