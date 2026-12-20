import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { Phrase, RecipeStep } from '../api'
import { StepCard } from '../components/RecipeCard'
import { activeSteps, currentPhrase, currentWord } from '../sync'

const phrase = (start: number, end: number, text: string): Phrase => ({
  start,
  end,
  text,
  words: text.split(' ').map((w, i) => ({ start: start + i, end: start + i + 0.5, text: w })),
})
const step = (n: number, start: number, end: number): RecipeStep => ({
  n, start, end, text: `step ${n}`, text_hi: null, quote: null, track: 'main', look_for: [], sensory: [],
  heat: null, minutes: null, said_minutes: null, time_unknown: false, inferred: false, evidence_ts: [],
  done_ts: null, user_confirmed: false, notes: [], before_thumb: null, done_thumb: null, clip: null,
})

describe('keeping in time with the video', () => {
  const phrases = [phrase(2, 4, 'ghee daalo'), phrase(10, 13, 'ab chalao phir')]

  it('shows nothing before the first words or in a long silence', () => {
    expect(currentPhrase(phrases, 1)).toBeNull()
    expect(currentPhrase(phrases, 7)).toBeNull()
    expect(currentPhrase(phrases, 4.5)?.text).toBe('ghee daalo')
    expect(currentPhrase(phrases, 10)?.text).toBe('ab chalao phir')
  })

  it('moves along the words', () => {
    expect(currentWord(phrases[1], 9)).toBe(-1)
    expect(currentWord(phrases[1], 11.2)).toBe(1)
    expect(currentWord(phrases[1], 30)).toBe(2)
  })

  it('finds the step, including overlaps and the two ends', () => {
    const steps = [step(1, 5, 20), step(2, 12, 18), step(3, 20, 30)]
    expect(activeSteps(steps, 1)).toEqual([])
    expect(activeSteps(steps, 13)).toEqual([1, 2])
    expect(activeSteps(steps, 20)).toEqual([3])
    expect(activeSteps(steps, 31)).toEqual([3])
  })

  it('marks the current step', () => {
    render(<StepCard step={step(1, 0, 5)} lang="en" active onJump={() => undefined} />)
    expect(screen.getByRole('listitem')).toHaveAttribute('aria-current', 'step')
  })
})
