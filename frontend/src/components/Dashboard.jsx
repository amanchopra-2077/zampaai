import { useState, useEffect } from 'react'
import axios from 'axios'
import './Dashboard.css'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const DECISION_COLORS = {
  approved: '#4ade80',
  flagged: '#fb923c',
  rejected: '#f87171',
  error: '#a78bfa',
  processing: '#60a5fa',
}

export default function Dashboard({ onViewRun }) {
  const [runs, setRuns] = useState([])
  const [loading, setLoading] = useState(true)
  const [pos, setPos] = useState([])

  useEffect(() => {
    fetchRuns()
    fetchPos()
    const interval = setInterval(fetchRuns, 5000)
    return () => clearInterval(interval)
  }, [])

  async function fetchRuns() {
    try {
      const res = await axios.get(`${API_URL}/runs`)
      setRuns(res.data)
    } catch {}
    setLoading(false)
  }

  async function fetchPos() {
    try {
      const res = await axios.get(`${API_URL}/pos`)
      setPos(res.data)
    } catch {}
  }

  const counts = runs.reduce((acc, r) => {
    acc[r.status] = (acc[r.status] || 0) + 1
    return acc
  }, {})

  return (
    <div className="dashboard">
      <div className="dash-header">
        <h1>Dashboard</h1>
        <span className="dash-refresh">Auto-refreshes every 5s</span>
      </div>

      {/* Stats row */}
      <div className="stats-row">
        {[
          { label: 'Total Runs', value: runs.length, color: '#60a5fa' },
          { label: 'Approved', value: counts.approved || 0, color: '#4ade80' },
          { label: 'Flagged', value: counts.flagged || 0, color: '#fb923c' },
          { label: 'Rejected', value: counts.rejected || 0, color: '#f87171' },
        ].map((stat) => (
          <div key={stat.label} className="card stat-card">
            <div className="stat-value" style={{ color: stat.color }}>{stat.value}</div>
            <div className="stat-label">{stat.label}</div>
          </div>
        ))}
      </div>

      <div className="dash-grid">
        {/* Run history */}
        <div className="card runs-card">
          <h2>Run History</h2>
          {loading ? (
            <div className="dash-loading">Loading...</div>
          ) : runs.length === 0 ? (
            <div className="dash-empty">No runs yet. Upload an invoice to get started.</div>
          ) : (
            <div className="runs-list">
              {runs.map((run) => (
                <div key={run.run_id} className="run-row" onClick={() => onViewRun(run)}>
                  <div className="run-row-left">
                    <span className={`badge ${run.status}`}>{run.status}</span>
                    <div className="run-row-info">
                      <span className="run-filename">{run.filename}</span>
                      <span className="run-meta">
                        {run.extracted_data?.vendor_name || 'Unknown vendor'}
                        {run.extracted_data?.total_amount ? ` · $${Number(run.extracted_data.total_amount).toFixed(2)}` : ''}
                      </span>
                    </div>
                  </div>
                  <div className="run-row-right">
                    <span className="run-time">
                      {run.created_at ? new Date(run.created_at).toLocaleString() : ''}
                    </span>
                    <span className="view-link">View →</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* PO Status */}
        <div className="card po-status-card">
          <h2>Purchase Orders</h2>
          <div className="po-list">
            {pos.map((po) => {
              const pct = po.total_amount > 0 ? (po.consumed_amount / po.total_amount) * 100 : 0
              return (
                <div key={po.po_number} className="po-row">
                  <div className="po-row-top">
                    <span className="po-num">{po.po_number}</span>
                    <span className={`po-status ${po.status}`}>{po.status}</span>
                  </div>
                  <div className="po-vendor">{po.vendor_name}</div>
                  <div className="po-bar-wrap">
                    <div className="po-bar">
                      <div
                        className="po-bar-fill"
                        style={{
                          width: `${Math.min(pct, 100)}%`,
                          background: pct >= 100 ? '#f87171' : pct > 80 ? '#fb923c' : '#3b82f6',
                        }}
                      />
                    </div>
                    <span className="po-amounts">
                      ${po.consumed_amount.toFixed(0)} / ${po.total_amount.toFixed(0)}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </div>
    </div>
  )
}
