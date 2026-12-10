import { useState } from 'react'
import {
  createAuditCheckpoint,
  verifyAudit,
  getAuditTimeline,
} from './services/api.js'

export default function AuditPage({ session }) {
  const [verification, setVerification] = useState(null)
  const [report, setReport] = useState(null)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function execute(action) {
    setBusy(true)
    setError('')
    setMessage('')
    setVerification(null)
    setReport(null)

    try {
      if (action === 'checkpoint') {
        await createAuditCheckpoint(session.token)
        setMessage('Signed checkpoint created successfully.')
      }

      const result = await verifyAudit(session.token)
      setVerification(result)

      const timeline = await getAuditTimeline(session.token)
      setReport(timeline)

    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const buttonClass =
    'rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-5 py-3 text-sm font-bold text-cyan-400 hover:bg-cyan-500/20 disabled:opacity-50'

  return (
    <div className="space-y-6">
      <p className="text-xs font-bold tracking-widest text-cyan-400">
        GHOST WITNESS | TIME MACHINE
      </p>

      <h1 className="text-3xl font-bold text-white">
        Access Management & Audit
      </h1>

      {session?.role !== 'auditor' ? (
        <p className="rounded-xl bg-[#101827] p-6 text-amber-400">
          Sign in as an auditor to access audit records.
        </p>
      ) : (
        <>
          <div className="flex flex-wrap gap-3">
            <button
              className={buttonClass}
              disabled={busy}
              onClick={() => execute('checkpoint')}
            >
              Create Signed Checkpoint
            </button>

            <button
              className={buttonClass}
              disabled={busy}
              onClick={() => execute('verify')}
            >
              Verify Audit Integrity
            </button>

            <button
              className={buttonClass}
              disabled={busy}
              onClick={() => execute('timeline')}
            >
              Reconstruct Timeline
            </button>
          </div>

          {busy && <p>Processing audit records...</p>}
          {message && <p className="text-emerald-400">{message}</p>}
          {error && <p className="text-red-400">{error}</p>}

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[
              ['Audit Status', verification?.status],
              ['Total Records', verification?.current_records],
              ['Verified Records', verification?.verified_records],
              ['Unverified Records', verification?.unverified_tail],
            ].map(([label, value]) => (
              <div key={label} className="rounded-2xl border border-slate-800 bg-[#101827] p-5">
                <p className="text-slate-400">{label}</p>
                <p className="mt-3 break-words text-xl font-bold text-cyan-400">
                  {value ?? '-'}
                </p>
              </div>
            ))}
          </div>

          {verification && (
            <div className="rounded-xl border border-slate-800 bg-[#101827] p-5">
              <p className={verification.valid ? 'text-emerald-400' : 'text-red-400'}>
                {verification.reason}
              </p>
            </div>
          )}

          <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">
            <h2 className="mb-5 text-xl font-bold">
              Security Incident Timeline
            </h2>

            {!report && (
              <p className="text-slate-400">
                Select Reconstruct Timeline to load audit records.
              </p>
            )}

            <div className="space-y-4">
              {report?.timeline?.map(event => (
                <div key={event.event_id} className="rounded-xl border-l-2 border-cyan-500 bg-[#080c14] p-4">
                  <div className="flex flex-wrap justify-between gap-3">
                    <p className="font-bold text-white">
                      {event.event_type}
                    </p>

                    <p className={
                      event.integrity_status === 'VERIFIED'
                        ? 'text-emerald-400'
                        : 'text-amber-400'
                    }>
                      {event.integrity_status}
                    </p>
                  </div>

                  <p className="mt-2 text-sm text-slate-400">
                    Actor: {event.actor_id}
                  </p>

                  <p className="mt-2 text-sm">
                    {event.description}
                  </p>

                  <p className="mt-2 text-xs text-slate-500">
                    {new Date(event.timestamp).toLocaleString()}
                    {' | Risk: '}{event.risk_level}
                  </p>
                </div>
              ))}
            </div>
          </section>
        </>
      )}
    </div>
  )
}
