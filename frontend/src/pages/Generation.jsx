import LivePanel from './LivePanel.jsx'
import { useEffect, useState } from 'react'

import {
  Database,
  FileText,
  Users,
  Layers,
  Activity,
  ShieldCheck,
  AlertTriangle,
  RefreshCw,
  BarChart3,
} from 'lucide-react'

import { getSpecification } from '../services/api.js'

function MetricCard({ title, value, icon: Icon, description }) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-[#101827] p-5">
      <div className="flex items-center justify-between gap-3">
        <p className="text-sm text-slate-400">{title}</p>
        <Icon size={24} className="text-cyan-400" />
      </div>

      <h2 className="mt-4 text-3xl font-bold text-white">
        {value ?? '—'}
      </h2>

      <p className="mt-2 text-xs text-slate-500">
        {description}
      </p>
    </div>
  )
}

export default function Generation() {
  const [spec, setSpec] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [refresh, setRefresh] = useState(0)

  useEffect(() => {
    let active = true

    async function load() {
      try {
        const data = await getSpecification()

        if (active) {
          setSpec(data)
          setError('')
        }
      } catch {
        if (active) {
          setSpec(null)
          setError('Specification API unavailable.')
        }
      } finally {
        if (active) setLoading(false)
      }
    }

    load()

    return () => {
      active = false
    }
  }, [refresh])

  function reload() {
    setLoading(true)
    setRefresh(value => value + 1)
  }

  const stages = [
    'Synthetic question bank preparation',
    'Disjoint base paper generation',
    'Difficulty-matched replacements',
    'Topic and setter quota validation',
    'IRT fairness validation',
    'Paper DNA registration',
    'Secure handover for encryption',
  ]

  return (
    <div className="space-y-6">
      <LivePanel mode="generation" />

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-xs font-bold tracking-[0.3em] text-cyan-400">
            QUANTUM PAPER ENGINE
          </p>

          <h1 className="mt-2 text-3xl font-bold text-white">
            Paper Generation & IRT Fairness
          </h1>

          <p className="mt-2 text-sm text-slate-400">
            Examination assembly and mathematical fairness
          </p>
        </div>

        <button
          onClick={reload}
          className="flex items-center gap-2 rounded-xl border border-slate-700 bg-[#101827] px-4 py-3 hover:border-cyan-400"
        >
          <RefreshCw size={17} />
          Refresh
        </button>
      </div>

      <div className="flex items-center gap-3 rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">
        <AlertTriangle className="shrink-0 text-amber-400" />

        <p className="text-sm text-amber-300">
          The cards below are specification targets. Authenticate above for measured generation and fairness results.
        </p>
      </div>

      {loading && (
        <p className="text-sm text-cyan-400">
          Loading examination specification...
        </p>
      )}

      {error && (
        <p className="rounded-xl bg-red-500/10 p-4 text-red-400">
          {error}
        </p>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        <MetricCard
          title="Question Bank"
          value={spec?.total_questions?.toLocaleString()}
          icon={Database}
          description="Required synthetic questions"
        />

        <MetricCard
          title="Paper Variants"
          value={spec?.total_papers}
          icon={FileText}
          description="Required distinct variants"
        />

        <MetricCard
          title="Question Setters"
          value={spec?.total_setters}
          icon={Users}
          description="Required setter count"
        />

        <MetricCard
          title="Topics"
          value={spec?.total_topics}
          icon={Layers}
          description="Examination topic count"
        />

      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

          <div className="mb-6 flex items-center gap-3">
            <ShieldCheck className="text-cyan-400" />
            <h2 className="text-lg font-semibold text-white">
              Paper Generation Pipeline
            </h2>
          </div>

          <div className="space-y-3">
            {stages.map((stage, index) => (
              <div
                key={stage}
                className="flex items-center gap-4 rounded-xl bg-[#080c14] p-4"
              >
                <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-cyan-500/10 font-bold text-cyan-400">
                  {index + 1}
                </span>

                <p className="flex-1 text-sm text-slate-300">
                  {stage}
                </p>

                <span className="text-xs text-amber-400">
                  Unverified
                </span>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">

          <div className="mb-6 flex items-center gap-3">
            <BarChart3 className="text-cyan-400" />
            <h2 className="text-lg font-semibold text-white">
              IRT Fairness Validation
            </h2>
          </div>

          <div className="mb-6 rounded-xl border border-cyan-500/20 bg-cyan-500/5 p-5">
            <p className="text-sm text-slate-400">
              Maximum permitted expected-score spread
            </p>

            <h3 className="mt-2 text-4xl font-bold text-cyan-400">
              {spec?.max_score_spread ?? '—'}
            </h3>

            <p className="mt-2 text-xs text-slate-500">
              Marks — acceptance threshold
            </p>
          </div>

          <div className="space-y-4">
            {[-1, 0, 1].map(ability => (
              <div
                key={ability}
                className="rounded-xl bg-[#080c14] p-5"
              >
                <div className="flex justify-between">
                  <p className="text-sm text-slate-300">
                    Ability Level: {ability}
                  </p>

                  <Activity
                    size={18}
                    className="text-slate-500"
                  />
                </div>

                <p className="mt-3 text-xl font-bold text-white">
                  —
                </p>

                <p className="mt-2 text-xs text-amber-400">
                  Actual spread not yet available
                </p>
              </div>
            ))}
          </div>

        </section>

      </div>

      <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">
        <h2 className="mb-5 text-lg font-semibold text-white">
          Paper Validation Requirements
        </h2>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-700 text-slate-400">
              <tr>
                <th className="p-3">Constraint</th>
                <th className="p-3">Required Value</th>
                <th className="p-3">Validation</th>
              </tr>
            </thead>

            <tbody>
              {[
                ['Questions per paper', spec?.questions_per_paper],
                ['Questions per topic', 9],
                ['Maximum questions per setter', 6],
                ['Difficulty range', '-2.5 to +2.5'],
                ['Disjoint base papers', 15],
                ['Reserve questions', '1,650'],
                ['Replacements per variant', '12–15'],
                ['Marks per question', 1],
              ].map(([label, value]) => (
                <tr
                  key={label}
                  className="border-b border-slate-800"
                >
                  <td className="p-3 text-slate-300">{label}</td>

                  <td className="p-3 font-semibold text-white">
                    {value ?? '—'}
                  </td>

                  <td className="p-3 text-amber-400">
                    Pending
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

    </div>
  )
}