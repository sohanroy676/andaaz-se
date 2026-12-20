import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createRef } from 'react'
import { describe, expect, it, vi } from 'vitest'
import type { Phrase } from '../api'
import SlideshowRecipe from '../components/SlideshowRecipe'
import { reactionFor } from '../reactions'
import { recipe } from './fixtures'

const withVideo = { ...recipe, video_url: '/media/v.mp4' }
const phrases: Phrase[] = [
  { start: 2, end: 6, text: 'thoda sa ghee daalo', words: [] },
  { start: 40, end: 44, text: 'gaajar daal do', words: [] },
]

function show(props: Partial<Parameters<typeof SlideshowRecipe>[0]> = {}) {
  const videoRef = createRef<HTMLVideoElement>()
  render(
    <SlideshowRecipe recipe={withVideo} phrases={phrases} lang="en" servings={4} videoRef={videoRef} onJump={() => {}} {...props} />,
  )
  const seek = (t: number) => {
    videoRef.current!.currentTime = t
    fireEvent.seeked(videoRef.current!)
  }
  return { seek, slide: () => screen.getByTestId('slide') }
}

describe('Slideshow recipe', () => {
  it('opens on the ingredients, then shows each step with its amount', () => {
    const { seek, slide } = show()
    expect(slide()).toHaveTextContent('Ingredients')
    expect(slide()).toHaveTextContent('4 pieces')
    seek(10)
    expect(slide()).toHaveTextContent('Heat the kadhai. Add ghee.')
    expect(slide()).toHaveTextContent('30–45 ml')
    expect(within(slide()).getByText(/👁 seen/)).toBeInTheDocument()
    expect(slide()).not.toHaveTextContent('cardamom')
  })

  it('follows the video and can be turned by hand', async () => {
    const { seek, slide } = show()
    seek(40)
    expect(slide()).toHaveTextContent('Add carrots and stir until darker.')
    expect(slide()).toHaveTextContent('Time unknown, go by look')
    await userEvent.click(screen.getByRole('button', { name: 'Previous slide' }))
    expect(slide()).toHaveTextContent('Heat the kadhai.')
    seek(184)
    expect(slide()).toHaveTextContent('Enjoy!')
    expect(slide()).toHaveTextContent('Hot ghee or oil splatters.')
  })

  it('reacts only to words the cook said', () => {
    const { seek } = show()
    seek(3)
    expect(screen.getByTestId('reaction')).toHaveTextContent('thoda sa')
    expect(screen.getByTestId('caption')).toHaveTextContent('thoda sa ghee daalo')
    seek(41)
    expect(screen.queryByTestId('reaction')).not.toBeInTheDocument()
    expect(reactionFor('थोड़ा सा घी डालो')?.words).toContain('सा')
    expect(reactionFor('So good.')?.emoji).toBe('😋')
    expect(reactionFor('Bye.')?.emoji).toBe('🙏')
    expect(reactionFor('Toast the bread on both sides.')).toBeNull()
  })

  it('pauses before the next step when asked to', async () => {
    const { seek } = show()
    const video = document.querySelector('video')!
    video.pause = vi.fn()
    await userEvent.click(screen.getByRole('switch', { name: 'Pause before next step' }))
    seek(29.8)
    fireEvent.play(video)
    video.currentTime = 29.95
    await waitFor(() => expect(video.pause).toHaveBeenCalled())
    fireEvent.pause(video)
    expect(screen.getByRole('status')).toHaveTextContent('step 2')
  })

  it('jumps to the evidence', async () => {
    const onJump = vi.fn()
    const { seek, slide } = show({ onJump })
    seek(10)
    await userEvent.click(within(slide()).getByRole('button', { name: '▶ 00:12' }))
    expect(onJump).toHaveBeenCalledWith(12)
  })

  it('keeps the video beside other content', () => {
    show({ children: <p>questions here</p> })
    expect(screen.getByText('questions here')).toBeInTheDocument()
    expect(screen.queryByTestId('slide')).not.toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Play video' })).toBeInTheDocument()
  })
})
