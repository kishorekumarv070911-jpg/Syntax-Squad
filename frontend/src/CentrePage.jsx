import { useState } from 'react'
import {
  issueCentreQR,
  downloadExamPaper,
} from './services/api.js'

export default function CentrePage({ session }) {
  const [centre, setCentre] = useState('C001')
  const [credential, setCredential] = useState('')
  const [result, setResult] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const buttonClass =
    'rounded-xl bg-cyan-600 px-5 py-3 font-bold text-white disabled:opacity-40'

  async function generateQR() {
    setBusy(true)
    setError('')
    setMessage('')
    setResult(null)

    try {
      const data = await issueCentreQR(
        session.token, centre
      )
      setResult(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function retrievePaper() {
    setBusy(true)
    setError('')
    setMessage('')

    try {
      const data = await downloadExamPaper(
        session.token,
        credential.trim()
      )
      setMessage(
        `Paper download initiated: ${data.size_bytes} bytes`
      )
      setCredential('')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function copyCredential() {
    try {
      await navigator.clipboard.writeText(result.qr_token)
      setMessage('Credential copied for local demo transfer.')
    } catch {
      setError('Clipboard unavailable. Copy the credential manually.')
    }
  }

  return (
    <div className="space-y-6">
      <p className="text-xs font-bold tracking-widest text-cyan-400">
        GHOST QR | SECURE RELEASE
      </p>

      <h1 className="text-3xl font-bold text-white">
        Centre Portal & Ghost QR
      </h1>

      {session?.role === 'authority' ? (
        <section className="space-y-5 rounded-2xl border border-slate-800 bg-[#101827] p-6">
          <h2 className="text-xl font-bold">
            Authority - QR Issuance
          </h2>

          <label className="block text-sm text-slate-400">
            Select Examination Centre
          </label>

          <select
            value={centre}
            disabled={busy}
            onChange={e => {
              setCentre(e.target.value)
              setResult(null)
              setMessage('')
            }}
            className="w-full rounded-xl border border-slate-700 bg-[#080c14] p-3"
          >
            {Array.from({ length: 500 }, (_, i) => {
              const id = 'C' + String(i + 1).padStart(3, '0')
              return <option key={id}>{id}</option>
            })}
          </select>

          <button
            className={buttonClass}
            disabled={busy}
            onClick={generateQR}
          >
            {busy ? 'Generating...' : 'Generate Secure QR'}
          </button>

          {result && (
            <div className="space-y-4 rounded-xl bg-[#080c14] p-5">
              <p className="font-bold text-emerald-400">
                Signed credential issued
              </p>

              <p>Centre: {result.centre_id}</p>
              <p>Credential size: {result.size_bytes} bytes</p>

              {result.qr_png_base64 && (
                <img
                  alt="Signed centre QR credential"
                  className="w-64 rounded-lg bg-white"
                  src={'data:image/png;base64,' + result.qr_png_base64}
                />
              )}

              <textarea
                readOnly
                value={result.qr_token}
                rows={4}
                className="w-full rounded-xl border border-slate-700 bg-[#101827] p-3 text-sm"
              />

              <button
                className={buttonClass}
                onClick={copyCredential}
              >
                Copy QR Credential
              </button>

              <p className="text-xs text-amber-400">
                Keep this credential private.
              </p>
            </div>
          )}
        </section>
      ) : session?.role === 'centre_admin' ? (
        <section className="space-y-5 rounded-2xl border border-slate-800 bg-[#101827] p-6">
          <h2 className="text-xl font-bold">
            Centre Administrator
          </h2>

          <p className="text-cyan-400">
            Assigned centre: {session.centreId}
          </p>

          <textarea
            rows={5}
            value={credential}
            disabled={busy}
            onChange={e => setCredential(e.target.value)}
            placeholder="Paste signed centre QR credential"
            className="w-full rounded-xl border border-slate-700 bg-[#080c14] p-4"
          />

          <button
            className={buttonClass}
            disabled={
              busy ||
              !credential.trim() ||
              credential.trim().length > 200
            }
            onClick={retrievePaper}
          >
            {busy ? 'Verifying...' : 'Verify & Download Paper'}
          </button>

          <p className="text-sm text-slate-400">
            The backend verifies centre identity,
            credential signature, trustee approval
            and scheduled release time.
          </p>
        </section>
      ) : (
        <p className="rounded-xl bg-[#101827] p-6 text-amber-400">
          Sign in as the authority or a centre administrator.
        </p>
      )}

      {message && (
        <p className="rounded-xl bg-emerald-500/10 p-4 text-emerald-400">
          {message}
        </p>
      )}

      {error && (
        <p className="rounded-xl bg-red-500/10 p-4 text-red-400">
          {error}
        </p>
      )}

      <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">
        <h2 className="mb-3 text-xl font-bold">
          Blackout Mode
        </h2>
        <p className="text-slate-400">
          Offline release engine implemented.
          Offline delivery interface pending integration.
        </p>
      </section>
    </div>
  )
}
