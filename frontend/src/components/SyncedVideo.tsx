import { useEffect, useState, type RefObject } from 'react'
import type { Phrase, RecipeStep } from '../api'
import { useT, type Lang } from '../i18n'
import { activeSteps, currentPhrase, currentWord } from '../sync'

/** The cooking video with what is being said and which step it is, kept in time with it. */
export default function SyncedVideo(props: {
  videoRef: RefObject<HTMLVideoElement | null>
  src: string
  phrases: Phrase[]
  steps: RecipeStep[]
  lang: Lang
  follow: boolean
  onFollow: (follow: boolean) => void
  onActive: (steps: number[]) => void
}) {
  const { videoRef, phrases, steps, lang, onActive } = props
  const t = useT()
  const [time, setTime] = useState(0)
  const [playing, setPlaying] = useState(false)
  const read = () => setTime(videoRef.current?.currentTime ?? 0)

  // `timeupdate` fires only a few times a second; follow every frame while playing.
  useEffect(() => {
    if (!playing) return
    let frame = requestAnimationFrame(function tick() {
      setTime(videoRef.current?.currentTime ?? 0)
      frame = requestAnimationFrame(tick)
    })
    return () => cancelAnimationFrame(frame)
  }, [playing, videoRef])

  const activeKey = activeSteps(steps, time).join(',')
  useEffect(() => {
    onActive(activeKey ? activeKey.split(',').map(Number) : [])
  }, [activeKey, onActive])

  const phrase = currentPhrase(phrases, time)
  const word = phrase ? currentWord(phrase, time) : -1
  const step = steps.find((s) => String(s.n) === activeKey.split(',')[0])

  return (
    <div className="space-y-2">
      <video
        ref={videoRef}
        src={props.src}
        controls
        playsInline
        className="max-h-[32vh] w-full rounded-2xl bg-black lg:max-h-[62vh]"
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        onEnded={() => setPlaying(false)}
        onTimeUpdate={read}
        onSeeked={read}
      />
      <p className="min-h-14 rounded-xl bg-stone-900 px-3 py-2 text-center text-lg text-stone-300" data-testid="caption">
        {phrase &&
          (phrase.words.length
            ? phrase.words.map((w, i) => (
                <span key={i} className={i === word ? 'font-bold text-amber-300' : i < word ? 'text-white' : ''}>
                  {w.text}{' '}
                </span>
              ))
            : phrase.text)}
      </p>
      <div className="flex items-start gap-3 text-sm">
        <p className="line-clamp-2 flex-1">
          {step && (
            <>
              <b>
                {t('step')} {step.n}:
              </b>{' '}
              {lang === 'hi' && step.text_hi ? step.text_hi : step.text}
            </>
          )}
        </p>
        <label className="flex items-center gap-1 whitespace-nowrap">
          <input type="checkbox" checked={props.follow} onChange={(e) => props.onFollow(e.target.checked)} />
          {t('follow')}
        </label>
      </div>
    </div>
  )
}
