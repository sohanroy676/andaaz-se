// Which words and which step belong to a moment in the video.
import type { Phrase, RecipeStep } from './api'

const HOLD_S = 1.5 // a caption stays briefly after the voice stops

export function currentPhrase(phrases: Phrase[], t: number): Phrase | null {
  let found: Phrase | null = null
  for (const p of phrases) if (p.start <= t) found = p
  return found && t < found.end + HOLD_S ? found : null
}

/** Index of the word being said (or last said) in the phrase, -1 before its first word. */
export function currentWord(phrase: Phrase, t: number): number {
  let found = -1
  phrase.words.forEach((w, i) => {
    if (w.start <= t) found = i
  })
  return found
}

/** Step numbers on screen at `t`: usually one, two while a "meanwhile" step overlaps. */
export function activeSteps(steps: RecipeStep[], t: number): number[] {
  const now = steps.filter((s) => s.start <= t && t < s.end).map((s) => s.n)
  if (now.length) return now
  // At the very end of the video the last step stays current.
  const last = steps.at(-1)
  return last && t >= last.end ? [last.n] : []
}
