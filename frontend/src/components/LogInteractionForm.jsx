import { useEffect, useState, useCallback } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { fieldChanged } from '../store/interactionSlice'
import { searchHcps } from '../api/client'

const INTERACTION_TYPES = ['Meeting', 'Call', 'Email', 'Conference', 'Sample Drop']
const SENTIMENTS = ['Positive', 'Neutral', 'Negative']

export default function LogInteractionForm() {
  const dispatch = useDispatch()
  const form = useSelector((s) => s.interaction)

  const [hcpQuery, setHcpQuery] = useState(form.hcp_name)
  const [hcpResults, setHcpResults] = useState([])
  const [showResults, setShowResults] = useState(false)

  // keep the local search box in sync when the AI agent fills hcp_name for us
  useEffect(() => {
    setHcpQuery(form.hcp_name)
  }, [form.hcp_name])

  const onField = (field) => (e) => dispatch(fieldChanged({ field, value: e.target.value }))

  const debouncedSearch = useCallback((q) => {
    const handle = setTimeout(async () => {
      if (!q) return setHcpResults([])
      try {
        const results = await searchHcps(q)
        setHcpResults(results)
      } catch {
        setHcpResults([])
      }
    }, 300)
    return () => clearTimeout(handle)
  }, [])

  useEffect(() => {
    const cancel = debouncedSearch(hcpQuery)
    return cancel
  }, [hcpQuery, debouncedSearch])

  return (
    <div className="panel">
      <h1>Log HCP Interaction</h1>

      <div className="section-title">Interaction Details</div>

      <div className="field-row">
        <div className="field" style={{ position: 'relative' }}>
          <label>HCP Name</label>
          <input
            placeholder="Search or select HCP..."
            value={hcpQuery}
            onChange={(e) => {
              setHcpQuery(e.target.value)
              dispatch(fieldChanged({ field: 'hcp_name', value: e.target.value }))
              setShowResults(true)
            }}
            onFocus={() => setShowResults(true)}
            onBlur={() => setTimeout(() => setShowResults(false), 150)}
          />
          {showResults && hcpResults.length > 0 && (
            <div
              style={{
                position: 'absolute',
                top: '100%',
                left: 0,
                right: 0,
                background: '#fff',
                border: '1px solid var(--border)',
                borderRadius: 6,
                marginTop: 4,
                zIndex: 10,
                boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
              }}
            >
              {hcpResults.map((h) => (
                <div
                  key={h.id}
                  style={{ padding: '8px 12px', cursor: 'pointer', fontSize: 13 }}
                  onMouseDown={() => {
                    setHcpQuery(h.name)
                    dispatch(fieldChanged({ field: 'hcp_name', value: h.name }))
                    setShowResults(false)
                  }}
                >
                  <strong>{h.name}</strong>
                  {h.specialty && <div style={{ color: 'var(--text-muted)' }}>{h.specialty} · {h.hospital}</div>}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="field">
          <label>Interaction Type</label>
          <select value={form.interaction_type} onChange={onField('interaction_type')}>
            {INTERACTION_TYPES.map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="field-row">
        <div className="field">
          <label>Date</label>
          <input type="date" value={form.interaction_date} onChange={onField('interaction_date')} />
        </div>
        <div className="field">
          <label>Time</label>
          <input type="time" value={form.interaction_time} onChange={onField('interaction_time')} />
        </div>
      </div>

      <div className="field" style={{ marginBottom: 18 }}>
        <label>Attendees</label>
        <input placeholder="Enter names or search..." value={form.attendees} onChange={onField('attendees')} />
      </div>

      <div className="field" style={{ marginBottom: 18 }}>
        <label>Topics Discussed</label>
        <textarea
          placeholder="Enter key discussion points..."
          value={form.topics_discussed}
          onChange={onField('topics_discussed')}
        />
      </div>

      <div className="field-row">
        <div className="field">
          <label>Materials Shared / Samples Distributed</label>
          <input
            placeholder="Search / add materials..."
            value={form.materials_shared}
            onChange={onField('materials_shared')}
          />
        </div>
        <div className="field">
          <label>HCP Sentiment</label>
          <select value={form.sentiment} onChange={onField('sentiment')}>
            <option value="">Not captured</option>
            {SENTIMENTS.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
        </div>
      </div>
    </div>
  )
}
