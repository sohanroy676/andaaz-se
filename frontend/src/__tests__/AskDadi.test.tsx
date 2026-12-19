import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import AskDadi, { QuestionCard } from '../components/AskDadi'
import { question } from './fixtures'

describe('Ask Dadi', () => {
  it('sends the tapped choice', async () => {
    const onAnswer = vi.fn()
    render(<QuestionCard question={question} lang="en" onAnswer={onAnswer} />)
    await userEvent.click(screen.getByRole('button', { name: 'About right' }))
    expect(onAnswer).toHaveBeenCalledWith('right')
  })

  it('sends a typed answer as a value', async () => {
    const onAnswer = vi.fn()
    render(<QuestionCard question={question} lang="en" onAnswer={onAnswer} />)
    await userEvent.type(screen.getByLabelText("Dadi's answer"), 'do chammach')
    await userEvent.click(screen.getByRole('button', { name: 'Send' }))
    expect(onAnswer).toHaveBeenCalledWith('value', 'do chammach')
  })

  it('shows Hindi text and the timestamp', () => {
    render(<QuestionCard question={question} lang="hi" onAnswer={() => {}} />)
    expect(screen.getByText(/घी कितना/)).toBeInTheDocument()
    expect(screen.getByText(/00:12/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'सही है' })).toBeInTheDocument()
  })

  it('shows answered questions without buttons and counts pending ones', () => {
    const answered = { ...question, id: 'q2', answer: 'right' }
    render(<AskDadi questions={[question, answered]} lang="en" onAnswer={() => {}} />)
    expect(screen.getByText(/1 quick question\./)).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: 'About right' })).toHaveLength(1)
  })

  it('until questions offer yes or not sure and no free text', () => {
    const until = { ...question, kind: 'until' as const, options: ['right', 'dont_know'] as const }
    render(<QuestionCard question={{ ...until, options: [...until.options] }} lang="en" onAnswer={() => {}} />)
    expect(screen.getByRole('button', { name: 'Yes, that’s it' })).toBeInTheDocument()
    expect(screen.queryByLabelText("Dadi's answer")).toBeNull()
  })
})
