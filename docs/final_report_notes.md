# Ghi chú cho báo cáo đồ án

- **Tính pháp lý:** các kết luận pháp lý của Pha 2b (công thức, bảng ánh xạ, ngoại lệ, tên văn bản chính thức) do một
  trợ lý AI đối chiếu sơ bộ với nguồn thứ cấp ngày 2026-10-19, **không phải luật sư**; **chưa có chuyên gia pháp lý xác
  nhận**. Hệ thống không thay thế tư vấn pháp lý.
- **Model:** dịch vụ trung gian, model cấu hình `gpt-5.6-sol`; model thật có thể đổi (đoạn "Hạn chế" trong
  `docs/decisions.md`, D17). Mỗi số liệu eval ghi `served_models` và dấu vân tay.
- **Đo lường:** số in-sample (bộ đã dùng để chỉnh) và held-out được báo riêng; held-out chia nhóm chính / `needs_review`
  (D19). Kết quả dao động giữa các lần chạy dù nhiệt độ 0.
- **Phạm vi:** việc chưa làm và điều kiện để làm: `docs/future_work.md`.
