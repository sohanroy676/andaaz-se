// Turns a recipe into a slideshow: an intro, one or more slides per step, and an ending.
import type { Phrase, Recipe, RecipeStep } from './api'
import type { Lang } from './i18n'

const PART_CHARS = 90
const INTRO_S = 8

export type Slide =
  | { kind: 'intro'; time: number }
  | {
      kind: 'step'
      time: number
      step: RecipeStep
      part: number
      parts: number
      text: string
      tip: string | null
    }
  | { kind: 'end'; time: number }

/** A step's sentences packed into slide-sized parts, with any quoted tip taken out. */
export function splitText(text: string): { parts: string[]; tip: string | null } {
  const found = text.match(/(?:Tip|टिप)\s*:\s*["“]([^"”]+)["”][.।]?/)
  const body = found ? text.replace(found[0], '').trim() : text.trim()
  const parts: string[] = []
  // A sentence ends at punctuation followed by a space, so "0.5 minutes" stays whole.
  for (const sentence of body.split(/(?<=[.!?।])\s+/)) {
    const last = parts.at(-1)
    if (last !== undefined && last.length + sentence.length < PART_CHARS) parts[parts.length - 1] = `${last} ${sentence}`
    else parts.push(sentence)
  }
  return { parts, tip: found ? found[1] : null }
}

const words = (s: string) => new Set(s.toLowerCase().match(/[\p{L}\p{M}]{3,}/gu) ?? [])

/** When the cook starts saying this part, or an even share of the step if we cannot tell. */
function partTime(step: RecipeStep, text: string, k: number, count: number, phrases: Phrase[], after: number): number {
  if (k === 0) return Math.max(step.start, after)
  const wanted = words(text)
  const said = phrases.find(
    (p) => p.start > after && p.start < step.end && [...words(p.text)].filter((w) => wanted.has(w)).length >= 2,
  )
  return said ? said.start : Math.max(after + 1, step.start + ((step.end - step.start) * k) / count)
}

export function buildSlides(recipe: Recipe, phrases: Phrase[], lang: Lang): Slide[] {
  const slides: Slide[] = [{ kind: 'intro', time: 0 }]
  let after = 0
  recipe.steps.forEach((step, i) => {
    const { parts, tip } = splitText(lang === 'hi' && step.text_hi ? step.text_hi : step.text)
    parts.forEach((text, k) => {
      let time = partTime(step, text, k, parts.length, phrases, after)
      // Leave the intro on screen for a moment when the first step starts at once.
      if (i === 0 && k === 0) time = Math.max(time, Math.min(INTRO_S, step.end / 2))
      slides.push({ kind: 'step', time, step, part: k + 1, parts: parts.length, text, tip: k === parts.length - 1 ? tip : null })
      after = time
    })
  })
  slides.push({ kind: 'end', time: Math.max(after + 1, recipe.video_duration - 4) })
  return slides
}

const STOP_EARLY_S = 0.1

/** Where each step after the first begins. */
export function stepStarts(slides: Slide[]): { n: number; time: number }[] {
  return slides.flatMap((s) => (s.kind === 'step' && s.part === 1 ? [{ n: s.step.n, time: s.time }] : [])).slice(1)
}

/** The step playback is about to run into between two readings, and where to hold the video. */
export function stopBefore(prev: number, now: number, starts: { n: number; time: number }[]) {
  if (now - prev > 1) return null // a jump made by the viewer, not playback
  // The small margin lets play carry on from a held position.
  const next = starts.find((s) => prev < s.time - STOP_EARLY_S - 0.02 && now >= s.time - STOP_EARLY_S)
  return next ? { n: next.n, at: next.time - STOP_EARLY_S } : null
}

/** The slide showing at `t` seconds into the video. */
export function slideAt(slides: Slide[], t: number): number {
  return slides.reduce((found, s, i) => (s.time <= t ? i : found), 0)
}
