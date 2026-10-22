import { useEffect, useRef, useState } from 'react'
import { Copy, Download, FileText, X, Check } from 'lucide-react'
import './formDocument.css'

const API = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '')

async function errorMessage(response) {
  const data = await response.json().catch(() => null)
  return typeof data?.detail === 'string' ? data.detail : 'Không mở được mẫu. Hãy thử lại.'
}

function Blocks({ blocks }) {
  return blocks.map((block, i) => block.type === 'table' ? (
    <div className="form-table-scroll" key={i}>
      <table><tbody>{block.rows.map((row, j) => (
        <tr key={j}>{row.map((cell, k) => (
          <td key={k} colSpan={cell.colspan} rowSpan={cell.rowspan}><Blocks blocks={cell.blocks} /></td>
        ))}</tr>
      ))}</tbody></table>
    </div>
  ) : (
    <p key={i} className={block.heading ? 'form-document-heading' : ''}
      style={{ textAlign: ['center', 'right', 'justify'].includes(block.align) ? block.align : 'left' }}>
      {block.text || '\u00a0'}
    </p>
  ))
}

export function FormDocument({ form, autoOpen = false }) {
  const dialog = useRef(null)
  const opener = useRef(null)
  const [document, setDocument] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  const [downloading, setDownloading] = useState(false)

  const open = async () => {
    setError('')
    dialog.current?.showModal()
    setLoading(true)
    try {
      // Re-read through the allowlisted API: old chat data must not hide a changed source.
      const response = await fetch(`${API}/api/forms/${encodeURIComponent(form.id)}`)
      if (!response.ok) throw new Error(await errorMessage(response))
      setDocument(await response.json())
    } catch (err) {
      setDocument(null)
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const close = () => {
    dialog.current?.close()
    opener.current?.focus()
  }

  useEffect(() => {
    if (autoOpen) open()
    // Only open automatically for this specific newly received result.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [autoOpen, form.id])

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(document.plain_text)
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    } catch {
      setError('Không thể sao chép. Bạn có thể chọn nội dung trong bản đọc để sao chép.')
    }
  }

  const download = async () => {
    setDownloading(true)
    setError('')
    try {
      const response = await fetch(`${API}/api/forms/${encodeURIComponent(form.id)}/download`)
      if (!response.ok) throw new Error(await errorMessage(response))
      const blob = await response.blob()
      const url = URL.createObjectURL(blob)
      const link = window.document.createElement('a')
      link.href = url
      const header = response.headers.get('Content-Disposition') || ''
      const filename = header.match(/filename\*=UTF-8''([^;]+)/i)
      link.download = filename ? decodeURIComponent(filename[1]) : `${document.title}.docx`
      link.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (err) {
      setError(err.message)
    } finally {
      setDownloading(false)
    }
  }

  return (
    <section className="form-document-card">
      <FileText size={20} aria-hidden="true" />
      <div className="form-document-label">
        <strong>{form.title || `Mẫu số ${form.form_no}`}</strong>
        <span>{form.doc} · Mẫu số {form.form_no}</span>
        <span>{form.origin === 'docx' ? 'Có bản Word gốc' : 'Bản text từ dữ liệu nguồn'}</span>
      </div>
      <button ref={opener} type="button" className="form-open-button" onClick={open}>Xem nội dung</button>
      <dialog ref={dialog} className="form-document-dialog" aria-label={`Nội dung ${form.title}`}>
        <header className="form-reader-toolbar">
          <div><strong>Nội dung mẫu</strong><small>{form.doc} · Mẫu số {form.form_no}</small></div>
          <div className="form-reader-actions">
            <button type="button" onClick={copy} disabled={!document || loading}>
              {copied ? <Check size={16} /> : <Copy size={16} />}{copied ? 'Đã sao chép' : 'Sao chép'}
            </button>
            {document?.download_url && <button type="button" onClick={download} disabled={downloading || loading}>
              <Download size={16} />{downloading ? 'Đang tải…' : 'Tải Word gốc'}
            </button>}
            <button type="button" onClick={close} aria-label="Đóng bản đọc"><X size={20} /></button>
          </div>
        </header>
        <div className="form-reader-scroll">
          {loading && <p role="status">Đang mở nội dung nguồn…</p>}
          {error && <p className="form-reader-error" role="alert">{error}</p>}
          {document && !loading && <>
            <div className="form-reader-note">
              <strong>{document.origin === 'docx' ? 'Nội dung từ DOCX gốc' : 'Nội dung text đã trích xuất'}</strong>
              {document.fragment && <p>Dữ liệu chỉ có một phần mẫu, không phải toàn bộ văn bản.</p>}
              {document.warnings.map((warning, i) => <p key={i}>{warning}</p>)}
              <p>Bản đọc giữ đoạn và bảng; bố cục, phông chữ và phân trang xem trong file gốc.</p>
            </div>
            <article className="form-document-paper"><Blocks blocks={document.blocks} /></article>
            {(document.guided?.length > 0 || document.general_notes?.length > 0) && (
              <details className="form-reader-guidance"><summary>Hướng dẫn có sẵn trong mẫu</summary>
                {document.guided.map((g, i) => <p key={i}>({g.mark}) {g.line}<br />{g.note}</p>)}
                {document.general_notes.map((note, i) => <p key={i}>{note}</p>)}
              </details>
            )}
            <footer className="form-reader-note">
              <p>{document.notice}</p>
              <strong>Nguồn:</strong>
              {document.sources.map((source, i) => /^https?:\/\//i.test(source)
                ? <a key={i} href={source} target="_blank" rel="noreferrer">{source}</a>
                : <span key={i}>{source}</span>)}
            </footer>
          </>}
        </div>
      </dialog>
    </section>
  )
}
