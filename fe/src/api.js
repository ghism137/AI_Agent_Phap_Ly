/**
 * src/api.js
 * Quản lý toàn bộ lời gọi API của hệ thống "Trợ lý Luật Lao động".
 * Hỗ trợ chuyển đổi mượt mà giữa chế độ MOCK và BACKEND THỰC TẾ qua biến môi trường.
 */

import { MOCK_KNOWLEDGE_BASE, DEFAULT_MOCK_ANSWER } from './mockData'

const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true' || import.meta.env.VITE_USE_MOCK === true
const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '')

/**
 * Trợ giúp tạo độ trễ ngẫu nhiên (1.0s - 1.8s) để mô phỏng thời gian xử lý RAG chân thực
 */
const delay = (ms = 1200) => new Promise((resolve) => setTimeout(resolve, ms))

/**
 * Helper chuẩn hóa lỗi từ backend format { detail: { message } } hoặc các biến thể
 */
function extractErrorMessage(errorData, fallbackText = 'Đã xảy ra lỗi không xác định') {
  if (!errorData) return fallbackText
  if (typeof errorData === 'string') return errorData
  if (errorData.detail) {
    if (typeof errorData.detail === 'object' && errorData.detail.message) {
      return errorData.detail.message
    }
    if (typeof errorData.detail === 'string') {
      return errorData.detail
    }
  }
  if (errorData.message) return errorData.message
  return fallbackText
}

/**
 * 1. API: Kiểm tra trạng thái Backend
 * GET /api/health
 * Trả về: { status: "ok" | "error", checks: { [key: string]: boolean } }
 */
export async function checkHealth() {
  if (USE_MOCK) {
    await delay(350)
    // Mock health response
    return {
      status: 'ok',
      service: 'labor-law-rag-agent',
      checks: {
        database: true,
        vector_index: true,
        gemini_api: true,
        retriever: true
      },
      message: 'Hệ thống sẵn sàng phục vụ tra cứu'
    }
  }

  try {
    const res = await fetch(`${API_URL}/api/health`, {
      method: 'GET',
      headers: {
        Accept: 'application/json'
      }
    })

    if (!res.ok) {
      const errorJson = await res.json().catch(() => null)
      const message = extractErrorMessage(errorJson, `Lỗi kiểm tra dịch vụ (${res.status})`)
      return {
        status: 'error',
        checks: errorJson?.checks || { backend: false },
        message
      }
    }

    const data = await res.json()
    return {
      status: data.status || 'ok',
      checks: data.checks || { backend: true, vector_index: true },
      message: data.message || 'Hệ thống hoạt động tốt'
    }
  } catch (err) {
    return {
      status: 'error',
      checks: { network: false },
      message: err.message || 'Không thể kết nối đến máy chủ backend'
    }
  }
}

/**
 * 2. API: Lấy thông tin RAG Vector Index
 * GET /api/index-info
 * Trả về: { chunk_count, article_count, embedding_dimension, distance_metric, ... }
 */
export async function getIndexInfo() {
  if (USE_MOCK) {
    await delay(500)
    return {
      status: 'ready',
      corpus_name: 'Dữ liệu pháp điển & Luật Lao động Việt Nam',
      article_count: 1662,
      chunk_count: 3301,
      embedding_dimension: 768,
      distance_metric: 'cosine',
      embedding_model: 'truro7/vn-law-embedding',
      rerank_model: 'BAAI/bge-reranker-v2-m3',
      generator_model: 'gemini-3.5-flash-lite',
      active_pointer: 'legal_data/vectorstore_versions/current.json',
      retrieval_accuracy: '100% (8/8 in-domain)',
      last_updated: '2026-09-28T08:30:00+07:00'
    }
  }

  try {
    const res = await fetch(`${API_URL}/api/index-info`, {
      method: 'GET',
      headers: {
        Accept: 'application/json'
      }
    })

    if (!res.ok) {
      const errorJson = await res.json().catch(() => null)
      const message = extractErrorMessage(errorJson, `Không thể lấy thông tin index (${res.status})`)
      throw new Error(message)
    }

    return await res.json()
  } catch (err) {
    throw new Error(err.message || 'Lỗi khi truy vấn thông tin chỉ mục RAG')
  }
}

/**
 * 3. API: Gửi câu hỏi pháp lý cho agent
 * POST /api/chat/stream (SSE: sự kiện `step` cho từng bước, `done` là câu trả lời, `error` là lỗi máy chủ).
 * Luồng SSE lỗi đường truyền hoặc máy chủ chưa có endpoint → gọi lại POST /api/chat (dự phòng, E2).
 * Payload: { message, history, thread_id } — thread_id = id cuộc trò chuyện, để trả lời câu hỏi lại chạy tiếp đúng chỗ.
 * Trả về: { answer, sources, status, steps, threadId, waitingForUser, tool, missingFields, declineReason }
 */
export async function sendChatMessage(question, conversationHistory = [], { threadId, onStep, model = 'sol' } = {}) {
  const trimmed = question?.trim() || ''

  // === MÔ PHỎNG LỖI MOCK (Error simulation trigger) ===
  // Người dùng có thể gõ các lệnh sau vào ô chat để test giao diện lỗi:
  // /lỗi502, /lỗi503, /lỗi400, /lỗi429, /lỗi500, /error
  if (USE_MOCK) {
    await delay(1200)

    const lower = trimmed.toLowerCase()
    if (lower === '/lỗi502' || lower === '/error502') {
      const err = new Error('Máy chủ upstream quá tải hoặc gặp sự cố Gateway (502 Bad Gateway)')
      err.status = 502
      err.detail = { message: 'Máy chủ upstream quá tải hoặc gặp sự cố Gateway (502 Bad Gateway)' }
      throw err
    }
    if (lower === '/lỗi503' || lower === '/error503') {
      const err = new Error('Dịch vụ RAG AI đang bảo trì đột xuất, vui lòng thử lại sau vài phút (503 Service Unavailable)')
      err.status = 503
      err.detail = { message: 'Dịch vụ RAG AI đang bảo trì đột xuất, vui lòng thử lại sau vài phút (503 Service Unavailable)' }
      throw err
    }
    if (lower === '/lỗi400' || lower === '/error400') {
      const err = new Error('Yêu cầu không hợp lệ hoặc câu hỏi vi phạm chính sách kiểm duyệt (400 Bad Request)')
      err.status = 400
      err.detail = { message: 'Yêu cầu không hợp lệ hoặc câu hỏi vi phạm chính sách kiểm duyệt (400 Bad Request)' }
      throw err
    }
    if (lower === '/lỗi429' || lower === '/error429') {
      const err = new Error('Hệ thống đang tiếp nhận quá nhiều yêu cầu đồng thời, vui lòng chờ trong giây lát (429 Too Many Requests)')
      err.status = 429
      err.detail = { message: 'Hệ thống đang tiếp nhận quá nhiều yêu cầu đồng thời, vui lòng chờ trong giây lát (429 Too Many Requests)' }
      throw err
    }
    if (lower === '/lỗi500' || lower === '/error' || lower === '/loi') {
      const err = new Error('Lỗi nội bộ khi khởi tạo pipeline truy hồi RAG (500 Internal Server Error)')
      err.status = 500
      err.detail = { message: 'Lỗi nội bộ khi khởi tạo pipeline truy hồi RAG (500 Internal Server Error)' }
      throw err
    }

    // Tìm câu trả lời mock phù hợp theo từ khóa
    const matched = MOCK_KNOWLEDGE_BASE.find((item) =>
      item.keywords.some((kw) => lower.includes(kw))
    )

    if (matched) {
      return {
        answer: matched.answer,
        sources: matched.sources
      }
    }

    return DEFAULT_MOCK_ANSWER(trimmed)
  }

  // Chỉ gửi vài lượt gần nhất, bỏ tin nhắn lỗi/rỗng; backend sẽ viết lại câu hỏi nối tiếp.
  const history = conversationHistory
    .filter((m) => (m.role === 'user' || m.role === 'assistant') && m.content && !m.error)
    .slice(-6)
    .map((m) => ({ role: m.role, content: m.content }))
  const body = JSON.stringify({ message: trimmed, history, thread_id: threadId || null, model })
  try {
    let data
    try {
      data = await streamChat(body, onStep)
    } catch (err) {
      if (!err.fallback) throw err
      console.warn('SSE không dùng được, chuyển sang /api/chat:', err.message)
      data = await postChat(body)
    }
    return normalize(data)
  } catch (err) {
    if (err.detail) throw err
    const friendlyError = new Error(err.message || 'Không thể kết nối đến máy chủ API')
    friendlyError.status = err.status || 500
    friendlyError.detail = { message: friendlyError.message }
    throw friendlyError
  }
}

function httpError(status, json, fallbackText) {
  const err = new Error(extractErrorMessage(json, fallbackText))
  err.status = status
  err.detail = json?.detail || { message: err.message }
  return err
}

async function postChat(body) {
  const res = await fetch(`${API_URL}/api/chat`, {
    method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body
  })
  if (!res.ok) throw httpError(res.status, await res.json().catch(() => null), `Lỗi máy chủ (${res.status} ${res.statusText})`)
  return res.json()
}

/** Đọc luồng SSE từ fetch (EventSource không gửi được POST). Lỗi đường truyền → err.fallback = true. */
async function streamChat(body, onStep) {
  let res
  try {
    res = await fetch(`${API_URL}/api/chat/stream`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' }, body
    })
  } catch (err) {
    throw Object.assign(new Error(err.message), { fallback: true })
  }
  if (res.status === 404 || res.status === 405 || !res.body) throw Object.assign(new Error(`SSE ${res.status}`), { fallback: true })
  if (!res.ok) throw httpError(res.status, await res.json().catch(() => null), `Lỗi máy chủ (${res.status})`)
  const reader = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  try {
    for (;;) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      let cut
      while ((cut = buffer.indexOf('\n\n')) >= 0) {
        const raw = buffer.slice(0, cut)
        buffer = buffer.slice(cut + 2)
        const event = /^event: (.*)$/m.exec(raw)?.[1] || 'message'
        const data = JSON.parse(raw.split('\n').filter((l) => l.startsWith('data: ')).map((l) => l.slice(6)).join('\n') || 'null')
        if (event === 'step') onStep?.(data)
        else if (event === 'done') return data
        else if (event === 'error') throw httpError(data?.status || 500, { detail: data }, 'Lỗi máy chủ')
      }
    }
  } catch (err) {
    if (err.detail) throw err
    throw Object.assign(new Error(err.message), { fallback: true })
  }
  throw Object.assign(new Error('Luồng SSE bị ngắt trước khi có câu trả lời'), { fallback: true })
}

/** Chuẩn hóa phản hồi backend (cũ hoặc mới) về một dạng cho giao diện. */
function normalize(data) {
  return {
    answer: data.answer || data.content || data.response || 'Không nhận được nội dung trả lời từ AI.',
    sources: Array.isArray(data.sources) ? data.sources : [],
    status: data.status || null,
    steps: Array.isArray(data.steps) ? data.steps : [],
    threadId: data.thread_id || null,
    waitingForUser: Boolean(data.waiting_for_user),
    tool: data.tool || null,
    missingFields: Array.isArray(data.missing_fields) ? data.missing_fields : [],
    declineReason: data.decline_reason || null,
    form: data.form || null, // Phần I: biểu mẫu (checklist)
    model: data.model || null // model thật đã trả lời (backend báo)
  }
}
