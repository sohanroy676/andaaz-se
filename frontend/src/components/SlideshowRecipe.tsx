// The cooking video on the left and the recipe as a slideshow on the right, the same size and
// kept in time. Everything said on screen comes from the recipe and the transcript.
import { useEffect, useMemo, useState, type ReactNode, type RefObject } from 'react'
import { mediaUrl, type Ingredient, type Phrase, type Recipe } from '../api'
import { fmtQty, fmtTs } from '../format'
import { useT, type Lang } from '../i18n'
import { reactionFor } from '../reactions'
import { buildSlides, slideAt, stepStarts, stopBefore, type Slide } from '../slides'
import { currentPhrase, currentWord } from '../sync'
import Illustration from './Illustration'
import { artFor } from './art'
import { Badge } from './RecipeCard'
import Switch from './Switch'

const RATES = [1, 1.5, 2]
const LEAVE_MS = 420
const PANEL = 'h-[min(62vh,560px)] min-h-[420px] overflow-hidden rounded-3xl shadow-xl ring-1 ring-haldi-100'
const BAR = 'mt-3 flex h-20 flex-col justify-center rounded-2xl bg-white px-4 shadow-sm ring-1 ring-haldi-100'
const ROUND = 'flex size-9 shrink-0 items-center justify-center rounded-full bg-orange-600 text-white disabled:opacity-30'

/** Words that appear one by one. */
function Words({ text, delay = 0.15 }: { text: string; delay?: number }) {
  return (
    <>
      {text.split(' ').map((w, i) => (
        <span key={i}>
          <span className="pt-word" style={{ animationDelay: `${delay + i * 0.03}s` }}>
            {w}
          </span>{' '}
        </span>
      ))}
    </>
  )
}

interface SlideContext {
  recipe: Recipe
  factor: number
  lang: Lang
  onJump: (t: number) => void
  onCook?: () => void
}

function Chip(props: { ing: Ingredient; step?: number; ctx: SlideContext; i: number }) {
  const { ing, ctx } = props
  const qty = (props.step !== undefined && ing.per_step[String(props.step)]) || ing.qty
  return (
    <li className="pt-pop rounded-2xl bg-amber-50 px-3 py-1.5 ring-1 ring-amber-200" style={{ animationDelay: `${0.3 + props.i * 0.1}s` }}>
      <span className="block font-bold text-stone-900">
        {fmtQty(qty, ing.scales ? ctx.factor : 1)}{' '}
        <span className="font-medium capitalize text-stone-600">{ctx.lang === 'hi' && ing.name_hi ? ing.name_hi : ing.name}</span>
      </span>
      <span className="flex items-center gap-1.5 text-xs">
        <Badge provenance={ing.provenance} lang={ctx.lang} />
        {ing.evidence_ts.length > 0 && (
          <button className="text-haldi-700 underline" onClick={() => ctx.onJump(ing.evidence_ts[0])}>
            ▶ {fmtTs(ing.evidence_ts[0])}
          </button>
        )}
      </span>
    </li>
  )
}

function Intro({ ctx }: { ctx: SlideContext }) {
  const { recipe: r } = ctx
  const t = useT()
  return (
    <>
      <div className="h-24 shrink-0">
        <Illustration art="basket" />
      </div>
      <h2 className="text-center text-2xl font-extrabold text-haldi-900">
        <Words text={t('ingredients')} />
      </h2>
      {ctx.factor !== 1 && <p className="rounded-xl bg-amber-50 p-2 text-sm text-amber-900">⚠ {t('scaleWarning')}</p>}
      <ul className="flex flex-wrap justify-center gap-2">
        {r.ingredients.map((ing, i) => (
          <Chip key={ing.name} ing={ing} ctx={ctx} i={i} />
        ))}
      </ul>
      {r.prerequisites.length > 0 && (
        <p className="pt-slide-in text-sm text-stone-600">
          <b>{t('beforeYouStart')}:</b> {r.prerequisites.map((p) => p.text).join(' · ')}
        </p>
      )}
    </>
  )
}

function StepSlide({ slide, ctx, leaving }: { slide: Extract<Slide, { kind: 'step' }>; ctx: SlideContext; leaving?: boolean }) {
  const { step: s, part, parts, text, tip } = slide
  const t = useT()
  const last = part === parts
  const clip = last ? mediaUrl(s.clip) : null
  const thumb = last ? mediaUrl(s.done_thumb) : null
  const mine = part === 1 ? ctx.recipe.ingredients.filter((i) => i.step_ns.includes(s.n)) : []
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
        <span className="rounded-full bg-orange-100 px-3 py-1 font-bold text-orange-700">
          {t('step')} {s.n}
          {parts > 1 && ` · ${part}/${parts}`}
          {s.track === 'meanwhile' && ` · ${t('meanwhile')}`}
        </span>
        <span className="flex gap-2">
          {s.heat && <span className="rounded-full bg-red-50 px-2.5 py-1 text-red-700">🔥 {s.heat}</span>}
          {(s.time_unknown || s.minutes) && (
            <span className="rounded-full bg-stone-100 px-2.5 py-1 text-stone-600">
              {s.time_unknown ? `⏳ ${t('timeUnknown')}` : `⏱ ${s.minutes!.min}–${s.minutes!.max} ${t('minutes')}`}
            </span>
          )}
        </span>
      </div>

      <figure className="pt-pop h-36 shrink-0 overflow-hidden rounded-2xl bg-gradient-to-b from-amber-50 to-orange-50">
        {clip && !leaving ? (
          <video src={clip} poster={thumb ?? undefined} className="size-full object-contain" autoPlay muted loop playsInline />
        ) : thumb ? (
          <img src={thumb} alt={t('done')} className="size-full object-contain" />
        ) : (
          <Illustration art={artFor(text)} />
        )}
      </figure>
      {(clip || thumb) && (
        <p className="-mt-2 text-center text-xs text-stone-500">
          {t('shouldLook')}
          {s.done_ts !== null && ` · ${fmtTs(s.done_ts)}`}
        </p>
      )}

      <p className="text-xl font-semibold leading-relaxed text-haldi-900">
        <Words text={text} />
      </p>

      {mine.length > 0 && (
        <ul className="flex flex-wrap gap-2">
          {mine.map((ing, i) => (
            <Chip key={ing.name} ing={ing} step={s.n} ctx={ctx} i={i} />
          ))}
        </ul>
      )}

      <div className="mt-auto space-y-2">
        {part === 1 && s.quote && (
          <button className="pt-slide-in block w-full rounded-xl border-l-4 border-orange-400 bg-orange-50 px-3 py-2 text-left text-sm italic text-stone-700" onClick={() => ctx.onJump(s.start)}>
            👵🏽 “{s.quote}” <span className="not-italic text-haldi-700">▶ {fmtTs(s.start)}</span>
          </button>
        )}
        {last && s.look_for.length > 0 && (
          <p className="pt-slide-in rounded-xl bg-emerald-50 px-3 py-2 text-sm text-emerald-900">
            👁️ <b>{t('lookFor')}:</b> {s.look_for.slice(0, 2).join(', ')}
          </p>
        )}
        {tip && <p className="pt-slide-in rounded-xl bg-sky-50 px-3 py-2 text-sm text-sky-900">💡 {tip}</p>}
      </div>
    </>
  )
}

function End({ ctx }: { ctx: SlideContext }) {
  const t = useT()
  return (
    <div className="m-auto space-y-4 text-center">
      <div className="h-32">
        <Illustration art="plate" />
      </div>
      <h2 className="text-3xl font-extrabold text-haldi-900">
        <Words text={t('enjoy')} />
      </h2>
      {ctx.recipe.safety.map((x) => (
        <p key={x} className="pt-slide-in rounded-xl bg-red-50 px-3 py-2 text-sm text-red-900">
          ⚠ {x}
        </p>
      ))}
      {ctx.onCook && (
        <button className="btn-primary pt-pop" onClick={ctx.onCook}>
          🍳 {t('cookMode')}
        </button>
      )}
    </div>
  )
}

function Card({ slide, ctx, cls, leaving }: { slide: Slide; ctx: SlideContext; cls: string; leaving?: boolean }) {
  return (
    <article
      aria-hidden={leaving || undefined}
      data-testid={leaving ? undefined : 'slide'}
      className={`absolute inset-0 flex flex-col gap-3 overflow-y-auto bg-white p-5 ${cls}`}
    >
      {slide.kind === 'intro' ? <Intro ctx={ctx} /> : slide.kind === 'end' ? <End ctx={ctx} /> : <StepSlide slide={slide} ctx={ctx} leaving={leaving} />}
    </article>
  )
}

/** The current slide, with the previous one sliding out as it slides in. */
function Stage({ slides, index, ctx }: { slides: Slide[]; index: number; ctx: SlideContext }) {
  const [shown, setShown] = useState({ index, from: null as number | null })
  if (shown.index !== index) setShown({ index, from: shown.index })
  const from = shown.from

  useEffect(() => {
    if (from === null) return
    const timer = setTimeout(() => setShown((s) => ({ ...s, from: null })), LEAVE_MS)
    return () => clearTimeout(timer)
  }, [from, index])

  const back = from !== null && index < from
  return (
    <div className={`relative bg-white ${PANEL}`}>
      {from !== null && from !== index && slides[from] && (
        <Card key={`out-${from}`} slide={slides[from]} ctx={ctx} leaving cls={back ? 'pt-slide-out-back' : 'pt-slide-out'} />
      )}
      <Card key={index} slide={slides[index]} ctx={ctx} cls={back ? 'pt-slide-in-back' : 'pt-slide-in'} />
    </div>
  )
}

export default function SlideshowRecipe(props: {
  recipe: Recipe
  phrases: Phrase[]
  lang: Lang
  servings: number
  videoRef: RefObject<HTMLVideoElement | null>
  onJump: (t: number) => void
  onCook?: () => void
  /** Keyboard shortcuts are off while something covers the page, such as cook mode. */
  keys?: boolean
  /** Left and right ends of the bar above the two panels. */
  tabs?: ReactNode
  actions?: ReactNode
  /** Shown on the right in place of the slides. */
  children?: ReactNode
}) {
  const { recipe: r, phrases, lang, videoRef } = props
  const t = useT()
  const [time, setTime] = useState(0)
  const [duration, setDuration] = useState(r.video_duration)
  const [playing, setPlaying] = useState(false)
  const [muted, setMuted] = useState(false)
  const [rate, setRate] = useState(1)
  const [follow, setFollow] = useState(true)
  const [picked, setPicked] = useState(0)
  const [pauseSteps, setPauseSteps] = useState(false)
  const [heldBefore, setHeldBefore] = useState<number | null>(null)
  const slides = useMemo(() => buildSlides(r, phrases, lang), [r, phrases, lang])
  const synced = follow && Boolean(r.video_url)
  const index = synced ? slideAt(slides, time) : Math.min(picked, slides.length - 1)
  const read = () => setTime(videoRef.current?.currentTime ?? 0)

  // `timeupdate` fires only a few times a second; follow every frame while playing.
  useEffect(() => {
    if (!playing) return
    const starts = pauseSteps ? stepStarts(slides) : []
    let prev = videoRef.current?.currentTime ?? 0
    let frame = requestAnimationFrame(function tick() {
      const video = videoRef.current
      const now = video?.currentTime ?? 0
      const stop = stopBefore(prev, now, starts)
      prev = now
      if (video && stop) {
        video.pause()
        video.currentTime = stop.at
        setTime(stop.at)
        setHeldBefore(stop.n)
        return
      }
      setTime(now)
      frame = requestAnimationFrame(tick)
    })
    return () => cancelAnimationFrame(frame)
  }, [playing, pauseSteps, slides, videoRef])

  const seek = (s: number) => {
    setHeldBefore(null)
    if (videoRef.current) videoRef.current.currentTime = s
    setTime(s)
  }
  const pick = (i: number) => {
    const next = Math.max(0, Math.min(slides.length - 1, i))
    setPicked(next)
    if (synced) seek(slides[next].time + 0.01)
  }
  const toggle = () => {
    const v = videoRef.current
    if (!v) return
    if (playing) v.pause()
    else v.play()?.catch(() => undefined)
  }

  const keys = (props.keys ?? true) && !props.children
  useEffect(() => {
    if (!keys) return
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest('input, textarea, select, button, a, video')) return
      if (e.key === ' ') {
        e.preventDefault()
        toggle()
      } else if (e.key === 'ArrowRight') pick(index + 1)
      else if (e.key === 'ArrowLeft') pick(index - 1)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  const phrase = currentPhrase(phrases, time)
  const word = phrase ? currentWord(phrase, time) : -1
  const reaction = phrase ? reactionFor(phrase.text) : null
  const percent = (s: number) => `${Math.min(100, Math.max(0, (s / (duration || 1)) * 100))}%`
  const ctx: SlideContext = {
    recipe: r,
    factor: r.servings ? props.servings / r.servings : 1,
    lang,
    onJump: props.onJump,
    onCook: props.onCook,
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>{props.tabs}</div>
        <div className="flex flex-wrap items-center gap-4">
          {r.video_url && (
            <Switch
              label={t('follow')}
              on={follow}
              onChange={(on) => {
                setFollow(on)
                setPicked(index)
              }}
            />
          )}
          {r.video_url && <Switch label={t('pauseBefore')} on={pauseSteps} onChange={setPauseSteps} />}
          {props.actions}
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        {r.video_url && (
          <section>
            <div className={`relative bg-stone-900 ${PANEL}`}>
              <video
                ref={videoRef}
                src={mediaUrl(r.video_url) ?? ''}
                playsInline
                muted={muted}
                className="size-full object-contain"
                onLoadedMetadata={(e) => setDuration(e.currentTarget.duration || r.video_duration)}
                onPlay={() => {
                  setPlaying(true)
                  setHeldBefore(null)
                }}
                onPause={() => setPlaying(false)}
                onEnded={() => setPlaying(false)}
                onTimeUpdate={read}
                onSeeked={read}
                onClick={toggle}
              />
              {!playing && (
                <button className="absolute inset-0 m-auto flex size-20 items-center justify-center rounded-full bg-white/90 text-3xl text-orange-600 shadow-xl hover:scale-105" onClick={toggle} aria-label="Play video">
                  ▶
                </button>
              )}
              {heldBefore !== null && !playing && (
                <p className="pt-pop absolute inset-x-0 top-3 mx-auto w-fit rounded-full bg-orange-600 px-4 py-1.5 text-sm font-semibold text-white shadow-lg" role="status">
                  ⏸ {t('pausedBefore')} {heldBefore}
                </p>
              )}
              {reaction && (
                <div
                  key={phrase!.start}
                  className="pt-rise pointer-events-none absolute bottom-24 flex flex-col items-center"
                  style={{ left: `${30 + ((phrase!.start * 37) % 40)}%` }}
                  data-testid="reaction"
                >
                  <span className="text-5xl drop-shadow-lg">{reaction.emoji}</span>
                  <span className="mt-1 whitespace-nowrap rounded-full bg-white/95 px-3 py-1 text-sm font-bold text-stone-800 shadow">
                    {reaction.words}
                  </span>
                </div>
              )}
              <div className="pointer-events-none absolute inset-x-0 bottom-3 flex justify-center px-4">
                {phrase && (
                  <p className="rounded-xl bg-black/70 px-4 py-2 text-center text-lg text-stone-300" data-testid="caption">
                    {phrase.words.length
                      ? phrase.words.map((w, i) => (
                          <span key={i} className={i === word ? 'font-bold text-amber-300' : i < word ? 'text-white' : ''}>
                            {w.text}{' '}
                          </span>
                        ))
                      : phrase.text}
                  </p>
                )}
              </div>
            </div>

            <div className={BAR}>
              <div className="relative h-5">
                <div className="absolute inset-x-0 top-1.5 h-2 rounded-full bg-stone-200" />
                <div className="absolute left-0 top-1.5 h-2 rounded-full bg-orange-600" style={{ width: percent(time) }} />
                {r.steps.map((s) => (
                  <span key={s.n} className="absolute top-0.5 h-4 w-0.5 bg-haldi-700" style={{ left: percent(s.start) }} title={`${t('step')} ${s.n}`} />
                ))}
                <input type="range" min={0} max={duration} step={0.1} value={time} onChange={(e) => seek(Number(e.target.value))} className="absolute inset-0 w-full cursor-pointer opacity-0" aria-label="Seek" />
              </div>
              <div className="mt-1 flex items-center gap-3 text-sm">
                <button className={ROUND} onClick={toggle} aria-label={playing ? 'Pause' : 'Play'}>
                  {playing ? '❚❚' : '▶'}
                </button>
                <span className="tabular-nums text-stone-600">
                  {fmtTs(time)} / {fmtTs(duration)}
                </span>
                <button onClick={() => setMuted(!muted)} aria-label={muted ? 'Unmute' : 'Mute'}>
                  {muted ? '🔇' : '🔊'}
                </button>
                <span className="ml-auto flex gap-1">
                  {RATES.map((x) => (
                    <button
                      key={x}
                      onClick={() => {
                        setRate(x)
                        if (videoRef.current) videoRef.current.playbackRate = x
                      }}
                      className={`rounded-full px-2.5 py-1 text-xs font-semibold ${rate === x ? 'bg-orange-600 text-white' : 'bg-stone-100 text-stone-600'}`}
                    >
                      {x}×
                    </button>
                  ))}
                </span>
              </div>
            </div>
          </section>
        )}

        <section>
          {props.children ? (
            <div className={`overflow-y-auto! bg-white p-4 ${PANEL}`}>{props.children}</div>
          ) : (
            <>
              <Stage slides={slides} index={index} ctx={ctx} />
              <div className={BAR}>
                <div className="flex items-center gap-3">
                  <button className={ROUND} onClick={() => pick(index - 1)} disabled={index === 0} aria-label="Previous slide">
                    ‹
                  </button>
                  <div className="flex flex-1 flex-wrap items-center justify-center gap-1.5">
                    {slides.map((_, i) => (
                      <button
                        key={i}
                        onClick={() => pick(i)}
                        aria-label={`Show slide ${i + 1}`}
                        className={`h-2.5 rounded-full transition-all duration-300 ${i === index ? 'w-7 bg-orange-600' : i < index ? 'w-2.5 bg-orange-300' : 'w-2.5 bg-stone-300'}`}
                      />
                    ))}
                  </div>
                  <button className={ROUND} onClick={() => pick(index + 1)} disabled={index === slides.length - 1} aria-label="Next slide">
                    ›
                  </button>
                </div>
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  )
}
