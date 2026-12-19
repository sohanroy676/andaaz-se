import { useEffect, useState } from 'react'
import { api, type Job } from '../api'
import { go } from '../router'

// Backend stages grouped into the five steps the cook's family sees.
const PHASES: { label: string; stages: string[] }[] = [
  { label: 'Listening', stages: ['created', 'uploaded', 'ingest', 'transcribe'] },
  { label: 'Understanding', stages: ['utterances', 'timeline'] },
  { label: 'Finding andaaz moments', stages: ['windows'] },
  { label: 'Watching', stages: ['vision'] },
  { label: 'Writing', stages: ['agent', 'validate', 'clips'] },
]

function phaseIndex(stage: string): number {
  if (stage === 'done') return PHASES.length
  const i = PHASES.findIndex((p) => p.stages.includes(stage))
  return i < 0 ? 0 : i
}

export default function Processing({ jobId }: { jobId: string }) {
  const [job, setJob] = useState<Job | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let alive = true
    let timer: ReturnType<typeof setTimeout>
    const poll = async () => {
      try {
        const j = await api.job(jobId)
        if (!alive) return
        setJob(j)
        if (j.status === 'needs_review') return go(`/recipe/${jobId}/ask`)
        if (j.status === 'ready') return go(`/recipe/${jobId}`)
        if (j.status === 'error') return
      } catch (err) {
        if (alive) setError(err instanceof Error ? err.message : String(err))
      }
      timer = setTimeout(poll, 1500)
    }
    poll()
    return () => {
      alive = false
      clearTimeout(timer)
    }
  }, [jobId])

  const current = job ? phaseIndex(job.stage) : 0
  const failed = job?.status === 'error'

  async function retry() {
    await api.retry(jobId)
    window.location.reload()
  }

  return (
    <div className="card mx-auto max-w-md space-y-4">
      <h1 className="text-xl font-bold text-haldi-900">Making the recipe…</h1>
      <ol className="space-y-2">
        {PHASES.map((p, i) => {
          const state = i < current ? 'done' : i === current ? (failed ? 'failed' : 'active') : 'todo'
          return (
            <li key={p.label} className="flex items-center gap-3">
              <span
                className={
                  'flex h-7 w-7 items-center justify-center rounded-full text-sm ' +
                  (state === 'done'
                    ? 'bg-emerald-600 text-white'
                    : state === 'active'
                      ? 'animate-pulse bg-haldi-500 text-white'
                      : state === 'failed'
                        ? 'bg-red-600 text-white'
                        : 'bg-stone-200 text-stone-500')
                }
              >
                {state === 'done' ? '✓' : state === 'failed' ? '!' : i + 1}
              </span>
              <span className={state === 'todo' ? 'text-stone-400' : 'font-medium'}>{p.label}</span>
            </li>
          )
        })}
      </ol>
      {job?.private_mode && <p className="text-sm text-emerald-800">🔒 Private mode: Amazon Nova only.</p>}
      {(failed || error) && (
        <div className="space-y-2 rounded-lg bg-red-50 p-3 text-sm text-red-800">
          <p>Something went wrong: {job?.error ?? error}</p>
          {failed && (
            <button className="btn-primary" onClick={retry}>
              Retry
            </button>
          )}
        </div>
      )}
    </div>
  )
}
