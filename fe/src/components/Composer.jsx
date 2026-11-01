import { useState, useRef, useEffect, useId } from 'react'
import { ArrowUp, Check, ChevronDown, Info } from 'lucide-react'
import '../agent.css'
import './composer.css'

const PRIVACY_NOTE = 'Bản thử nghiệm phục vụ đồ án: đừng nhập thông tin cá nhân (họ tên, CCCD, địa chỉ, số điện thoại). '
  + 'Câu hỏi được gửi tới dịch vụ AI bên ngoài để trả lời.'
const MODELS = [
  { value: 'sol', label: 'GPT-5.6 Sol', description: 'Model chính của trợ lý pháp luật.' },
  { value: 'groq', label: 'GPT-OSS 20B', description: 'Qua Groq · Dự phòng khi model chính không khả dụng.' }
]

export function Composer({ onSend, isLoading, model = 'sol', onModelChange }) {
  const [input, setInput] = useState('')
  const [menuOpen, setMenuOpen] = useState(false)
  const textareaRef = useRef(null)
  const pickerRef = useRef(null)
  const triggerRef = useRef(null)
  const menuId = useId()
  const disclaimerId = useId()
  const selectedModel = MODELS.find((item) => item.value === model) || MODELS[0]

  useEffect(() => {
    const el = textareaRef.current
    if (!el) return
    el.style.overflowY = 'hidden'
    el.style.height = 'auto'
    const contentHeight = el.scrollHeight
    el.style.height = Math.min(contentHeight, 200) + 'px'
    el.style.overflowY = contentHeight > 200 ? 'auto' : 'hidden'
  }, [input])

  useEffect(() => {
    if (!menuOpen || isLoading) return
    const picker = pickerRef.current
    picker?.querySelector('[aria-checked="true"]')?.focus()
    const closeOutside = (event) => {
      if (!picker?.contains(event.target)) setMenuOpen(false)
    }
    document.addEventListener('pointerdown', closeOutside)
    return () => document.removeEventListener('pointerdown', closeOutside)
  }, [menuOpen, isLoading])

  const handleSubmit = () => {
    const trimmed = input.trim()
    if (!trimmed || isLoading) return
    setMenuOpen(false)
    onSend(trimmed)
    setInput('')
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
  }

  const handleKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      if (event.nativeEvent?.isComposing) return
      event.preventDefault()
      handleSubmit()
    }
  }

  const closeMenu = () => {
    setMenuOpen(false)
    triggerRef.current?.focus()
  }

  const handleMenuKeyDown = (event) => {
    if (event.key === 'Escape') {
      event.preventDefault()
      event.stopPropagation()
      closeMenu()
      return
    }
    const items = [...pickerRef.current.querySelectorAll('[role="menuitemradio"]')]
    const index = items.indexOf(document.activeElement)
    let next
    if (event.key === 'ArrowDown') next = (index + 1) % items.length
    if (event.key === 'ArrowUp') next = (index - 1 + items.length) % items.length
    if (event.key === 'Home') next = 0
    if (event.key === 'End') next = items.length - 1
    if (next !== undefined) {
      event.preventDefault()
      items[next]?.focus()
    }
  }

  return (
    <div className="composer-container composer-refined">
      <div className="composer-box">
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(event) => setInput(event.target.value)}
          onKeyDown={handleKeyDown}
          placeholder=""
          rows={1}
          className="composer-textarea"
          disabled={isLoading}
          aria-label="Khung nhập câu hỏi pháp lý"
          aria-describedby={disclaimerId}
          aria-keyshortcuts="Enter"
        />
        <div className="composer-actions">
          <button
            type="button"
            onClick={handleSubmit}
            disabled={!input.trim() || isLoading}
            className="composer-send-btn"
            title={isLoading ? 'Đang phân tích...' : 'Gửi câu hỏi (Enter)'}
            aria-label={isLoading ? 'Đang chờ câu trả lời' : 'Gửi câu hỏi'}
          >
            <ArrowUp size={18} strokeWidth={2} aria-hidden="true" />
          </button>
        </div>
      </div>

      <div className="composer-footer">
        <span id={disclaimerId} className="composer-disclaimer">
          Nội dung mang tính tham khảo, không thay thế tư vấn pháp lý.
        </span>
        <div className="composer-footer-controls">
          <span className="privacy-info" tabIndex={0} role="img" aria-label={PRIVACY_NOTE} title={PRIVACY_NOTE}>
            <Info size={14} strokeWidth={2} aria-hidden="true" />
          </span>
          {onModelChange && (
            <div
              className="composer-model-picker"
              ref={pickerRef}
              onBlur={(event) => {
                if (!event.currentTarget.contains(event.relatedTarget)) setMenuOpen(false)
              }}
            >
              <button
                ref={triggerRef}
                type="button"
                className="composer-model-trigger"
                disabled={isLoading}
                aria-label={'Chọn model trả lời: ' + selectedModel.label}
                aria-haspopup="menu"
                aria-expanded={menuOpen && !isLoading}
                aria-controls={menuId}
                onClick={() => setMenuOpen((open) => !open)}
                onKeyDown={(event) => {
                  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
                    event.preventDefault()
                    setMenuOpen(true)
                  }
                }}
              >
                {selectedModel.label}
                <ChevronDown size={13} strokeWidth={2} aria-hidden="true" />
              </button>
              {menuOpen && !isLoading && (
                <div id={menuId} role="menu" aria-label="Model trả lời" className="composer-model-menu" onKeyDown={handleMenuKeyDown}>
                  <div className="composer-model-heading">Model trả lời</div>
                  {MODELS.map((item) => (
                    <button
                      key={item.value}
                      type="button"
                      role="menuitemradio"
                      aria-checked={model === item.value}
                      tabIndex={-1}
                      className="composer-model-option"
                      onClick={() => {
                        onModelChange(item.value)
                        closeMenu()
                      }}
                    >
                      <span>
                        <span className="composer-model-name">{item.label}</span>
                        <span className="composer-model-description">{item.description}</span>
                      </span>
                      {model === item.value && <Check size={16} strokeWidth={2} aria-hidden="true" />}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
