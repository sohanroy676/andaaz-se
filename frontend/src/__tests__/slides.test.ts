import { describe, expect, it } from 'vitest'
import type { Phrase } from '../api'
import { buildSlides, slideAt, splitText, stopBefore } from '../slides'
import { recipe } from './fixtures'

const long =
  'Heat the pan, add some butter, and toast the bread on both sides until golden brown. For 0.5 minutes, quickly fry the ham on each side.'

describe('slides', () => {
  it('holds the video just before the next step, once', () => {
    const starts = [{ n: 2, time: 30 }]
    expect(stopBefore(29.85, 29.92, starts)).toEqual({ n: 2, at: 29.9 })
    expect(stopBefore(29.9, 29.95, starts)).toBeNull() // playing on from the held spot
    expect(stopBefore(10, 40, starts)).toBeNull() // the viewer jumped
  })

  it('splits long steps into parts and takes the tip out', () => {
    expect(splitText(long).parts).toHaveLength(2)
    expect(splitText(long).parts[1]).toMatch(/^For 0\.5 minutes/)
    expect(splitText('Stir gently. Tip: "Don\'t overcook."')).toEqual({ parts: ['Stir gently.'], tip: "Don't overcook." })
  })

  it('keeps the step number across parts and times each part from the words', () => {
    const phrases: Phrase[] = [{ start: 70, end: 74, text: 'quickly fry the ham', words: [] }]
    const steps = [{ ...recipe.steps[0], text: long, start: 30, end: 90 }]
    const slides = buildSlides({ ...recipe, steps }, phrases, 'en')
    expect(slides.map((s) => s.kind)).toEqual(['intro', 'step', 'step', 'end'])
    expect(slides.map((s) => (s.kind === 'step' ? `${s.step.n}:${s.part}/${s.parts}` : ''))).toEqual(['', '1:1/2', '1:2/2', ''])
    expect(slides.map((s) => s.time)).toEqual([0, 30, 70, 181])
    expect(slideAt(slides, 69)).toBe(1)
    expect(slideAt(slides, 71)).toBe(2)
  })
})
