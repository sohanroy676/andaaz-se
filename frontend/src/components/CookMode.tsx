import { useEffect, useRef, useState, type FormEvent } from 'react'
import { api, mediaUrl, type Recipe } from '../api'
import { useT, type Lang } from '../i18n'

function speak(text: string, lang: Lang) {
  if (!('speechSynthesis' in window)) return
  window.speechSynthesis.cancel()
  const u = new SpeechSynthesisUtterance(text)
  u.lang = lang === 'hi' ? 'hi-IN' : 'en-IN'
  window.speechSynthesis.speak(u)
}

function Timer({ minutes }: { minutes: { min: number; max: number } }) {
  const [left, setLeft] = useState<number | null>(null)
  useEffect(() => {
    if (left === null || left <= 0) return
    const id = setTimeout(() => setLeft(left - 1), 1000)
    return () => clearTimeout(id)
  }, [left])
  const fmt = (s: number) => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
  if (left === null)
    return (
      <button className="btn-ghost" onClick={() => setLeft(Math.round(minutes.min * 60))}>
        ⏱ Start a {minutes.min}–{minutes.max} min timer
      </button>
    )
  return (
    <div className="text-center">
      <div className={`text-5xl font-bold ${left === 0 ? 'animate-pulse text-red-700' : ''}`}>{fmt(left)}</div>
      {left === 0 && <p>Check it now; it can take up to {minutes.max} min. Go by the look.</p>}
      <button className="mt-2 text-sm underline" onClick={() => setLeft(null)}>
        Reset
      </button>
    </div>
  )
}

export default function CookMode({ recipe, lang, onExit }: { recipe: Recipe; lang: Lang; onExit: () => void }) {
  const t = useT()
  const [i, setI] = useState(0)
  const [question, setQuestion] = useState('')
  const [reply, setReply] = useState<string | null>(null)
  const [asking, setAsking] = useState(false)
  const s = recipe.steps[i]
  const text = lang === 'hi' && s.text_hi ? s.text_hi : s.text
  const wake = useRef<{ release: () => Promise<void> } | null>(null)

  useEffect(() => {
    // Keep the screen on while cooking, where supported.
    const nav = navigator as Navigator & { wakeLock?: { request: (t: 'screen') => Promise<{ release: () => Promise<void> }> } }
    nav.wakeLock?.request('screen').then((w) => (wake.current = w)).catch(() => undefined)
    return () => {
      wake.current?.release().catch(() => undefined)
    }
  }, [])

  async function ask(e: FormEvent) {
    e.preventDefault()
    if (!question.trim()) return
    setAsking(true)
    try {
      const r = await api.chat(recipe.id, question.trim(), s.n)
      setReply(r.answer)
    } catch (err) {
      setReply(err instanceof Error ? err.message : String(err))
    } finally {
      setAsking(false)
    }
  }

  return (
    <div className="fixed inset-0 z-10 overflow-y-auto bg-haldi-50 p-4">
      <div className="mx-auto max-w-xl space-y-4">
        <div className="flex items-center justify-between">
          <span className="font-semibold">
            {t('steps')} {i + 1}/{recipe.steps.length}
          </span>
          <button className="btn-ghost" onClick={onExit}>
            ✕
          </button>
        </div>
        {s.clip && (
          <video key={s.clip} src={mediaUrl(s.clip) ?? undefined} className="w-full rounded-2xl" autoPlay muted loop playsInline />
        )}
        <p className="text-2xl leading-snug font-semibold">{text}</p>
        {s.look_for.length > 0 && (
          <p className="text-lg">
            👀 {t('lookFor')}: {s.look_for.join(' · ')}
          </p>
        )}
        {s.time_unknown && <p>⏳ {t('timeUnknown')}</p>}
        {s.minutes && !s.time_unknown && <Timer key={s.n} minutes={s.minutes} />}
        <button className="btn-ghost w-full" onClick={() => speak(text, lang)}>
          🔊 Read aloud
        </button>
        <form onSubmit={ask} className="card space-y-2">
          <label className="block font-semibold" htmlFor="kaise">
            Kaise pata chalega? (How will I know?)
          </label>
          <div className="flex gap-2">
            <input
              id="kaise"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className="flex-1 rounded-lg border border-haldi-200 px-3 py-2"
              placeholder="Ghee kab alag hoga?"
            />
            <button className="btn-primary" disabled={asking}>
              Ask
            </button>
          </div>
          {reply && <p className="text-sm">{reply}</p>}
        </form>
        <div className="flex gap-3">
          <button className="btn-ghost flex-1" disabled={i === 0} onClick={() => { setI(i - 1); setReply(null) }}>
            ← Back
          </button>
          <button
            className="btn-primary flex-1"
            onClick={() => (i + 1 < recipe.steps.length ? (setI(i + 1), setReply(null)) : onExit())}
          >
            {i + 1 < recipe.steps.length ? 'Next →' : t('done')}
          </button>
        </div>
      </div>
    </div>
  )
}
