import { useState } from 'react'
import { phantomApi, apiRequest } from '../services/phantomApi.js'

export default function LiveStatus({ generation = false }) {
  const [password, setPassword] = useState('')
  const [token, setToken] = useState('')
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function load(session) {
    const paths = generation ? [
      '/v1/generation/status',
      '/v1/generation/statistics',
      '/v1/fairness/report',
      '/v1/papers/validation'
    ] : [
      '/trustees/status',
      '/release/status'
    ]

    const results = await Promise.all(
      paths.map(path => apiRequest(path, { token: session }))
    )
    setData(Object.fromEntries(paths.map((p, i) => [p, results[i]])))
  }

  async function connect(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    setData(null)

    try {
      let session = token
      if (!session) {
        const result = await phantomApi.login('auditor', password)
        session = result.access_token
        setToken(session)
        setPassword('')
      }
      await load(session)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="my-6 rounded-2xl border border-slate-700 bg-[#101827] p-6 text-white">
      <h2 className="mb-4 text-xl font-bold text-cyan-400">
        {generation ? 'Live Generation and Fairness' : 'Live Security Status'}
      </h2>

      <form onSubmit={connect} className="flex flex-wrap gap-3">
        {!token && <input
          type="password"
          required
          placeholder="Runtime auditor password"
          value={password}
          onChange={e => setPassword(e.target.value)}
          className="rounded-lg bg-slate-950 p-3"
        />}
        <button disabled={busy} className="rounded-lg bg-cyan-700 px-5 py-3">
          {busy ? 'Loading...' : 'Load Live Data'}
        </button>
        {token && <button type="button"
          className="rounded-lg bg-slate-700 px-5 py-3"
          onClick={async () => {
            try {
              await apiRequest('/auth/logout', { method: 'POST', token })
            } finally {
              setToken('')
              setData(null)
            }
          }}>Logout</button>}
      </form>

      {error && <p className="mt-4 text-red-400">{error}</p>}

      {data && <pre className="mt-4 max-h-96 overflow-auto rounded-xl bg-slate-950 p-4 text-xs">
        {JSON.stringify(data, null, 2)}
      </pre>}
    </section>
  )
}
