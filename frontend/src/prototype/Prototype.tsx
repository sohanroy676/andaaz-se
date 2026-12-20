import { useCallback, useEffect, useState } from 'react'
import ProcessingScreen from './ProcessingScreen'
import ResultsScreen from './ResultsScreen'
import UploadScreen from './UploadScreen'
import './prototype.css'

type Stage = 'upload' | 'processing' | 'results'

/**
 * UI-only prototype of the upload -> processing -> slideshow flow, on mock data.
 * `start` lets the recipe route open straight on the results screen.
 */
export default function Prototype({ start = 'upload' }: { start?: Stage }) {
  const [stage, setStage] = useState<Stage>(start)
  const [fileUrl, setFileUrl] = useState<string | null>(null)

  useEffect(() => () => {
    if (fileUrl) URL.revokeObjectURL(fileUrl)
  }, [fileUrl])

  const done = useCallback(() => setStage('results'), [])

  if (stage === 'processing') return <ProcessingScreen onDone={done} />
  if (stage === 'results')
    return (
      <ResultsScreen
        fileUrl={fileUrl}
        onRestart={() => {
          setFileUrl(null)
          setStage('upload')
        }}
      />
    )
  return (
    <UploadScreen
      onStart={(file) => {
        setFileUrl(file ? URL.createObjectURL(file) : null)
        setStage('processing')
      }}
    />
  )
}
