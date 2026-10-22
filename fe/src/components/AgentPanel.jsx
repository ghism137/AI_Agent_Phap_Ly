import { useState } from 'react'
import { Calculator, Ban, ListChecks, Send } from 'lucide-react'
import { NODE_LABELS } from '../agentLabels'
import { FormChecklist } from './FormChecklist'
import '../agent.css'

const isNumber = (v) => /^\d+(\.\d+)?$/.test(String(v))
const fmt = (v) => (isNumber(v) ? Number(v).toLocaleString('vi-VN') : String(v))

/** Phần agent dưới câu trả lời (E1): kết quả/từ chối của tool, biểu mẫu dữ kiện thiếu, các bước đã chạy. */
export function AgentPanel({ agent, isLast, onSubmitFacts }) {
  if (!agent) return null
  const showForm = agent.status === 'need_more_info' && isLast && agent.missingFields?.length > 0 && onSubmitFacts
  return (
    <div className="agent-panel">
      {agent.tool && ['tool_result', 'tool_declined'].includes(agent.status) && (
        <ToolCard tool={agent.tool} declined={agent.status === 'tool_declined'} />
      )}
      {showForm && <MissingForm fields={agent.missingFields} onSubmit={onSubmitFacts} />}
      {agent.form && <FormChecklist form={agent.form} autoOpen={isLast} />}
      {agent.steps?.length > 0 && <StepList steps={agent.steps} />}
      {agent.model && <span className="agent-model">Model trả lời: {agent.model}</span>}
    </div>
  )
}

function ToolCard({ tool, declined }) {
  return (
    <div className={`agent-card ${declined ? 'agent-card-declined' : ''}`}>
      <div className="agent-card-title">
        {declined ? <Ban size={14} /> : <Calculator size={14} />}
        <span>{declined ? 'Chưa hỗ trợ tính tự động' : 'Đã tính bằng quy tắc pháp lý'}: {tool.description}</span>
      </div>
      {tool.inputs?.length > 0 && (
        <table className="agent-table">
          <tbody>
            {tool.inputs.map((row) => (
              <tr key={row.name}>
                <th scope="row">{row.label}</th>
                <td>{fmt(row.value)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {tool.bases?.length > 0 && (
        <ul className="agent-bases">
          {tool.bases.map((b, i) => (
            <li key={i}>{[b.document, b.article, b.clause].filter(Boolean).join(' — ')}</li>
          ))}
        </ul>
      )}
    </div>
  )
}

/** Ô nhập cho dữ kiện còn thiếu (lấy từ specs.py); gửi thành một tin nhắn để agent chạy tiếp cùng thread_id. */
function MissingForm({ fields, onSubmit }) {
  const [values, setValues] = useState({})
  const ready = fields.every((f) => String(values[f.name] ?? '').trim())
  const submit = (e) => {
    e.preventDefault()
    if (!ready) return
    const lines = fields.map((f) => {
      const v = String(values[f.name]).trim()
      const answer = f.kind === 'money' && isNumber(v.replace(/\./g, '')) ? `${v} đồng` : v
      return `${f.ask} ${answer}.`
    })
    onSubmit(lines.join('\n'))
  }
  return (
    <form className="agent-card agent-form" onSubmit={submit}>
      <div className="agent-card-title"><Send size={14} /><span>Bổ sung dữ kiện để tính tiếp</span></div>
      {fields.map((f) => (
        <label key={f.name} className="agent-field">
          <span>{f.ask}</span>
          {f.choices?.length ? (
            <select value={values[f.name] ?? ''} onChange={(e) => setValues({ ...values, [f.name]: e.target.value })}>
              <option value="">— Chọn —</option>
              {f.choices.map((c) => <option key={c.value} value={c.label}>{c.label}</option>)}
            </select>
          ) : (
            <input
              type="text"
              inputMode={['money', 'count', 'rate'].includes(f.kind) ? 'decimal' : 'text'}
              value={values[f.name] ?? ''}
              onChange={(e) => setValues({ ...values, [f.name]: e.target.value })}
            />
          )}
        </label>
      ))}
      <button type="submit" className="agent-submit" disabled={!ready}>Gửi dữ kiện</button>
    </form>
  )
}

function StepList({ steps }) {
  return (
    <details className="agent-steps">
      <summary><ListChecks size={13} /> Các bước agent đã làm ({steps.length})</summary>
      <ol>
        {steps.map((s, i) => (
          <li key={i}>
            <b>{NODE_LABELS[s.node] || s.node}</b>
            {s.detail ? `: ${s.detail}` : ''}
            {s.latency_s ? ` (${s.latency_s} giây)` : ''}
          </li>
        ))}
      </ol>
    </details>
  )
}
