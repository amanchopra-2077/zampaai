import './RunView.css'

const STAGE_ICONS = {
  'PDF Text Extraction': '📄',
  'AI Field Extraction': '🤖',
  'Validation': '✅',
  'PO Matching': '🔗',
  'Rules Engine': '⚖️',
  'Decision Reasoning': '📋',
  'Error': '❌',
}

export default function RunView({ run }) {
  if (!run) {
    return (
      <div className="run-empty">
        <p>No run selected. Upload an invoice to see the live execution view.</p>
      </div>
    )
  }

  const stages = run.stages || []
  const decision = run.decision || run.status

  return (
    <div className="run-view">
      <div className="run-header">
        <div>
          <h1>{run.filename}</h1>
          <span className="run-id">Run ID: {run.run_id}</span>
        </div>
        <span className={`badge ${decision}`}>{decision}</span>
      </div>

      <div className="run-grid">
        {/* Live execution stages */}
        <div className="card stages-card">
          <h2>Execution Stages</h2>
          <div className="stages-list">
            {stages.map((stage, i) => (
              <div key={i} className={`stage-item ${stage.status}`}>
                <div className="stage-row">
                  <span className={`stage-dot ${stage.status}`} />
                  <span className="stage-icon">{STAGE_ICONS[stage.name] || '•'}</span>
                  <div className="stage-info">
                    <div className="stage-name">{stage.name}</div>
                    <div className="stage-detail">{stage.detail}</div>
                  </div>
                  <span className={`stage-status-label ${stage.status}`}>{stage.status}</span>
                </div>
                {stage.data && Object.keys(stage.data).length > 0 && (
                  <div className="stage-data">
                    {Object.entries(stage.data).map(([k, v]) => (
                      Array.isArray(v) && v.length > 0 ? (
                        <div key={k} className="stage-data-list">
                          <span className="data-key">{k}:</span>
                          <ul>
                            {v.map((item, j) => <li key={j}>{item}</li>)}
                          </ul>
                        </div>
                      ) : v !== null && v !== undefined && !Array.isArray(v) ? (
                        <div key={k} className="stage-data-row">
                          <span className="data-key">{k}:</span>
                          <span className="data-val">{String(v)}</span>
                        </div>
                      ) : null
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>

        <div className="right-col">
          {/* Decision */}
          <div className="card decision-card">
            <h2>Decision</h2>
            <span className={`badge ${decision}`}>{decision}</span>
            {run.decision_reason && (
              <p className="decision-reason">{run.decision_reason}</p>
            )}
          </div>

          {/* Extracted Fields */}
          {run.extracted_data && (
            <div className="card fields-card">
              <h2>Extracted Fields</h2>
              <div className="fields-grid">
                {[
                  ['Invoice #', run.extracted_data.invoice_number],
                  ['Date', run.extracted_data.invoice_date],
                  ['Vendor', run.extracted_data.vendor_name],
                  ['PO Reference', run.extracted_data.po_number],
                  ['Subtotal', run.extracted_data.subtotal != null ? `$${Number(run.extracted_data.subtotal).toFixed(2)}` : null],
                  ['Tax', run.extracted_data.tax_amount != null ? `$${Number(run.extracted_data.tax_amount).toFixed(2)}` : null],
                  ['Total', run.extracted_data.total_amount != null ? `$${Number(run.extracted_data.total_amount).toFixed(2)}` : null],
                  ['Currency', run.extracted_data.currency],
                  ['Due Date', run.extracted_data.due_date],
                  ['Payment Terms', run.extracted_data.payment_terms],
                ].map(([label, val]) => (
                  <div key={label} className="field-row">
                    <span className="field-label">{label}</span>
                    <span className={`field-val ${!val ? 'missing' : ''}`}>
                      {val || '—'}
                    </span>
                  </div>
                ))}
              </div>

              {run.extracted_data.line_items?.length > 0 && (
                <div className="line-items">
                  <h3>Line Items</h3>
                  <table>
                    <thead>
                      <tr>
                        <th>Description</th>
                        <th>Qty</th>
                        <th>Unit Price</th>
                        <th>Amount</th>
                      </tr>
                    </thead>
                    <tbody>
                      {run.extracted_data.line_items.map((item, i) => (
                        <tr key={i}>
                          <td>{item.description}</td>
                          <td>{item.quantity}</td>
                          <td>${Number(item.unit_price || 0).toFixed(2)}</td>
                          <td>${Number(item.amount || 0).toFixed(2)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {/* PO Match */}
          {run.matching?.po && (
            <div className="card po-card">
              <h2>Matched Purchase Order</h2>
              <div className="fields-grid">
                {[
                  ['PO Number', run.matching.po.po_number],
                  ['Vendor', run.matching.po.vendor_name],
                  ['PO Total', `$${Number(run.matching.po.total_amount).toFixed(2)}`],
                  ['Consumed', `$${Number(run.matching.po.consumed_amount).toFixed(2)}`],
                  ['Remaining', `$${(run.matching.po.total_amount - run.matching.po.consumed_amount).toFixed(2)}`],
                  ['Status', run.matching.po.status],
                  ['Match Method', run.matching.match_method],
                ].map(([label, val]) => (
                  <div key={label} className="field-row">
                    <span className="field-label">{label}</span>
                    <span className="field-val">{val}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Rules */}
          {run.rules && (
            <div className="card rules-card">
              <h2>Rules Engine</h2>
              {run.rules.failures?.length > 0 && (
                <div className="rules-section failures">
                  <h3>Failures</h3>
                  <ul>{run.rules.failures.map((f, i) => <li key={i}>{f}</li>)}</ul>
                </div>
              )}
              {run.rules.flags?.length > 0 && (
                <div className="rules-section flags">
                  <h3>Flags</h3>
                  <ul>{run.rules.flags.map((f, i) => <li key={i}>{f}</li>)}</ul>
                </div>
              )}
              {run.rules.warnings?.length > 0 && (
                <div className="rules-section warnings">
                  <h3>Warnings</h3>
                  <ul>{run.rules.warnings.map((f, i) => <li key={i}>{f}</li>)}</ul>
                </div>
              )}
              {!run.rules.failures?.length && !run.rules.flags?.length && !run.rules.warnings?.length && (
                <p className="all-clear">All rules passed</p>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
