import { useState, useEffect } from 'react'
import {
  getDemoStatus,
  getSpecification,
} from './services/api.js'

export default function GenerationPage() {
  const [data, setData] = useState(null)
  const [spec, setSpec] = useState(null)
  const [error, setError] = useState('')

  async function load() {
    try {
      const [status, specification] = await Promise.all([
        getDemoStatus(),
        getSpecification(),
      ])

      setData(status)
      setSpec(specification)
      setError('')
    } catch (err) {
      setError(err.message)
      setData(null)
      setSpec(null)
    }
  }

  useEffect(() => {
    load()
    const timer = setInterval(load, 10000)
    return () => clearInterval(timer)
  }, [])

  const generation = data?.generation
  const completed = generation?.status === 'HANDOFF_COMPLETE'

  const metrics = [
    ['Generated Papers', generation?.paper_count],
    ['Question Bank', generation?.question_count],
    ['Encrypted Packages', data?.encrypted_packages],
    ['IRT Fairness', generation
      ? generation.fairness_passed ? 'PASSED' : 'FAILED'
      : null],
  ]

  return (
    <div className="space-y-6">
      <p className="text-xs font-bold tracking-widest text-cyan-400">
        GHOST ASSEMBLY | IRT ENGINE
      </p>

      <h1 className="text-3xl font-bold text-white">
        Paper Generation & IRT Fairness
      </h1>

      <button
        onClick={load}
        className="rounded-xl border border-cyan-500/30 bg-cyan-500/10 px-5 py-3 text-cyan-400"
      >
        Refresh Generation Metrics
      </button>

      {error && <p className="text-red-400">{error}</p>}

      {!generation && (
        <p className="rounded-xl bg-[#101827] p-4 text-amber-400">
          Generation metrics unavailable. Check backend version.
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.map(([label, value]) => (
          <div key={label} className="rounded-2xl border border-slate-800 bg-[#101827] p-5">
            <p className="text-slate-400">{label}</p>
            <p className="mt-3 text-3xl font-bold text-cyan-400">
              {value ?? '-'}
            </p>
          </div>
        ))}
      </div>

      <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">
        <h2 className="mb-5 text-xl font-bold">
          Ghost Assembly Pipeline
        </h2>

        <div className="space-y-4">
          {[
            'Synthetic Question Bank',
            'Base Paper Assembly',
            'Paper Variant Generation',
            'IRT Fairness Validation',
            'Secure Encryption Handoff',
          ].map(stage => (
            <div key={stage} className="flex justify-between gap-3 rounded-xl bg-[#080c14] p-4">
              <span>{stage}</span>
              <span className={completed ? 'text-emerald-400' : 'text-amber-400'}>
                {completed ? 'COMPLETED' : 'UNVERIFIED'}
              </span>
            </div>
          ))}
        </div>
      </section>

      <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">
        <h2 className="mb-5 text-xl font-bold">
          Mathematical Fairness Report
        </h2>

        <div className="grid gap-4 sm:grid-cols-3">
          {[
            ['Maximum Score Spread', generation?.maximum_spread?.toFixed(4)],
            ['Allowed Score Spread', spec?.max_score_spread],
            ['Questions Per Paper', spec?.questions_per_paper],
          ].map(([label, value]) => (
            <div key={label} className="rounded-xl bg-[#080c14] p-5">
              <p className="text-sm text-slate-400">{label}</p>
              <p className="mt-3 text-2xl font-bold text-white">
                {value ?? '-'}
              </p>
            </div>
          ))}
        </div>
      </section>

      <p className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4 text-sm text-amber-400">
        Synthetic demonstration only. Assembly timing and authorization
        are simulated. No question content or encryption keys are displayed.
      </p>
    </div>
  )
}
