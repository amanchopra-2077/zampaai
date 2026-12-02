import { useState, useRef } from 'react'
import axios from 'axios'
import './UploadView.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export default function UploadView({ onRunComplete }) {
  const [file, setFile] = useState(null)
  const [dragging, setDragging] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [currentStage, setCurrentStage] = useState(null)
  const fileRef = useRef()

  function handleDrop(e) {
    e.preventDefault()
    setDragging(false)
    const dropped = e.dataTransfer.files[0]
    if (dropped?.type === 'application/pdf') {
      setFile(dropped)
      setError(null)
    } else {
      setError('Only PDF files are accepted')
    }
  }

  async function handleSubmit() {
    if (!file) return
    setLoading(true)
    setError(null)
    setCurrentStage('Uploading PDF...')

    const formData = new FormData()
    formData.append('file', file)

    try {
      setCurrentStage('Processing with AI pipeline...')
      const res = await axios.post(`${API_URL}/process-invoice`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      onRunComplete(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Processing failed')
    } finally {
      setLoading(false)
      setCurrentStage(null)
    }
  }

  return (
    <div className="upload-view">
      <div className="upload-header">
        <h1>Invoice Processor</h1>
        <p>Upload a vendor invoice PDF. The AI pipeline extracts fields, matches to a PO, runs business rules, and returns a decision.</p>
      </div>

      <div className="upload-grid">
        <div className="card upload-card">
          <h2>Upload Invoice</h2>

          <div
            className={`dropzone ${dragging ? 'dragging' : ''} ${file ? 'has-file' : ''}`}
            onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => fileRef.current.click()}
          >
            <input
              ref={fileRef}
              type="file"
              accept=".pdf"
              style={{ display: 'none' }}
              onChange={(e) => { setFile(e.target.files[0]); setError(null) }}
            />
            {file ? (
              <div className="file-selected">
                <span className="file-icon">📄</span>
                <span className="file-name">{file.name}</span>
                <span className="file-size">{(file.size / 1024).toFixed(1)} KB</span>
              </div>
            ) : (
              <div className="dropzone-prompt">
                <span className="drop-icon">⬆</span>
                <p>Drop PDF here or click to browse</p>
                <span className="drop-hint">Supports text PDFs and scanned images</span>
              </div>
            )}
          </div>

          {error && <div className="upload-error">{error}</div>}

          {loading && currentStage && (
            <div className="processing-status">
              <div className="spinner" />
              <span>{currentStage}</span>
            </div>
          )}

          <button
            className="submit-btn"
            onClick={handleSubmit}
            disabled={!file || loading}
          >
            {loading ? 'Processing...' : 'Process Invoice'}
          </button>
        </div>

        <div className="card info-card">
          <h2>What happens</h2>
          <div className="pipeline-steps">
            {[
              { icon: '📄', label: 'PDF Text Extraction', desc: 'pdfplumber → OCR fallback for scanned docs' },
              { icon: '🤖', label: 'AI Field Extraction', desc: 'Gemini extracts vendor, amounts, PO reference' },
              { icon: '✅', label: 'Validation', desc: 'Required fields, formats, math checks' },
              { icon: '🔗', label: 'PO Matching', desc: 'Matches to procurement system by PO# or vendor' },
              { icon: '⚖️', label: 'Rules Engine', desc: 'Tolerance, duplicate, vendor, PO status checks' },
              { icon: '📋', label: 'Decision', desc: 'Approved / Flagged / Rejected with reasoning' },
            ].map((step, i) => (
              <div key={i} className="pipeline-step">
                <span className="step-icon">{step.icon}</span>
                <div>
                  <div className="step-label">{step.label}</div>
                  <div className="step-desc">{step.desc}</div>
                </div>
              </div>
            ))}
          </div>

          <div className="edge-cases">
            <h3>Edge Cases Handled</h3>
            <ul>
              <li>Scanned image PDFs (OCR fallback)</li>
              <li>Duplicate invoice detection</li>
              <li>Amount exceeds PO tolerance (2%)</li>
              <li>Split PO invoices (partial balance check)</li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  )
}
