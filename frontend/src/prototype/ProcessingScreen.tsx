import { useEffect, useState } from 'react'
import { pipeline, tips } from './mock'

const STAGE_MS = 1100

/** Step 2 of the prototype: a simulated pipeline run, then `onDone`. */
export default function ProcessingScreen({ onDone }: { onDone: () => void }) {
  const [stage, setStage] = useState(0)
  const [tip, setTip] = useState(0)

  useEffect(() => {
    if (stage >= pipeline.length) {
      const t = setTimeout(onDone, 500)
      return () => clearTimeout(t)
    }
    const t = setTimeout(() => setStage((s) => s + 1), STAGE_MS)
    return () => clearTimeout(t)
  }, [stage, onDone])

  useEffect(() => {
    const t = setInterval(() => setTip((i) => (i + 1) % tips.length), 2600)
    return () => clearInterval(t)
  }, [])

  const pct = Math.round((Math.min(stage, pipeline.length) / pipeline.length) * 100)

  return (
    <div className="pt-grain flex min-h-[calc(100vh-56px)] items-center justify-center px-4 py-10">
      <div className="w-full max-w-xl">
        <div className="text-center">
          <div className="relative mx-auto size-28">
            <div className="pt-spin absolute inset-0 rounded-full border-4 border-orange-200 border-t-orange-600" />
            <div className="pt-float absolute inset-0 flex items-center justify-center text-5xl">🍲</div>
          </div>
          <h2 className="mt-5 text-3xl font-extrabold text-haldi-900">Dadi is explaining…</h2>
          <p key={tip} className="pt-slide-in mt-2 min-h-12 text-stone-600">
            {tips[tip]}
          </p>
        </div>

        <div className="mt-6 h-2 overflow-hidden rounded-full bg-haldi-100">
          <div className="relative h-full rounded-full bg-gradient-to-r from-amber-400 to-orange-600 transition-all duration-700" style={{ width: `${pct}%` }}>
            <div className="pt-shimmer absolute inset-0" />
          </div>
        </div>

        <ol className="mt-6 space-y-2">
          {pipeline.map((p, i) => {
            const state = i < stage ? 'done' : i === stage ? 'now' : 'todo'
            return (
              <li
                key={p.label}
                className={`pt-slide-in flex items-center gap-3 rounded-2xl px-4 py-3 transition ${
                  state === 'now' ? 'bg-white shadow-md ring-2 ring-orange-300' : state === 'done' ? 'bg-white/70' : 'bg-white/30 opacity-60'
                }`}
                style={{ animationDelay: `${i * 0.07}s` }}
              >
                <span className="text-2xl">{p.emoji}</span>
                <span className="flex-1">
                  <span className="block font-semibold text-stone-800">{p.label}</span>
                  <span className="block text-xs text-stone-500">{p.detail}</span>
                </span>
                <span className="w-6 text-center">
                  {state === 'done' ? (
                    <span className="pt-pop inline-block text-lg text-green-600">✓</span>
                  ) : state === 'now' ? (
                    <span className="pt-spin inline-block size-4 rounded-full border-2 border-orange-300 border-t-orange-600" />
                  ) : null}
                </span>
              </li>
            )
          })}
        </ol>
        <div className="mt-5 text-center">
          <button className="text-sm text-stone-500 underline" onClick={onDone}>
            Skip
          </button>
        </div>
      </div>
    </div>
  )
}
