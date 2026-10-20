import { useState, useRef, useEffect, useCallback } from 'react'
import { ArrowUp, Info } from 'lucide-react'
import '../agent.css'

const PRIVACY_NOTE = 'Bản thử nghiệm phục vụ đồ án: đừng nhập thông tin cá nhân (họ tên, CCCD, địa chỉ, số điện thoại). '
  + 'Câu hỏi được gửi tới dịch vụ AI bên ngoài để trả lời.'

export function Composer({ onSend, isLoading, model = 'sol', onModelChange }) {
  const [input, setInput] = useState('')
  const textareaRef = useRef(null)

  // Tự động co giãn chiều cao textarea theo nội dung nhập
  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.height = 'auto'
    const newHeight = Math.min(el.scrollHeight, 200) // Tối đa 200px
    el.style.height = `${Math.max(newHeight, 44)}px`
  }, [input])

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      if (e.nativeEvent?.isComposing) return
      e.preventDefault()
      handleSubmit()
    }
  }

  const handleSubmit = useCallback(() => {
    const trimmed = input.trim()
    if (!trimmed || isLoading) return
    onSend(trimmed)
    setInput('')
    if (textareaRef.current) {
      textareaRef.current.style.height = '44px'
    }
  }, [input, isLoading, onSend])

  return (
    <div className="composer-container">
      <div className="composer-box">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Hỏi về quy định lao động, điều khoản hợp đồng, BHXH... (Enter để gửi)"
          rows={1}
          className="composer-textarea"
          disabled={isLoading}
          aria-label="Khung nhập câu hỏi pháp lý"
        />

        <div className="composer-actions">
          {onModelChange && (
            <select
              className="model-select"
              value={model}
              onChange={(e) => onModelChange(e.target.value)}
              disabled={isLoading}
              aria-label="Chọn model trả lời"
              title="Model trả lời câu hỏi"
            >
              <option value="sol">GPT-5.6 Sol (chính)</option>
              <option value="groq">GPT-OSS 20B (Groq, dự phòng)</option>
            </select>
          )}
          <span className="privacy-info" tabIndex={0} role="img" aria-label={PRIVACY_NOTE} title={PRIVACY_NOTE}>
            <Info size={16} />
          </span>
          <button
            type="button"
            onClick={handleSubmit}
            disabled={!input.trim() || isLoading}
            className="composer-send-btn"
            title={isLoading ? 'Đang phân tích...' : 'Gửi câu hỏi (Enter)'}
            aria-label="Gửi câu hỏi"
          >
            {isLoading ? (
              <span className="composer-spinner" />
            ) : (
              <ArrowUp size={18} strokeWidth={2.4} />
            )}
          </button>
        </div>
      </div>

      <div className="composer-footer">
        <span className="composer-disclaimer">
          Nội dung mang tính tham khảo, không thay thế tư vấn pháp lý.
        </span>
      </div>
    </div>
  )
}
