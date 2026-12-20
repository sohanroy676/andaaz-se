import { useEffect, useRef, useState } from 'react'
import Illustration from './Illustrations'
import type { MockAmount, MockStep } from './mock'

const PROV: Record<MockAmount['provenance'], { icon: string; label: string; cls: string }> = {
  said: { icon: '🗣️', label: 'Dadi said', cls: 'bg-sky-50 text-sky-800 ring-sky-200' },
  seen: { icon: '👀', label: 'Seen in video', cls: 'bg-emerald-50 text-emerald-800 ring-emerald-200' },
  inferred: { icon: '🧠', label: 'Our estimate', cls: 'bg-violet-50 text-violet-800 ring-violet-200' },
}

const HEAT: Record<NonNullable<MockStep['heat']>, string> = { low: '🔥', medium: '🔥🔥', high: '🔥🔥🔥' }

/** Words that appear one by one. */
function Words({ text, delay = 0, step = 0.045 }: { text: string; delay?: number; step?: number }) {
  return (
    <>
      {text.split(' ').map((w, i) => (
        <span key={i} className="pt-word" style={{ animationDelay: `${delay + i * step}s` }}>
          {w}&nbsp;
        </span>
      ))}
    </>
  )
}

function Slide({ step, total, cls }: { step: MockStep; total: number; cls: string }) {
  return (
    <article className={`absolute inset-0 flex flex-col overflow-y-auto rounded-3xl bg-white p-6 shadow-xl ring-1 ring-haldi-100 ${cls}`}>
      <div className="flex items-center justify-between text-sm">
        <span className="rounded-full bg-orange-100 px-3 py-1 font-bold text-orange-700">
          Step {step.n} <span className="font-normal text-orange-500">of {total}</span>
        </span>
        <span className="flex gap-2 text-stone-500">
          {step.heat && (
            <span className="pt-pop rounded-full bg-red-50 px-2.5 py-1 text-red-700" style={{ animationDelay: '0.5s' }}>
              {HEAT[step.heat]} {step.heat}
            </span>
          )}
          {step.time && (
            <span className="pt-pop rounded-full bg-stone-100 px-2.5 py-1" style={{ animationDelay: '0.6s' }}>
              ⏱ {step.time}
            </span>
          )}
        </span>
      </div>

      <div className="pt-pop mx-auto my-3 h-36 w-full max-w-xs rounded-2xl bg-gradient-to-b from-amber-50 to-orange-50 sm:h-40" style={{ animationDelay: '0.1s' }}>
        <Illustration art={step.art} />
      </div>

      <h2 className="text-3xl font-extrabold leading-tight text-haldi-900">
        <Words text={step.title} delay={0.15} step={0.07} />
      </h2>
      <p className="mt-2 text-lg leading-relaxed text-stone-700">
        <Words text={step.text} delay={0.35} step={0.03} />
      </p>

      {step.amounts.length > 0 && (
        <div className="mt-4 flex flex-wrap gap-2">
          {step.amounts.map((a, i) => (
            <div
              key={a.name}
              className="pt-pop flex items-center gap-3 rounded-2xl bg-amber-50 px-3 py-2 ring-1 ring-amber-200"
              style={{ animationDelay: `${0.7 + i * 0.12}s` }}
            >
              <span className="text-2xl">{a.emoji}</span>
              <span>
                <span className="block text-lg font-bold text-stone-900">
                  {a.range} <span className="font-medium text-stone-600">{a.name}</span>
                </span>
                <span className="flex items-center gap-1.5 text-xs">
                  <span className="italic text-stone-500">"{a.said}"</span>
                  <span className={`rounded-full px-1.5 py-0.5 ring-1 ${PROV[a.provenance].cls}`}>
                    {PROV[a.provenance].icon} {PROV[a.provenance].label}
                  </span>
                </span>
              </span>
            </div>
          ))}
        </div>
      )}

      <blockquote className="pt-slide-in mt-4 rounded-2xl border-l-4 border-orange-400 bg-orange-50/60 px-4 py-2 text-stone-700" style={{ animationDelay: '0.9s' }}>
        <span className="mr-1">👵🏽</span>
        <span className="italic">"{step.quote}"</span>
      </blockquote>

      <div className="mt-auto space-y-2 pt-4">
        {step.lookFor && (
          <p className="pt-slide-in flex items-center gap-2 rounded-xl bg-emerald-50 px-3 py-2 text-emerald-900" style={{ animationDelay: '1.05s' }}>
            <span className="text-xl">👁️</span>
            <span>
              <b>Look for:</b> {step.lookFor}
            </span>
          </p>
        )}
        {step.tip && (
          <p className="pt-slide-in flex items-center gap-2 rounded-xl bg-sky-50 px-3 py-2 text-sky-900" style={{ animationDelay: '1.15s' }}>
            <span className="text-xl">💡</span>
            {step.tip}
          </p>
        )}
      </div>
    </article>
  )
}

/** The recipe as a slideshow: one slide per step, sliding in and out as the index changes. */
export default function Slideshow(props: {
  steps: MockStep[]
  index: number
  onPick: (index: number) => void
  follow: boolean
  onFollow: (follow: boolean) => void
}) {
  const { steps, index } = props
  const [leaving, setLeaving] = useState<{ index: number; back: boolean } | null>(null)
  const last = useRef(index)

  useEffect(() => {
    if (last.current === index) return
    const back = index < last.current
    setLeaving({ index: last.current, back })
    last.current = index
    const t = setTimeout(() => setLeaving(null), 420)
    return () => clearTimeout(t)
  }, [index])

  const back = leaving?.back ?? false

  return (
    <div className="flex h-full flex-col">
      <div className="relative min-h-[520px] flex-1">
        {leaving && leaving.index !== index && (
          <Slide key={`out-${leaving.index}`} step={steps[leaving.index]} total={steps.length} cls={back ? 'pt-slide-out-back' : 'pt-slide-out'} />
        )}
        <Slide key={index} step={steps[index]} total={steps.length} cls={back ? 'pt-slide-in-back' : 'pt-slide-in'} />
      </div>

      <div className="mt-4 flex items-center gap-3">
        <button
          className="btn-ghost size-11 rounded-full p-0 text-xl"
          onClick={() => props.onPick(Math.max(0, index - 1))}
          disabled={index === 0}
          aria-label="Previous step"
        >
          ‹
        </button>
        <div className="flex flex-1 items-center justify-center gap-2">
          {steps.map((s, i) => (
            <button
              key={s.n}
              onClick={() => props.onPick(i)}
              aria-label={`Step ${s.n}: ${s.title}`}
              className={`h-2.5 rounded-full transition-all duration-300 ${
                i === index ? 'w-8 bg-orange-600' : i < index ? 'w-2.5 bg-orange-300' : 'w-2.5 bg-stone-300 hover:bg-stone-400'
              }`}
            />
          ))}
        </div>
        <button
          className="btn-ghost size-11 rounded-full p-0 text-xl"
          onClick={() => props.onPick(Math.min(steps.length - 1, index + 1))}
          disabled={index === steps.length - 1}
          aria-label="Next step"
        >
          ›
        </button>
      </div>
      <label className="mt-2 flex items-center justify-center gap-2 text-sm text-stone-500">
        <input type="checkbox" checked={props.follow} onChange={(e) => props.onFollow(e.target.checked)} className="accent-orange-600" />
        Slides follow the video
      </label>
    </div>
  )
}
