import { useState, useEffect } from 'react'
import {
  getReleaseStatus,
  getDemoStatus,
} from './services/api.js'

export default function VaultPage({ session }) {
  const [data, setData] = useState(null)
  const [demo, setDemo] = useState(null)
  const [error, setError] = useState('')
  const [now, setNow] = useState(Date.now())

  const allowed = [
    'authority', 'auditor', 'trustee', 'centre_admin'
  ].includes(session?.role)

  useEffect(() => {
    if (!allowed) return

    let active = true
    let busy = false

    async function load() {
      if (busy) return
      busy = true

      try {
        const [release, status] = await Promise.all([
          getReleaseStatus(session.token),
          getDemoStatus(),
        ])

        if (!active) return

        setData(release)
        setDemo(status)
        setError('')
      } catch (err) {
        if (active) {
          setError(err.message)
          setData(null)
          setDemo(null)
        }
      } finally {
        busy = false
      }
    }

    load()

    const refresh = setInterval(load, 5000)
    const clock = setInterval(() => setNow(Date.now()), 1000)

    return () => {
      active = false
      clearInterval(refresh)
      clearInterval(clock)
    }
  }, [session, allowed])

  const remaining = demo?.scheduled_release
    ? Math.max(0, Math.ceil(
        (new Date(demo.scheduled_release).getTime() - now) / 1000
      ))
    : null

  const countdown = remaining === null
    ? '-'
    : [
        Math.floor(remaining / 3600),
        Math.floor((remaining % 3600) / 60),
        remaining % 60,
      ].map(n => String(n).padStart(2, '0')).join(':')

  const metrics = [
    ['Assigned Centres', demo?.assigned_centres],
    ['Encrypted Packages', demo?.encrypted_packages],
    ['Trustee Shares', data
      ? `${data.shares_received}/${data.shares_required}`
      : null],
    ['Time Lock', data
      ? data.time_lock.time_reached ? 'TIME REACHED' : 'LOCKED'
      : null],
  ]

  return (
    <div className="space-y-6">
      <p className="text-xs font-bold tracking-widest text-cyan-400">
        CERBERUS LOCK | GHOST VAULT
      </p>

      <h1 className="text-3xl font-bold text-white">
        Assignment & Trustee Vault
      </h1>

      {!allowed ? (
        <p className="rounded-xl bg-[#101827] p-6 text-amber-400">
          Sign in with an authorized account to view the vault.
        </p>
      ) : (
        <>
          {error && <p className="text-red-400">{error}</p>}

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {metrics.map(([label, value]) => (
              <div key={label} className="rounded-2xl border border-slate-800 bg-[#101827] p-5">
                <p className="text-slate-400">{label}</p>
                <p className="mt-3 text-2xl font-bold text-cyan-400">
                  {value ?? '-'}
                </p>
              </div>
            ))}
          </div>

          <section className="rounded-2xl border border-cyan-500/20 bg-[#101827] p-8 text-center">
            <p className="text-sm tracking-widest text-cyan-400">
              TRUSTED TIME-LOCK
            </p>

            <p className="my-6 font-mono text-5xl font-bold text-white">
              {countdown}
            </p>

            <p className="text-sm text-slate-400">
              Scheduled release: {
                demo?.scheduled_release
                  ? new Date(demo.scheduled_release).toLocaleString()
                  : 'Unavailable'
              }
            </p>

            <p className="mt-4 text-sm text-slate-500">
              Display countdown only. Server enforces release time.
            </p>
          </section>

          <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">
            <h2 className="mb-5 text-xl font-bold">
              Secure Release Policy
            </h2>

            <div className="space-y-3">
              {[
                ['Threshold Shares', data
                  ? data.shares_received >= data.shares_required
                  : null],
                ['Scheduled Time Reached', data?.time_lock?.time_reached],
                ['Release Policy Satisfied', data?.policy_satisfied],
              ].map(([label, passed]) => (
                <div key={label} className="flex justify-between gap-3 rounded-xl bg-[#080c14] p-4">
                  <span>{label}</span>
                  <span className={
                    passed === true
                      ? 'text-emerald-400'
                      : 'text-amber-400'
                  }>
                    {passed === true
                      ? 'SATISFIED'
                      : passed === false ? 'PENDING' : 'UNKNOWN'}
                  </span>
                </div>
              ))}
            </div>

            <p className="mt-5 text-xl font-bold text-cyan-400">
              {data?.status ?? 'Status unavailable'}
            </p>
          </section>

          <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">
            <h2 className="mb-4 text-xl font-bold">
              Cerberus Trustee Status
            </h2>

            <pre className="overflow-auto whitespace-pre-wrap rounded-xl bg-[#080c14] p-4 text-sm text-slate-300">
              {data
                ? JSON.stringify(data.trustees, null, 2)
                : 'Waiting for trustee status'}
            </pre>
          </section>

          <p className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4 text-sm text-amber-400">
            Synthetic demonstration with simulated trustee approvals.
            Individual paper release still requires valid centre
            authentication and a verified QR credential.
          </p>
        </>
      )}
    </div>
  )
}
