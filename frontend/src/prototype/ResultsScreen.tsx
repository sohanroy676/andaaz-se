import { useCallback, useEffect, useRef, useState } from 'react'
import Illustration from './Illustrations'
import { captions, reactions, recipe, SAMPLE_DURATION, steps } from './mock'
import Slideshow from './Slideshow'

interface Bubble {
  id: number
  emoji: string
  label: string
  x: number
}

const fmt = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

/**
 * A play clock. With a picked file it follows the <video>; with the sample it ticks on its own,
 * so the prototype works without any media file.
 */
const setMedia = (el: HTMLVideoElement, key: 'currentTime' | 'playbackRate', v: number) => {
  el[key] = v
}

function useClock(video: React.RefObject<HTMLVideoElement | null>, hasFile: boolean) {
  const [time, setTime] = useState(0)
  const [duration, setDuration] = useState(SAMPLE_DURATION)
  const [playing, setPlaying] = useState(false)
  const [rate, setRate] = useState(1)

  useEffect(() => {
    if (!playing) return
    let prev = performance.now()
    let frame = requestAnimationFrame(function tick(now) {
      if (hasFile) setTime(video.current?.currentTime ?? 0)
      else
        setTime((t) => {
          const next = t + ((now - prev) / 1000) * rate
          if (next >= SAMPLE_DURATION) {
            setPlaying(false)
            return SAMPLE_DURATION
          }
          return next
        })
      prev = now
      frame = requestAnimationFrame(tick)
    })
    return () => cancelAnimationFrame(frame)
  }, [playing, hasFile, rate, video])

  const play = useCallback(() => {
    if (hasFile) void video.current?.play()
    else {
      setTime((t) => (t >= SAMPLE_DURATION ? 0 : t))
      setPlaying(true)
    }
  }, [hasFile, video])
  const pause = useCallback(() => {
    if (hasFile) video.current?.pause()
    else setPlaying(false)
  }, [hasFile, video])
  const seek = useCallback(
    (t: number) => {
      if (hasFile && video.current) setMedia(video.current, 'currentTime', t)
      setTime(t)
    },
    [hasFile, video],
  )
  const changeRate = (r: number) => {
    setRate(r)
    if (video.current) setMedia(video.current, 'playbackRate', r)
  }

  return { time, duration, setDuration, playing, setPlaying, setTime, rate, changeRate, play, pause, seek }
}

/** Step 3: the video on the left, the recipe slideshow on the right. */
export default function ResultsScreen({ fileUrl, onRestart }: { fileUrl: string | null; onRestart: () => void }) {
  const video = useRef<HTMLVideoElement>(null)
  const clock = useClock(video, fileUrl !== null)
  const scale = clock.duration / SAMPLE_DURATION
  const mockTime = clock.time / scale // position on the sample's timeline

  const [follow, setFollow] = useState(true)
  const [manual, setManual] = useState(0)
  const playingIndex = Math.max(0, steps.findIndex((s) => mockTime >= s.start && mockTime < s.end))
  const autoIndex = mockTime >= SAMPLE_DURATION ? steps.length - 1 : playingIndex
  const index = follow ? autoIndex : manual

  // Reactions float up when playback passes their moment (not when you seek past them).
  const [bubbles, setBubbles] = useState<Bubble[]>([])
  const lastTime = useRef(0)
  const nextId = useRef(0)
  useEffect(() => {
    const from = lastTime.current
    lastTime.current = mockTime
    if (mockTime <= from || mockTime - from > 2) return
    const hits = reactions.filter((r) => r.t > from && r.t <= mockTime)
    if (!hits.length) return
    const fresh = hits.map((r) => ({ id: nextId.current++, emoji: r.emoji, label: r.label, x: 18 + Math.random() * 64 }))
    setBubbles((b) => [...b, ...fresh])
    const ids = new Set(fresh.map((f) => f.id))
    setTimeout(() => setBubbles((b) => b.filter((x) => !ids.has(x.id))), 2700)
  }, [mockTime])

  const caption = captions.find((c) => mockTime >= c.start && mockTime <= c.end)
  const lastReaction = [...reactions].reverse().find((r) => r.t <= mockTime)

  const pick = (i: number) => {
    setManual(i)
    if (follow) clock.seek(steps[i].start * scale + 0.01)
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).tagName === 'INPUT') return
      if (e.key === ' ') {
        e.preventDefault()
        if (clock.playing) clock.pause()
        else clock.play()
      } else if (e.key === 'ArrowRight') pick(Math.min(steps.length - 1, index + 1))
      else if (e.key === 'ArrowLeft') pick(Math.max(0, index - 1))
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  const art = steps[playingIndex].art

  return (
    <div className="pt-grain min-h-[calc(100vh-56px)] px-4 py-5 lg:px-8">
      <div className="mx-auto max-w-7xl">
        <header className="pt-slide-in mb-5 flex flex-wrap items-end gap-3">
          <div>
            <p className="text-sm font-semibold uppercase tracking-wider text-orange-600">Recipe ready 🎉</p>
            <h1 className="text-3xl font-extrabold text-haldi-900 sm:text-4xl">
              {recipe.title} <span className="text-2xl font-semibold text-stone-400">{recipe.title_hi}</span>
            </h1>
            <p className="mt-1 flex flex-wrap gap-2 text-sm text-stone-600">
              <span className="rounded-full bg-white px-2.5 py-1 ring-1 ring-haldi-100">👵🏽 by {recipe.cook}</span>
              <span className="rounded-full bg-white px-2.5 py-1 ring-1 ring-haldi-100">🍽 serves {recipe.servings}</span>
              <span className="rounded-full bg-white px-2.5 py-1 ring-1 ring-haldi-100">⏱ {recipe.totalTime}</span>
              <span className="rounded-full bg-white px-2.5 py-1 ring-1 ring-haldi-100">📋 {steps.length} steps</span>
            </p>
          </div>
          <button className="btn-ghost ml-auto rounded-full" onClick={onRestart}>
            ⬆ Upload another
          </button>
        </header>

        <div className="grid gap-6 lg:grid-cols-[1.15fr_1fr]">
          {/* Left: video */}
          <section className="lg:sticky lg:top-4 lg:self-start">
            <div className="relative aspect-video overflow-hidden rounded-3xl bg-stone-900 shadow-2xl ring-1 ring-black/10">
              {fileUrl ? (
                <video
                  ref={video}
                  src={fileUrl}
                  playsInline
                  className="size-full object-contain"
                  onLoadedMetadata={(e) => clock.setDuration(e.currentTarget.duration || SAMPLE_DURATION)}
                  onPlay={() => clock.setPlaying(true)}
                  onPause={() => clock.setPlaying(false)}
                  onEnded={() => clock.setPlaying(false)}
                  onSeeked={(e) => clock.setTime(e.currentTarget.currentTime)}
                  onClick={() => (clock.playing ? clock.pause() : clock.play())}
                />
              ) : (
                <button
                  className="flex size-full items-center justify-center bg-gradient-to-br from-stone-800 via-stone-900 to-amber-950"
                  onClick={() => (clock.playing ? clock.pause() : clock.play())}
                  aria-label={clock.playing ? 'Pause' : 'Play'}
                >
                  <div key={art} className="pt-pop h-3/4 w-3/4">
                    <Illustration art={art} />
                  </div>
                  <span className="absolute left-3 top-3 rounded-md bg-black/50 px-2 py-0.5 text-xs font-semibold text-white/80">
                    SAMPLE VIDEO
                  </span>
                </button>
              )}

              {/* big play overlay */}
              {!clock.playing && (
                <button
                  className="pt-pop absolute inset-0 m-auto flex size-20 items-center justify-center rounded-full bg-white/90 text-3xl text-orange-600 shadow-xl transition hover:scale-105"
                  onClick={clock.play}
                  aria-label="Play"
                >
                  ▶
                </button>
              )}

              {/* reactions */}
              <div className="pointer-events-none absolute inset-0">
                {bubbles.map((b) => (
                  <div key={b.id} className="pt-rise absolute bottom-20 flex flex-col items-center" style={{ left: `${b.x}%` }}>
                    <span className="text-5xl drop-shadow-lg">{b.emoji}</span>
                    <span className="mt-1 whitespace-nowrap rounded-full bg-white/95 px-3 py-1 text-sm font-bold text-stone-800 shadow">
                      {b.label}
                    </span>
                  </div>
                ))}
              </div>

              {/* captions */}
              <div className="pointer-events-none absolute inset-x-0 bottom-4 flex justify-center px-6">
                {caption && (
                  <p key={caption.start} className="pt-pop rounded-xl bg-black/70 px-4 py-2 text-center text-lg font-medium text-white backdrop-blur-sm">
                    {caption.text}
                  </p>
                )}
              </div>
            </div>

            {/* controls */}
            <div className="mt-3 rounded-2xl bg-white p-3 shadow-sm ring-1 ring-haldi-100">
              <div className="relative h-8">
                <div className="absolute inset-x-0 top-3 flex h-2 overflow-hidden rounded-full">
                  {steps.map((s, i) => (
                    <div
                      key={s.n}
                      className={`h-full border-r-2 border-white last:border-0 ${i === playingIndex ? 'bg-orange-200' : 'bg-stone-200'}`}
                      style={{ width: `${((s.end - s.start) / SAMPLE_DURATION) * 100}%` }}
                      title={`Step ${s.n}: ${s.title}`}
                    />
                  ))}
                </div>
                <div className="absolute left-0 top-3 h-2 rounded-full bg-orange-600" style={{ width: `${(mockTime / SAMPLE_DURATION) * 100}%` }} />
                {reactions.map((r) => (
                  <span
                    key={r.t}
                    className="absolute -top-1 -translate-x-1/2 text-[11px]"
                    style={{ left: `${(r.t / SAMPLE_DURATION) * 100}%` }}
                    aria-hidden
                  >
                    {r.emoji}
                  </span>
                ))}
                <input
                  type="range"
                  min={0}
                  max={clock.duration}
                  step={0.1}
                  value={clock.time}
                  onChange={(e) => clock.seek(Number(e.target.value))}
                  className="absolute inset-x-0 top-1.5 h-5 w-full cursor-pointer opacity-0"
                  aria-label="Seek"
                />
              </div>
              <div className="mt-1 flex items-center gap-3 text-sm">
                <button
                  className="flex size-9 items-center justify-center rounded-full bg-orange-600 text-white hover:bg-orange-700"
                  onClick={() => (clock.playing ? clock.pause() : clock.play())}
                  aria-label={clock.playing ? 'Pause' : 'Play'}
                >
                  {clock.playing ? '❚❚' : '▶'}
                </button>
                <span className="tabular-nums text-stone-600">
                  {fmt(clock.time)} / {fmt(clock.duration)}
                </span>
                <span className="hidden truncate text-stone-500 sm:inline">
                  {lastReaction && (
                    <>
                      {lastReaction.emoji} {lastReaction.label}
                    </>
                  )}
                </span>
                <span className="ml-auto flex gap-1">
                  {[1, 2, 4].map((r) => (
                    <button
                      key={r}
                      onClick={() => clock.changeRate(r)}
                      className={`rounded-full px-2.5 py-1 text-xs font-semibold ${clock.rate === r ? 'bg-orange-600 text-white' : 'bg-stone-100 text-stone-600'}`}
                    >
                      {r}×
                    </button>
                  ))}
                </span>
              </div>
            </div>

            {/* step strip */}
            <div className="mt-3 flex gap-2 overflow-x-auto pb-1">
              {steps.map((s, i) => (
                <button
                  key={s.n}
                  onClick={() => pick(i)}
                  className={`min-w-28 flex-1 rounded-xl px-3 py-2 text-left text-xs transition ${
                    i === index ? 'bg-orange-600 text-white shadow-md' : 'bg-white text-stone-600 ring-1 ring-haldi-100 hover:bg-orange-50'
                  }`}
                >
                  <span className="block font-bold">Step {s.n}</span>
                  <span className="block truncate">{s.title}</span>
                </button>
              ))}
            </div>
          </section>

          {/* Right: slideshow */}
          <section>
            <Slideshow
              steps={steps}
              index={index}
              onPick={pick}
              follow={follow}
              onFollow={(f) => {
                setFollow(f)
                setManual(autoIndex)
              }}
            />
          </section>
        </div>
      </div>
    </div>
  )
}
