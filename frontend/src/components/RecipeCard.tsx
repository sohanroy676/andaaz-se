import { useState } from 'react'
import { mediaUrl, type Ingredient, type Recipe, type RecipeStep } from '../api'
import { BADGES, fmtQty, fmtTs } from '../format'
import { useT, type Lang } from '../i18n'

export function Badge({ provenance, lang }: { provenance: Ingredient['provenance']; lang: Lang }) {
  const b = BADGES[provenance]
  return (
    <span className={`rounded-full px-2 py-0.5 text-xs font-semibold ${b.tone}`} title={b.en}>
      {b.icon} {b[lang]}
    </span>
  )
}

function IngredientRow(props: { ing: Ingredient; factor: number; lang: Lang; onJump: (t: number) => void }) {
  const { ing, factor, lang } = props
  const name = lang === 'hi' && ing.name_hi ? ing.name_hi : ing.name
  return (
    <li className="flex flex-wrap items-baseline gap-x-3 gap-y-1 border-b border-haldi-100 py-2 last:border-0">
      <span className="font-semibold capitalize">{name}</span>
      <span className="text-lg font-bold text-haldi-900" data-testid={`qty-${ing.name}`}>
        {fmtQty(ing.qty, ing.scales ? factor : 1)}
      </span>
      <Badge provenance={ing.provenance} lang={lang} />
      {factor !== 1 && !ing.scales && <span className="text-xs text-amber-700">not scaled, add to taste</span>}
      {ing.said && <span className="w-full text-sm italic text-stone-500">“{ing.said}”</span>}
      {ing.evidence_ts.length > 0 && (
        <span className="flex gap-1">
          {ing.evidence_ts.slice(0, 3).map((t) => (
            <button key={t} className="text-xs text-haldi-700 underline" onClick={() => props.onJump(t)}>
              ▶ {fmtTs(t)}
            </button>
          ))}
        </span>
      )}
      {ing.notes.map((n) => (
        <span key={n} className="w-full text-xs text-stone-500">
          {n}
        </span>
      ))}
    </li>
  )
}

export function StepCard(props: { step: RecipeStep; lang: Lang; active?: boolean; onJump: (t: number) => void }) {
  const { step: s, lang } = props
  const t = useT()
  const [playing, setPlaying] = useState(false)
  return (
    <li
      id={`step-${s.n}`}
      aria-current={props.active ? 'step' : undefined}
      className={`card scroll-mt-[55vh] space-y-3 lg:scroll-mt-4 ${s.track === 'meanwhile' ? 'ml-6 border-l-4 border-haldi-500' : ''} ${props.active ? 'outline-4 outline-haldi-500' : ''}`}
    >
      <div className="flex items-center gap-2">
        <button
          className="flex h-8 w-8 items-center justify-center rounded-full bg-haldi-700 font-bold text-white"
          aria-label={`Play step ${s.n}`}
          onClick={() => props.onJump(s.start)}
        >
          {s.n}
        </button>
        {s.track === 'meanwhile' && (
          <span className="rounded-full bg-haldi-200 px-2 text-xs font-semibold">{t('meanwhile')}</span>
        )}
        <span className="ml-auto text-sm text-stone-500">
          {s.time_unknown
            ? `⏳ ${t('timeUnknown')}`
            : s.minutes
              ? `⏱ ${s.minutes.min}–${s.minutes.max} ${t('minutes')}`
              : ''}
        </span>
      </div>
      <p className="text-lg">{lang === 'hi' && s.text_hi ? s.text_hi : s.text}</p>
      {s.quote && (
        <button className="block text-left text-sm italic text-stone-500" onClick={() => props.onJump(s.start)}>
          “{s.quote}” <span className="not-italic text-haldi-700">▶ {fmtTs(s.start)}</span>
        </button>
      )}
      {(s.before_thumb || s.done_thumb) && (
        <div className="grid grid-cols-2 gap-2">
          <figure>
            {s.before_thumb && <img src={mediaUrl(s.before_thumb) ?? undefined} alt="Start" className="w-full rounded-xl" />}
            <figcaption className="text-center text-xs text-stone-500">{t('start')}</figcaption>
          </figure>
          <figure>
            {playing && s.clip ? (
              <video src={mediaUrl(s.clip) ?? undefined} className="w-full rounded-xl" autoPlay muted loop playsInline />
            ) : (
              <button className="relative block w-full" onClick={() => setPlaying(true)} aria-label="Play the done clip">
                {s.done_thumb && <img src={mediaUrl(s.done_thumb) ?? undefined} alt="Done" className="w-full rounded-xl" />}
                {s.clip && <span className="absolute inset-0 flex items-center justify-center text-4xl text-white drop-shadow">▶</span>}
              </button>
            )}
            <figcaption className="text-center text-xs text-stone-500">
              {t('done')}
              {s.done_ts !== null && ` · ${fmtTs(s.done_ts)}`}
              {s.user_confirmed && ' ✅'}
            </figcaption>
          </figure>
        </div>
      )}
      {s.look_for.length > 0 && (
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <span className="font-semibold">👀 {t('lookFor')}:</span>
          {s.look_for.map((x) => (
            <span key={x} className="rounded-full bg-haldi-100 px-2 py-0.5">
              {x}
            </span>
          ))}
        </div>
      )}
      {s.sensory.map((x) => (
        <p key={x} className="text-sm">
          👃 {x}
        </p>
      ))}
      {s.heat && (
        <p className="text-sm">
          🔥 {t('heat')}: {s.heat}
        </p>
      )}
      {s.notes.map((n) => (
        <p key={n} className="text-xs text-stone-500">
          {n}
        </p>
      ))}
    </li>
  )
}

export default function RecipeCard(props: {
  recipe: Recipe
  lang: Lang
  servings: number
  activeSteps?: number[]
  onJump: (t: number) => void
}) {
  const { recipe: r, lang } = props
  const t = useT()
  const base = r.servings ?? props.servings
  const factor = base ? props.servings / base : 1
  return (
    <div className="space-y-6">
      {r.prerequisites.length > 0 && (
        <section className="card">
          <h2 className="mb-2 text-lg font-bold">{t('beforeYouStart')}</h2>
          <ul className="list-disc space-y-1 pl-5">
            {r.prerequisites.map((p) => (
              <li key={p.text}>
                {p.text} <Badge provenance={p.provenance} lang={lang} />
              </li>
            ))}
          </ul>
        </section>
      )}
      <section className="card">
        <h2 className="mb-2 text-lg font-bold">{t('ingredients')}</h2>
        {factor !== 1 && <p className="mb-2 rounded-lg bg-amber-50 p-2 text-sm text-amber-900">⚠ {t('scaleWarning')}</p>}
        <ul>
          {r.ingredients.map((ing) => (
            <IngredientRow key={ing.name} ing={ing} factor={factor} lang={lang} onJump={props.onJump} />
          ))}
        </ul>
      </section>
      <section>
        <h2 className="mb-2 text-lg font-bold">{t('steps')}</h2>
        <ol className="space-y-4">
          {r.steps.map((s) => (
            <StepCard key={s.n} step={s} lang={lang} active={props.activeSteps?.includes(s.n)} onJump={props.onJump} />
          ))}
        </ol>
      </section>
      {r.safety.length > 0 && (
        <section className="card bg-red-50">
          <h2 className="mb-2 font-bold">⚠ {t('safety')}</h2>
          <ul className="list-disc space-y-1 pl-5 text-sm">
            {r.safety.map((x) => (
              <li key={x}>{x}</li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
