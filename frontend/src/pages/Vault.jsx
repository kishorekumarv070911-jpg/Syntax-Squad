import LivePanel from './LivePanel.jsx'
import { useState, useEffect } from 'react'

import {
  ShieldCheck,
  LockKeyhole,
  Users,
  Clock,
  Fingerprint,
  RefreshCw,
  AlertTriangle,
  FileLock,
} from 'lucide-react'

function VaultCard({ title, value, description, icon: Icon }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

      <Icon size={26} className="mb-4 text-cyan-400" />

      <p className="text-sm text-slate-400">
        {title}
      </p>

      <h2 className="mt-3 text-3xl font-bold text-white">
        {value ?? '—'}
      </h2>

      <p className="mt-3 text-xs text-slate-500">
        {description}
      </p>

    </div>
  )
}

export default function Vault() {

  const [status, setStatus] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    let active = true

    async function loadStatus() {
      try {
        const response = await fetch('/demo-security/status', {
          cache: 'no-store',
          signal: AbortSignal.timeout(5000),
        })

        if (!response.ok) {
          throw new Error('Security backend unavailable')
        }

        const data = await response.json()

        if (active) {
          setStatus(data)
          setError('')
        }
      } catch {
        if (active) {
          setStatus(null)
          setError(
            'Unified security demo unavailable. Check port 8002.'
          )
        }
      } finally {
        if (active) setLoading(false)
      }
    }

    loadStatus()

    const timer = setInterval(loadStatus, 10000)

    return () => {
      active = false
      clearInterval(timer)
    }
  }, [refresh])

  function reload() {
    setLoading(true)
    setRefresh(value => value + 1)
  }

  const securityLayers = [
    {
      title: 'Ghost Vault',
      description: 'AES-256-GCM authenticated encryption',
      icon: LockKeyhole,
    },
    {
      title: 'Cerberus Lock',
      description: 'Three-out-of-five trustee authorization',
      icon: Users,
    },
    {
      title: 'Trusted Time-Lock',
      description: 'Independent examination time authorization',
      icon: Clock,
    },
    {
      title: 'Verifiable Assignment',
      description: 'Signed paper assignment verification',
      icon: Fingerprint,
    },
  ]

  return (
    <div className="space-y-6">
      <LivePanel mode="release" />

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <p className="text-xs font-bold tracking-[0.3em] text-cyan-400">
            CERBERUS SECURITY SYSTEM
          </p>

          <h1 className="mt-2 text-3xl font-bold text-white">
            Blind Assignment & Trustee Vault
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Cryptographic protection and controlled release
          </p>

        </div>

        <button
          onClick={reload}
          className="flex items-center gap-2 rounded-xl border border-slate-700 bg-[#101827] px-4 py-3 hover:border-cyan-400"
        >
          <RefreshCw size={18} />
          Refresh Status
        </button>

      </div>

      <div className="flex items-center gap-3 rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">

        <AlertTriangle className="shrink-0 text-amber-400" />

        <p className="text-sm text-amber-300">
          Unified synthetic security demonstration. Authenticate above for actual trustee and release status.
        </p>

      </div>

      {loading && (
        <p className="text-cyan-400">
          Loading security backend status...
        </p>
      )}

      {error && (
        <p className="rounded-xl bg-red-500/10 p-4 text-red-400">
          {error}
        </p>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        <VaultCard
          title="Encrypted Packages"
          value={status?.encrypted_packages}
          description="Synthetic demo packages"
          icon={FileLock}
        />

        <VaultCard
          title="Assigned Centres"
          value={status?.assigned_centres}
          description="Reported by the assignment engine"
          icon={Fingerprint}
        />

        <VaultCard
          title="Trustee Threshold"
          value="3/5"
          description="Required approvals, not actual approval count"
          icon={Users}
        />

        <VaultCard
          title="Security Backend"
          value={status ? 'Connected' : 'Unavailable'}
          description="Demonstration server connectivity"
          icon={ShieldCheck}
        />

      </div>

      <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

        <h2 className="mb-5 text-xl font-semibold text-white">
          Trustee Authorization
        </h2>

        <div className="grid grid-cols-2 gap-4 md:grid-cols-5">

          {[1, 2, 3, 4, 5].map(number => (

            <div
              key={number}
              className="rounded-xl border border-slate-800 bg-[#080c14] p-5 text-center"
            >

              <Users className="mx-auto mb-3 text-cyan-400" />

              <h3 className="font-semibold text-white">
                Trustee {number}
              </h3>

              <p className="mt-2 text-xs text-amber-400">
                Status unavailable
              </p>

            </div>

          ))}

        </div>

        <p className="mt-5 text-sm text-slate-400">
          Individual approval status requires the protected trustee API.
        </p>

      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

        <div className="flex items-center gap-3">

          <Clock className="text-cyan-400" />

          <h2 className="text-xl font-semibold text-white">
            Trusted Time-Lock
          </h2>

        </div>

        <p className="mt-5 text-sm text-slate-400">
          Scheduled demonstration release
        </p>

        <p className="mt-3 text-2xl font-bold text-white">
          {status?.scheduled_release
            ? new Date(status.scheduled_release).toLocaleString()
            : 'Unavailable'}
        </p>

        <p className="mt-4 text-sm text-amber-400">
          Scheduled time alone does not establish release authorization.
          Backend approval is mandatory.
        </p>

      </section>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">

        {securityLayers.map(({ title, description, icon: Icon }) => (

          <div
            key={title}
            className="rounded-2xl border border-slate-800 bg-[#101827] p-6"
          >

            <Icon className="mb-4 text-cyan-400" />

            <h2 className="text-lg font-bold text-white">
              {title}
            </h2>

            <p className="mt-2 text-sm text-slate-400">
              {description}
            </p>

            <p className="mt-4 text-xs text-amber-400">
              Integrated verification pending
            </p>

          </div>

        ))}

      </div>

    </div>
  )
}