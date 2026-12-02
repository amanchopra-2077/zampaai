import { useState } from 'react'
import UploadView from './components/UploadView'
import RunView from './components/RunView'
import Dashboard from './components/Dashboard'
import './App.css'

export default function App() {
  const [activeTab, setActiveTab] = useState('upload')
  const [currentRun, setCurrentRun] = useState(null)

  function handleRunComplete(run) {
    setCurrentRun(run)
    setActiveTab('run')
  }

  return (
    <div className="app">
      <header className="header">
        <div className="header-inner">
          <div className="logo">
            <span className="logo-icon">⚡</span>
            <span className="logo-text">InvoiceAI</span>
            <span className="logo-badge">PS-1 · Finance / AP</span>
          </div>
          <nav className="nav">
            <button
              className={`nav-btn ${activeTab === 'upload' ? 'active' : ''}`}
              onClick={() => setActiveTab('upload')}
            >
              Process Invoice
            </button>
            <button
              className={`nav-btn ${activeTab === 'run' ? 'active' : ''}`}
              onClick={() => setActiveTab('run')}
              disabled={!currentRun}
            >
              Live Run
            </button>
            <button
              className={`nav-btn ${activeTab === 'dashboard' ? 'active' : ''}`}
              onClick={() => setActiveTab('dashboard')}
            >
              Dashboard
            </button>
          </nav>
        </div>
      </header>

      <main className="main">
        {activeTab === 'upload' && (
          <UploadView onRunComplete={handleRunComplete} />
        )}
        {activeTab === 'run' && (
          <RunView run={currentRun} />
        )}
        {activeTab === 'dashboard' && (
          <Dashboard onViewRun={(run) => { setCurrentRun(run); setActiveTab('run') }} />
        )}
      </main>
    </div>
  )
}
