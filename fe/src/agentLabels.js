/** Nhãn tiếng Việt cho các bước của agent (node LangGraph, xem docs/graph.md). */
export const NODE_LABELS = {
  rewrite: 'Hiểu câu hỏi',
  route: 'Phân loại câu hỏi',
  chitchat: 'Chào hỏi',
  split: 'Tách các ý của câu hỏi',
  tool: 'Tính bằng quy tắc pháp lý',
  ask_user: 'Nhận dữ kiện bổ sung',
  plan: 'Lập kế hoạch tra cứu',
  execute: 'Tra cứu',
  retrieve: 'Tra cứu',
  retrieve_again: 'Tra cứu lại',
  retrieve_related: 'Tra cứu câu gần nhất',
  clarify: 'Gợi ý làm rõ câu hỏi',
  check: 'Kiểm tra kết quả tra cứu',
  synthesize: 'Ghép câu trả lời',
  final_check: 'Kiểm tra căn cứ lần cuối',
  reference_check: 'Kiểm tra số Điều được hỏi',
  form_lookup: 'Tra biểu mẫu',
  understand: 'Phân tích câu hỏi'
}

const DEFAULT_TEXT = 'Trợ lý đang đối soát cơ sở dữ liệu luật...'

/** Dòng tiến trình từ sự kiện SSE gần nhất: "Đang tra cứu: <ý con>…" hoặc "Xong: <bước>". */
export function progressText(events) {
  const last = events[events.length - 1]
  if (!last) return DEFAULT_TEXT
  const label = NODE_LABELS[last.node] || last.node
  if (last.phase === 'start') return `Đang ${label.toLowerCase()}${last.detail ? `: ${last.detail}` : ''}…`
  return `Xong: ${label}. Đang xử lý tiếp…`
}
