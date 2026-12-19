import { useState } from 'react'
import { mediaUrl, type Choice, type Question } from '../api'
import { fmtTs } from '../format'
import type { Lang } from '../i18n'

const LABELS: Record<Choice, { en: string; hi: string }> = {
  less: { en: 'Less', hi: 'कम' },
  right: { en: 'About right', hi: 'सही है' },
  more: { en: 'More', hi: 'ज़्यादा' },
  dont_know: { en: "Don't know", hi: 'पता नहीं' },
  value: { en: 'Send', hi: 'भेजें' },
}

export function QuestionCard(props: {
  question: Question
  lang: Lang
  busy?: boolean
  onAnswer: (choice: Choice, text?: string) => void
}) {
  const { question: q, lang } = props
  const [text, setText] = useState('')
  const answerable = q.kind === 'quantity' || q.kind === 'duration'
  const label = (c: Choice) =>
    q.kind === 'until' && c === 'right' ? (lang === 'hi' ? 'हाँ, ऐसा ही' : 'Yes, that’s it') : LABELS[c][lang]

  return (
    <article className="card space-y-3" aria-label={q.text}>
      {q.clip ? (
        <video src={mediaUrl(q.clip) ?? undefined} className="w-full rounded-xl" autoPlay muted loop playsInline />
      ) : q.frame ? (
        <img src={mediaUrl(q.frame) ?? undefined} alt="Frame from the video" className="w-full rounded-xl" />
      ) : null}
      {q.frame_ts !== null && <div className="text-xs text-stone-500">⏱ {fmtTs(q.frame_ts)}</div>}
      <p className="text-lg font-medium">{lang === 'hi' && q.text_hi ? q.text_hi : q.text}</p>
      {q.answer ? (
        <p className="text-sm font-semibold text-emerald-700">✓ {q.answer}</p>
      ) : (
        <>
          <div className="flex flex-wrap gap-2">
            {q.options.map((c) => (
              <button key={c} className="btn-ghost" disabled={props.busy} onClick={() => props.onAnswer(c)}>
                {label(c)}
              </button>
            ))}
          </div>
          {answerable && (
            <form
              className="flex gap-2"
              onSubmit={(e) => {
                e.preventDefault()
                if (text.trim()) props.onAnswer('value', text.trim())
              }}
            >
              <input
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder={lang === 'hi' ? 'दादी क्या कहती हैं? जैसे "दो चम्मच"' : 'What does Dadi say? e.g. "do chammach"'}
                className="flex-1 rounded-lg border border-haldi-200 px-3 py-2"
                aria-label="Dadi's answer"
              />
              <button className="btn-primary" disabled={props.busy || !text.trim()}>
                {LABELS.value[lang]}
              </button>
            </form>
          )}
        </>
      )}
    </article>
  )
}

export default function AskDadi(props: {
  questions: Question[]
  lang: Lang
  busy?: boolean
  onAnswer: (q: Question, choice: Choice, text?: string) => void
}) {
  const pending = props.questions.filter((q) => !q.answer)
  return (
    <div className="space-y-4">
      <p className="text-stone-600">
        {pending.length === 0
          ? 'All answered. The recipe is updated.'
          : `${pending.length} quick question${pending.length > 1 ? 's' : ''}. Show these to the cook; each answer makes the recipe more exact.`}
      </p>
      {props.questions.map((q) => (
        <QuestionCard
          key={q.id}
          question={q}
          lang={props.lang}
          busy={props.busy}
          onAnswer={(c, t) => props.onAnswer(q, c, t)}
        />
      ))}
    </div>
  )
}
