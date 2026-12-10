import { useState, useEffect } from 'react'
import {
  getSecurityAlerts,
  getForensicSummary,
} from './services/api.js'

export default function MonitoringPage({ session }) {
  const [summary, setSummary] = useState(null)
  const [alerts, setAlerts] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    if (session?.role !== 'auditor') return

    let active = true
    let busy = false

    async function load() {
      if (busy) return
      busy = true

      try {
        const [stats, events] = await Promise.all([
          getForensicSummary(session.token),
          getSecurityAlerts(session.token),
        ])

        if (!active) return

        setSummary(stats)
        setAlerts(events)
        setError('')
      } catch (err) {
        if (active) {
          setError(err.message)
          setSummary(null)
          setAlerts([])
        }
      } finally {
        busy = false
      }
    }

    load()
    const timer = setInterval(load, 10000)

    return () => {
      active = false
      clearInterval(timer)
    }
  }, [session])

  return (
    <div className="space-y-6">
      <p className="text-xs font-bold tracking-widest text-cyan-400">
        GHOST SENTINEL
      </p>

      <h1 className="text-3xl font-bold text-white">
        Insider Risk Monitoring
      </h1>

      {session?.role !== 'auditor' ? (
        <p className="rounded-xl bg-[#101827] p-6 text-amber-400">
          Sign in as an auditor to access security alerts.
        </p>
      ) : (
        <>
          <p className="text-sm text-slate-400">
            Live security alerts - refreshes every 10 seconds
          </p>

          {error && (
            <p className="text-red-400">{error}</p>
          )}

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {[
              ['Total Alerts', 'total_alerts', 'text-cyan-400'],
              ['Low Risk', 'LOW', 'text-emerald-400'],
              ['Medium Risk', 'MEDIUM', 'text-amber-400'],
              ['High Risk', 'HIGH', 'text-red-400'],
            ].map(([label, key, color]) => (
              <div key={key} className="rounded-2xl border border-slate-800 bg-[#101827] p-5">
                <p className="text-slate-400">{label}</p>
                <p className={'mt-3 text-3xl font-bold ' + color}>
                  {summary?.[key] ?? '-'}
                </p>
              </div>
            ))}
          </div>

          <section className="rounded-2xl border border-slate-800 bg-[#101827] p-5">
            <h2 className="mb-5 text-xl font-bold">
              Security Alert Feed
            </h2>

            <div className="space-y-3">
              {alerts.map(alert => (
                <div key={alert.alert_id} className="rounded-xl border border-slate-800 bg-[#080c14] p-4">
                  <div className="flex flex-wrap justify-between gap-3">
                    <p className="font-semibold text-white">
                      {alert.event_type}
                    </p>
                    <p className={
                      alert.risk_level === 'HIGH'
                        ? 'text-red-400'
                        : alert.risk_level === 'MEDIUM'
                          ? 'text-amber-400'
                          : 'text-emerald-400'
                    }>
                      {alert.risk_level}
                    </p>
                  </div>

                  <p className="mt-2 text-sm text-slate-400">
                    Actor: {alert.actor_id}
                  </p>

                  <p className="mt-2 text-sm">
                    {alert.reason}
                  </p>

                  <p className="mt-2 text-xs text-slate-500">
                    {new Date(alert.timestamp).toLocaleString()}
                    {' | '}{alert.status}
                  </p>
                </div>
              ))}

              {alerts.length === 0 && (
                <p className="text-slate-400">
                  {summary ? 'No security alerts recorded.' : 'Waiting for security data.'}
                </p>
              )}
            </div>
          </section>
        </>
      )}
    </div>
  )
}
