import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'

const api = (path, body) =>
  fetch(`/api${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  }).then(r => r.json())

export default function Login() {
  const [step, setStep] = useState('credentials') // credentials | mfa
  const [voterId, setVoterId] = useState('')
  const [pass, setPass] = useState('')
  const [mfa, setMfa] = useState(['', '', '', '', '', ''])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const digitRefs = useRef([])
  const navigate = useNavigate()

  async function handleCredentials(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    const res = await api('/auth/login', { voter_id: voterId, password: pass })
    setLoading(false)
    if (res.requires_mfa) {
      setStep('mfa')
    } else if (res.access_token) {
      localStorage.setItem('token', res.access_token)
      localStorage.setItem('role', res.role || 'voter')
      navigate(res.role === 'admin' ? '/admin' : '/')
    } else {
      setError(res.message || 'Invalid credentials')
    }
  }

  async function handleMFA(e) {
    e.preventDefault()
    setError('')
    setLoading(true)
    const code = mfa.join('')
    const res = await api('/auth/mfa/verify', { voter_id: voterId, code })
    setLoading(false)
    if (res.access_token) {
      localStorage.setItem('token', res.access_token)
      localStorage.setItem('role', res.role || 'voter')
      navigate(res.role === 'admin' ? '/admin' : '/')
    } else {
      setError(res.message || 'Invalid code')
    }
  }

  function onDigitChange(i, val) {
    if (!/^\d?$/.test(val)) return
    const next = [...mfa]
    next[i] = val
    setMfa(next)
    if (val && i < 5) digitRefs.current[i + 1]?.focus()
  }

  function onDigitKeyDown(i, e) {
    if (e.key === 'Backspace' && !mfa[i] && i > 0) {
      digitRefs.current[i - 1]?.focus()
    }
  }

  return (
    <div style={s.root}>
      <div style={s.gridBg} />

      <nav style={s.nav}>
        <div style={s.logo}>
          <div style={s.logoIcon}>🔒</div>
          SECUREVOTE
        </div>
        <div style={s.navBadge}>ENC / AES-256 / ACTIVE</div>
      </nav>

      <div style={s.main}>
        <div style={s.hero}>
          <div style={s.tag}>Secure Digital Voting System</div>
          <h1 style={s.headline}>Your vote.<br /><span style={s.accent}>Verified.</span><br />Protected.</h1>
          <p style={s.sub}>Cryptographically secured ballots with end-to-end verifiability. Every submission encrypted, every audit entry chained.</p>
          <div style={s.pillars}>
            {[
              { label: 'Active Elections', val: '2 Open', live: true },
              { label: 'Encryption', val: 'RSA-OAEP' },
              { label: 'Auth Factor', val: 'JWT + TOTP' },
              { label: 'Audit Chain', val: 'SHA-256' },
            ].map(p => (
              <div key={p.label} style={s.pillar}>
                <div style={s.pillarLabel}>{p.label}</div>
                <div style={s.pillarVal}>
                  {p.live && <span style={s.dot} />}
                  {p.val}
                </div>
              </div>
            ))}
          </div>
        </div>

        <div style={s.sidebar}>
          <div style={s.steps}>
            {['1', '2', '3'].map((n, i) => {
              const done = (step === 'mfa' && i === 0)
              const active = (step === 'credentials' && i === 0) || (step === 'mfa' && i === 1)
              return (
                <>
                  <div key={n} style={{ ...s.step, ...(done ? s.stepDone : active ? s.stepActive : {}) }}>{done ? '✓' : n}</div>
                  {i < 2 && <div key={`line-${i}`} style={s.stepLine} />}
                </>
              )
            })}
          </div>

          <div style={s.formTitle}>
            {step === 'credentials' ? 'Voter Authentication' : 'MFA Verification'}
          </div>

          {error && <div style={s.error}>{error}</div>}

          {step === 'credentials' && (
            <form onSubmit={handleCredentials}>
              <div style={s.field}>
                <label style={s.label}>Voter ID</label>
                <input style={s.input} value={voterId} onChange={e => setVoterId(e.target.value)} placeholder="VTR-0000-0000" required />
              </div>
              <div style={s.field}>
                <label style={s.label}>Passphrase</label>
                <input style={s.input} type="password" value={pass} onChange={e => setPass(e.target.value)} placeholder="••••••••••••" required />
              </div>
              <button style={s.btn} type="submit" disabled={loading}>
                {loading ? 'Authenticating...' : 'Authenticate →'}
              </button>
            </form>
          )}

          {step === 'mfa' && (
            <form onSubmit={handleMFA}>
              <label style={s.label}>One-Time Code</label>
              <div style={s.mfaRow}>
                {mfa.map((d, i) => (
                  <input
                    key={i}
                    ref={el => digitRefs.current[i] = el}
                    style={s.digit}
                    value={d}
                    onChange={e => onDigitChange(i, e.target.value)}
                    onKeyDown={e => onDigitKeyDown(i, e)}
                    maxLength={1}
                    inputMode="numeric"
                  />
                ))}
              </div>
              <button style={s.btn} type="submit" disabled={loading || mfa.join('').length < 6}>
                {loading ? 'Verifying...' : 'Verify →'}
              </button>
            </form>
          )}

          <hr style={s.divider} />
          <p style={s.fine}>All ballot data encrypted before storage.<br />Receipts issued on submission.</p>
        </div>
      </div>
    </div>
  )
}

const s = {
  root: { fontFamily: 'monospace', background: '#0a0c10', color: '#e8eaf0', minHeight: '100vh', position: 'relative', overflow: 'hidden' },
  gridBg: { position: 'absolute', inset: 0, backgroundImage: 'linear-gradient(rgba(255,255,255,0.03) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,0.03) 1px,transparent 1px)', backgroundSize: '40px 40px', pointerEvents: 'none' },
  nav: { display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '1rem 2rem', borderBottom: '1px solid rgba(255,255,255,0.06)', position: 'relative', zIndex: 10 },
  logo: { fontSize: 15, fontWeight: 700, letterSpacing: '0.08em', display: 'flex', alignItems: 'center', gap: 10 },
  logoIcon: { width: 28, height: 28, background: 'rgba(55,138,221,0.2)', border: '1px solid rgba(55,138,221,0.4)', borderRadius: 6, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 13 },
  navBadge: { fontSize: 10, letterSpacing: '0.1em', color: 'rgba(55,138,221,0.7)', border: '1px solid rgba(55,138,221,0.2)', padding: '4px 10px', borderRadius: 3 },
  main: { display: 'grid', gridTemplateColumns: '1fr 420px', minHeight: 'calc(100vh - 57px)', position: 'relative', zIndex: 2 },
  hero: { padding: '4rem 3rem', display: 'flex', flexDirection: 'column', justifyContent: 'center', borderRight: '1px solid rgba(255,255,255,0.06)' },
  tag: { fontSize: 10, letterSpacing: '0.2em', color: 'rgba(55,138,221,0.7)', textTransform: 'uppercase', marginBottom: '1.5rem' },
  headline: { fontFamily: 'monospace', fontSize: 42, fontWeight: 700, lineHeight: 1.15, color: '#e8eaf0', margin: '0 0 1.5rem' },
  accent: { color: '#378ADD' },
  sub: { fontSize: 15, color: 'rgba(232,234,240,0.5)', lineHeight: 1.7, maxWidth: 420, margin: '0 0 3rem', fontWeight: 300 },
  pillars: { display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, maxWidth: 480 },
  pillar: { border: '1px solid rgba(255,255,255,0.07)', borderRadius: 8, padding: '14px 16px', background: 'rgba(255,255,255,0.02)' },
  pillarLabel: { fontSize: 10, letterSpacing: '0.12em', textTransform: 'uppercase', color: 'rgba(232,234,240,0.35)', marginBottom: 4 },
  pillarVal: { fontSize: 13, color: 'rgba(232,234,240,0.75)', display: 'flex', alignItems: 'center', gap: 6 },
  dot: { display: 'inline-block', width: 6, height: 6, borderRadius: '50%', background: '#4caf88' },
  sidebar: { padding: '3rem 2.5rem', display: 'flex', flexDirection: 'column', justifyContent: 'center', background: 'rgba(255,255,255,0.015)' },
  steps: { display: 'flex', alignItems: 'center', gap: 8, marginBottom: '1.5rem' },
  step: { width: 24, height: 24, borderRadius: '50%', border: '1px solid rgba(255,255,255,0.12)', display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 10, color: 'rgba(232,234,240,0.3)' },
  stepActive: { borderColor: 'rgba(55,138,221,0.5)', background: 'rgba(55,138,221,0.1)', color: '#378ADD' },
  stepDone: { borderColor: 'rgba(76,175,136,0.4)', background: 'rgba(76,175,136,0.08)', color: '#4caf88' },
  stepLine: { flex: 1, height: 1, background: 'rgba(255,255,255,0.06)' },
  formTitle: { fontSize: 13, letterSpacing: '0.1em', color: 'rgba(232,234,240,0.4)', textTransform: 'uppercase', marginBottom: '1.5rem' },
  error: { fontSize: 12, color: '#e24b4a', background: 'rgba(226,75,74,0.08)', border: '1px solid rgba(226,75,74,0.2)', borderRadius: 6, padding: '8px 12px', marginBottom: '1rem' },
  field: { marginBottom: '1.25rem' },
  label: { display: 'block', fontSize: 11, letterSpacing: '0.08em', textTransform: 'uppercase', color: 'rgba(232,234,240,0.4)', marginBottom: 8 },
  input: { width: '100%', background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 6, padding: '12px 14px', color: '#e8eaf0', fontFamily: 'monospace', fontSize: 14, boxSizing: 'border-box', outline: 'none' },
  mfaRow: { display: 'grid', gridTemplateColumns: 'repeat(6,1fr)', gap: 8, margin: '8px 0 1.25rem' },
  digit: { background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 6, padding: '12px 0', textAlign: 'center', color: '#e8eaf0', fontFamily: 'monospace', fontSize: 18, fontWeight: 700, outline: 'none', width: '100%', boxSizing: 'border-box' },
  btn: { width: '100%', background: '#185FA5', border: 'none', borderRadius: 6, padding: 14, color: '#e8eaf0', fontFamily: 'monospace', fontSize: 12, letterSpacing: '0.12em', textTransform: 'uppercase', cursor: 'pointer', marginTop: '0.5rem' },
  divider: { border: 'none', borderTop: '1px solid rgba(255,255,255,0.06)', margin: '1.75rem 0' },
  fine: { fontSize: 11, color: 'rgba(232,234,240,0.2)', fontFamily: 'monospace', letterSpacing: '0.04em', lineHeight: 1.7 },
}