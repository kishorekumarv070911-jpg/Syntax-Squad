import { useState } from 'react'
import { phantomApi, apiRequest } from '../services/phantomApi.js'

export default function LivePanel({ mode }) {
  const [username, setUsername] = useState('auditor')
  const [password, setPassword] = useState('')
  const [token, setToken] = useState('')
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const generation = mode === 'generation'
  const button = 'rounded-lg bg-cyan-700 px-4 py-2 text-white disabled:opacity-50'
  const field = 'rounded-lg border border-slate-700 bg-slate-950 p-3 text-white'
  async function run(task) {
    setBusy(true); setError('')
    try { await task() } catch (e) { setError(e.message) } finally { setBusy(false) }
  }
  async function load(session) {
    if (generation) {
      const [status, statistics, fairness, validation] = await Promise.all(
        ['/v1/generation/status', '/v1/generation/statistics', '/v1/fairness/report', '/v1/papers/validation']
          .map(path => apiRequest(path, { token: session })))
      setData({ status, statistics, fairness, validation })
    } else {
      const [trustees, release] = await Promise.all([phantomApi.trustees(session), phantomApi.releaseStatus(session)])
      setData({ trustees, release })
    }
  }
  return <section className="space-y-4 rounded-2xl border border-slate-800 bg-[#101827] p-6">
    <h2 className="text-xl font-bold text-white">{generation ? 'Live generation & IRT results' : 'Authenticated release status'}</h2>
    <p className="text-sm text-slate-400">Use the temporary auditor credentials printed by the unified local demo server.</p>
    {!token ? <form className="flex flex-wrap gap-3" onSubmit={e => {
      e.preventDefault(); run(async () => {
        const session = await phantomApi.login(username, password)
        if (!session.access_token) throw new Error('Missing session token')
        setToken(session.access_token); setPassword(''); await load(session.access_token)
      })
    }}>
      <input aria-label="Username" className={field} value={username} onChange={e => setUsername(e.target.value)} required />
      <input aria-label="Runtime password" className={field} type="password" value={password} onChange={e => setPassword(e.target.value)} required />
      <button className={button} disabled={busy}>Authenticate and load</button>
    </form> : <div className="flex flex-wrap gap-3">
      <button className={button} disabled={busy} onClick={() => run(() => load(token))}>Refresh live data</button>
      <button className={button} disabled={busy} onClick={() => run(async () => {
        try { await apiRequest('/auth/logout', { method: 'POST', token }) }
        finally { setToken(''); setData(null); setPassword('') }
      })}>Logout</button>
    </div>}
    {error && <p role="alert" className="text-red-400">{error}</p>}
    {busy && <p className="text-cyan-400">Loading live results...</p>}
    {data && generation && <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
      {[
        ['Generated papers', data.status.total_variants],
        ['Unique variants', data.statistics.unique_variants],
        ['Maximum IRT spread', data.fairness.maximum_spread],
        ['Validation', data.validation.passed ? 'PASS' : 'FAIL'],
      ].map(([label, value]) => <div key={label} className="rounded-xl bg-slate-950 p-4"><p className="text-sm text-slate-400">{label}</p><p className="text-2xl font-bold text-cyan-400">{value ?? 'Unavailable'}</p></div>)}
    </div>}
    {data && <details open={!generation}><summary className="cursor-pointer text-cyan-400">API response</summary><pre className="mt-3 max-h-96 overflow-auto whitespace-pre-wrap rounded-xl bg-slate-950 p-4 text-xs text-slate-200">{JSON.stringify(data, null, 2)}</pre></details>}
  </section>
}
