import { useState } from 'react'
import { ClipboardList, TriangleAlert, ShieldAlert } from 'lucide-react'
import { FormDocument } from './FormDocument'

const NO_GUIDANCE = 'mẫu không có hướng dẫn cho ô này'

/** Phần I: biểu mẫu — checklist các mục cần điền kèm nguồn (dữ liệu do backend trích nguyên văn, không có LLM). */
export function FormChecklist({ form, autoOpen = false }) {
  if (!form?.items?.length) return null
  if (form.phase8) {
    return form.items.map((item) => <FormDocument key={item.id} form={item} autoOpen={autoOpen && form.kind === 'document'} />)
  }
  if (form.kind !== 'form') {
    return (
      <div className="agent-card">
        <div className="agent-card-title"><ClipboardList size={14} /><span>Các mẫu tìm thấy</span></div>
        <ul className="agent-bases">
          {form.items.map((f) => (
            <li key={f.key}>Mẫu số {f.form_no}{f.title ? ` — ${f.title}` : ''} ({f.doc})</li>
          ))}
        </ul>
        <PrivacyNote />
      </div>
    )
  }
  return form.items.map((f) => <OneForm key={f.key} form={f} />)
}

function OneForm({ form }) {
  const [done, setDone] = useState({}) // chỉ để người dùng tự đánh dấu trên màn hình; không gửi đi đâu
  return (
    <div className="agent-card form-card">
      {form.fragment && (
        <div className="form-fragment"><TriangleAlert size={14} />
          <span>Mẫu trong dữ liệu bị cắt mảnh: đây chỉ là phần có trong dữ liệu, không phải toàn bộ mẫu.</span></div>
      )}
      <div className="agent-card-title"><ClipboardList size={14} />
        <span>Mẫu số {form.form_no}{form.title ? ` — ${form.title}` : ''} ({form.doc})</span></div>
      {form.sections.length > 0 && (
        <fieldset className="form-checklist">
          <legend>Các mục cần chuẩn bị{form.fragment ? ' (phần có trong dữ liệu)' : ''}</legend>
          {form.sections.map((s, i) => (
            <label key={i} className="form-check">
              <input type="checkbox" checked={!!done[i]} onChange={() => setDone({ ...done, [i]: !done[i] })} />
              <span>{s}</span>
            </label>
          ))}
        </fieldset>
      )}
      {form.guided.length > 0 && (
        <div className="form-group">
          <b>Ô có hướng dẫn chính thức (nguyên văn từ mẫu)</b>
          <ul>{form.guided.map((g) => <li key={g.mark}>({g.mark}) {g.line} → <i>{g.note}</i></li>)}</ul>
        </div>
      )}
      <div className="form-group">
        <b>Ô mẫu không có hướng dẫn</b>
        <ul>
          {form.unguided.length > 0
            ? form.unguided.map((u) => <li key={u.mark}>({u.mark}) {u.line} → {NO_GUIDANCE}</li>)
            : <li>{form.guided.length ? 'Không có.' : `Mẫu không đánh số ô nào: ${NO_GUIDANCE}.`}</li>}
        </ul>
      </div>
      {form.general_notes.length > 0 && (
        <div className="form-group"><b>Ghi chú chung của mẫu</b><ul>{form.general_notes.map((n, i) => <li key={i}>{n}</li>)}</ul></div>
      )}
      <div className="agent-bases">Nguồn dữ liệu: {form.sources.join('; ')}</div>
      <div className="agent-bases">Mẫu chỉ để tham khảo; hiệu lực của mẫu chưa được kiểm tra pháp lý; hãy tải mẫu gốc từ nguồn chính thức.</div>
      <PrivacyNote />
    </div>
  )
}

function PrivacyNote() {
  return (
    <div className="form-privacy"><ShieldAlert size={13} />
      <span>Hệ thống không điền mẫu thay bạn. Đừng nhập thông tin cá nhân (họ tên, CCCD, địa chỉ, số điện thoại) vào ô chat.</span>
    </div>
  )
}
