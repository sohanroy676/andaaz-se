import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import RecipeCard from '../components/RecipeCard'
import { LangContext } from '../i18n'
import { recipe } from './fixtures'

describe('Recipe card', () => {
  it('shows ranges with provenance badges, quotes and prerequisites', () => {
    render(<RecipeCard recipe={recipe} lang="en" servings={4} onJump={() => {}} />)
    expect(screen.getByTestId('qty-ghee')).toHaveTextContent('30–45 ml')
    expect(screen.getByText(/👁 seen/)).toBeInTheDocument()
    expect(screen.getByText(/🗣 said/)).toBeInTheDocument()
    expect(screen.getAllByText('“thoda sa ghee daalo”').length).toBeGreaterThan(0)
    expect(screen.getByText(/done before filming/)).toBeInTheDocument()
    expect(screen.getByText(/Time unknown, go by look/)).toBeInTheDocument()
    expect(screen.getByText('Meanwhile')).toBeInTheDocument()
  })

  it('scales amounts but not spices, and warns', () => {
    render(<RecipeCard recipe={recipe} lang="en" servings={8} onJump={() => {}} />)
    expect(screen.getByTestId('qty-ghee')).toHaveTextContent('60–90 ml')
    expect(screen.getByTestId('qty-cardamom')).toHaveTextContent('4 pieces')
    expect(screen.getByText(/do not scale in a straight line/)).toBeInTheDocument()
    expect(screen.getByText(/not scaled, add to taste/)).toBeInTheDocument()
  })

  it('jumps to the evidence moment', async () => {
    const onJump = vi.fn()
    render(<RecipeCard recipe={recipe} lang="en" servings={4} onJump={onJump} />)
    const row = screen.getByTestId('qty-ghee').closest('li')!
    await userEvent.click(within(row).getByRole('button', { name: /00:12/ }))
    expect(onJump).toHaveBeenCalledWith(12)
  })

  it('switches to Hindi', () => {
    render(
      <LangContext.Provider value="hi">
        <RecipeCard recipe={recipe} lang="hi" servings={4} onJump={() => {}} />
      </LangContext.Provider>,
    )
    expect(screen.getByText('कढ़ाई गरम करें। घी डालें।')).toBeInTheDocument()
    expect(screen.getByText('सामग्री')).toBeInTheDocument()
    expect(screen.getByText('घी')).toBeInTheDocument()
  })
})
