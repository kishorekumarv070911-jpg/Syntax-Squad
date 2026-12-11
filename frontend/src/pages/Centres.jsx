import LivePanel from './LivePanel.jsx'
import { useEffect, useState } from 'react'

import {
  Building2,
  Wifi,
  WifiOff,
  QrCode,
  ShieldCheck,
  LockKeyhole,
  RefreshCw,
  AlertTriangle,
  FileLock,
  Fingerprint,
} from 'lucide-react'

import { getSpecification } from '../services/api.js'


function CentreCard({ title, value, icon: Icon, description }) {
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


export default function Centres() {

  const [spec, setSpec] = useState(null)
  const [status, setStatus] = useState(null)
  const [refresh, setRefresh] = useState(0)
  const [loading, setLoading] = useState(true)

  useEffect(() => {

    let active = true

    async function loadData() {

      const results = await Promise.allSettled([
        getSpecification(),

        fetch('/demo-security/status', {
          cache: 'no-store',
          signal: AbortSignal.timeout(5000),
        }).then(response => {
          if (!response.ok) {
            throw new Error('Security backend unavailable')
          }

          return response.json()
        }),
      ])

      if (!active) return

      setSpec(
        results[0].status === 'fulfilled'
          ? results[0].value
          : null
      )

      setStatus(
        results[1].status === 'fulfilled'
          ? results[1].value
          : null
      )

      setLoading(false)
    }

    loadData()

    const timer = setInterval(loadData, 10000)

    return () => {
      active = false
      clearInterval(timer)
    }

  }, [refresh])


  const securityChecks = [
    'Centre identity verification',
    'Centre-specific paper assignment',
    'Signed release token validation',
    'Trustee authorization',
    'Independent examination time authorization',
    'Token expiry verification',
    'Offline payload size validation',
  ]


  return (
    <div className="space-y-6">
      <LivePanel mode="release" />

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <p className="text-xs font-bold tracking-[0.3em] text-cyan-400">
            GHOST DISTRIBUTION SYSTEM
          </p>

          <h1 className="mt-2 text-3xl font-bold text-white">
            Centre Portal & Offline QR
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Secure online and offline examination distribution
          </p>

        </div>

        <button
          onClick={() => {
            setLoading(true)
            setRefresh(value => value + 1)
          }}
          className="flex items-center gap-2 rounded-xl border border-slate-700 bg-[#101827] px-4 py-3 hover:border-cyan-400"
        >

          <RefreshCw size={18} />
          Refresh Data

        </button>

      </div>


      <div className="flex items-center gap-3 rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">

        <AlertTriangle className="shrink-0 text-amber-400" />

        <p className="text-sm text-amber-300">
          Synthetic examination environment.
          Centre counts are specification targets.
          Authenticated release status is available above; QR retrieval requires the authorized backend workflow.
        </p>

      </div>


      {loading && (
        <p className="text-sm text-cyan-400">
          Retrieving centre information...
        </p>
      )}

      {!loading && (!spec || !status) && (
        <p className="rounded-xl bg-red-500/10 p-4 text-sm text-red-400">
          One or more backend services are unavailable.
          Check ports 8010 and 8002.
        </p>
      )}


      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        <CentreCard
          title="Total Centres"
          value={spec?.total_centres}
          icon={Building2}
          description="Required examination centres"
        />

        <CentreCard
          title="Online Centres"
          value={spec?.online_centres}
          icon={Wifi}
          description="Specification target"
        />

        <CentreCard
          title="Offline Centres"
          value={spec?.offline_centres}
          icon={WifiOff}
          description="Blackout Mode target"
        />

        <CentreCard
          title="Assigned Centres"
          value={status?.assigned_centres}
          icon={Fingerprint}
          description="Security demo backend result"
        />

      </div>


      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

          <div className="mb-6 flex items-center gap-3">

            <QrCode className="text-cyan-400" />

            <h2 className="text-xl font-semibold text-white">
              Ghost QR Release
            </h2>

          </div>

          <div className="flex flex-col items-center rounded-2xl border border-dashed border-slate-700 bg-[#080c14] p-10">

            <LockKeyhole
              size={80}
              className="mb-6 text-slate-600"
            />

            <h3 className="font-bold text-white">
              Protected Release Token
            </h3>

            <p className="mt-3 text-center text-sm text-slate-400">
              A signed QR token will be available only
              through the authorized backend workflow.
            </p>

            <span className="mt-5 rounded-full bg-amber-500/10 px-4 py-2 text-xs text-amber-400">
              Authentication integration pending
            </span>

          </div>

          <div className="mt-5 rounded-xl bg-[#080c14] p-5">

            <p className="text-sm text-slate-400">
              Maximum encoded payload
            </p>

            <h3 className="mt-2 text-3xl font-bold text-cyan-400">
              {spec?.max_offline_payload_bytes ?? '—'} bytes
            </h3>

            <p className="mt-2 text-xs text-slate-500">
              Required limit — actual payload not measured
            </p>

          </div>

        </section>


        <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

          <div className="mb-6 flex items-center gap-3">

            <WifiOff className="text-amber-400" />

            <h2 className="text-xl font-semibold text-white">
              Blackout Mode
            </h2>

          </div>

          <div className="space-y-4">

            <div className="rounded-xl bg-[#080c14] p-5">

              <FileLock className="mb-3 text-cyan-400" />

              <p className="text-sm text-slate-400">
                Encrypted Demo Packages
              </p>

              <h3 className="mt-2 text-3xl font-bold text-white">
                {status?.encrypted_packages ?? '—'}
              </h3>

            </div>

            <div className="rounded-xl bg-[#080c14] p-5">

              <h3 className="font-semibold text-white">
                Offline Distribution Workflow
              </h3>

              <div className="mt-4 space-y-4">

                {[
                  'Prepare encrypted examination bundle',
                  'Pre-stage bundle at examination centre',
                  'Deliver authorized signed release payload',
                  'Verify centre identity and release conditions',
                  'Retrieve authorized examination paper',
                ].map((step, index) => (

                  <div
                    key={step}
                    className="flex items-center gap-3"
                  >

                    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-cyan-500/10 text-sm font-bold text-cyan-400">
                      {index + 1}
                    </span>

                    <p className="text-sm text-slate-300">
                      {step}
                    </p>

                  </div>

                ))}

              </div>

            </div>

            <p className="text-xs text-amber-400">
              Planned workflow. Integrated offline retrieval
              requires end-to-end verification.
            </p>

          </div>

        </section>

      </div>


      <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

        <div className="mb-6 flex items-center gap-3">

          <ShieldCheck className="text-cyan-400" />

          <h2 className="text-xl font-semibold text-white">
            Distribution Security Checklist
          </h2>

        </div>

        <div className="space-y-3">

          {securityChecks.map(check => (

            <div
              key={check}
              className="flex items-center justify-between gap-4 rounded-xl bg-[#080c14] p-4"
            >

              <p className="text-sm text-slate-300">
                {check}
              </p>

              <span className="rounded-full bg-amber-500/10 px-3 py-1 text-xs text-amber-400">
                Unverified
              </span>

            </div>

          ))}

        </div>

      </section>

    </div>
  )
}