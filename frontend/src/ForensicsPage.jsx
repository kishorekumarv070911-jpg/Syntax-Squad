import { useState } from 'react'
import { analyzeLeak } from './services/api.js'

export default function ForensicsPage({ session }) {
  const [text, setText] = useState('')
  const [report, setReport] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const questions = text.split(/\r?\n/)
    .map(line => line.trim())
    .filter(Boolean)

  async function investigate() {
    setError('')
    setReport(null)
    setBusy(true)

    try {
      const result = await analyzeLeak(
        session.token,
        questions
      )
      setReport(result)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const analysis = report?.leak_analysis

  return (
    <div className="space-y-6">
      <p className="text-xs font-bold tracking-widest text-cyan-400">
        GHOST FORENSIC INTELLIGENCE
      </p>

      <h1 className="text-3xl font-bold text-white">
        Forensic Investigation
      </h1>

      {session?.role !== 'auditor' ? (
        <p className="rounded-xl bg-[#101827] p-6 text-amber-400">
          Sign in as an auditor to investigate suspected leaks.
        </p>
      ) : (
        <>
          <section className="rounded-2xl border border-slate-800 bg-[#101827] p-6">
            <h2 className="mb-3 text-xl font-bold">
              Submit Suspected Leak
            </h2>

            <p className="mb-4 text-sm text-slate-400">
              Enter 20 to 90 synthetic examination questions.
              Place one question on each line.
            </p>

            <textarea
              value={text}
              onChange={e => {
                setText(e.target.value)
                setReport(null)
              }}
              disabled={busy}
              rows={10}
              placeholder="Enter suspected question text..."
              className="w-full rounded-xl border border-slate-700 bg-[#080c14] p-4 text-white"
            />

            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              <p className="text-sm text-slate-400">
                Questions entered: {questions.length}
              </p>

              <button
                disabled={
                  busy ||
                  questions.length < 20 ||
                  questions.length > 90 ||
                  questions.some(q => q.length > 2000)
                }
                onClick={investigate}
                className="rounded-xl bg-cyan-600 px-5 py-3 font-bold text-white disabled:opacity-40"
              >
                {busy ? 'Analyzing...' : 'Analyze Suspected Leak'}
              </button>
            </div>

            {error && (
              <p className="mt-4 text-red-400">{error}</p>
            )}
          </section>

          {report && (
            <>
              <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                {[
                  ['Submitted', analysis.total_questions, 'text-cyan-400'],
                  ['Matched', analysis.matched_count, 'text-emerald-400'],
                  ['Uncertain', analysis.uncertain_count, 'text-amber-400'],
                  ['Unmatched', analysis.unmatched_count, 'text-slate-300'],
                ].map(([label, value, color]) => (
                  <div key={label} className="rounded-2xl border border-slate-800 bg-[#101827] p-5">
                    <p className="text-slate-400">{label}</p>
                    <p className={'mt-3 text-3xl font-bold ' + color}>
                      {value}
                    </p>
                  </div>
                ))}
              </div>

              {[
                ['Leak Detector Results', analysis.results],
                ['Ambiguity Engine - Possible Sources', report.attribution],
                ['Blast Radius - Potential Exposure', report.blast_radius],
                ['Analysis Limitations', analysis.limitations],
              ].map(([label, data]) => (
                <section key={label} className="rounded-2xl border border-slate-800 bg-[#101827] p-6">
                  <h2 className="mb-4 text-xl font-bold text-cyan-400">
                    {label}
                  </h2>

                  <pre className="max-h-96 overflow-auto whitespace-pre-wrap break-words rounded-xl bg-[#080c14] p-4 text-sm text-slate-300">
                    {JSON.stringify(data, null, 2)}
                  </pre>
                </section>
              ))}

              <p className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4 text-amber-400">
                Possible matches are investigative evidence,
                not proof of individual guilt.
                Recovery authorization: {
                  report.recovery_authorized
                    ? 'Granted'
                    : 'Not granted'
                }
              </p>
            </>
          )}
        </>
      )}
    </div>
  )
}
