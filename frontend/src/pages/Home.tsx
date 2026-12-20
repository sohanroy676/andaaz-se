import { useEffect, useState, type FormEvent } from 'react'
import { api, uploadVideo } from '../api'
import { go } from '../router'

const MAX_BYTES = 1024 ** 3
const TIPS = [
  ['📱', 'Phone on a stand, landscape', 'Keep both hands free for the cook.'],
  ['🍳', 'Keep the pan in frame', 'The app reads colour and amounts from the picture.'],
  ['🗣', 'Ask while filming', '"Kitna daalna hai?" — Dadi’s answers are gold.'],
]

export default function Home() {
  const [file, setFile] = useState<File | null>(null)
  const [consent, setConsent] = useState(false)
  const [privateMode, setPrivateMode] = useState(false)
  const [canBePrivate, setCanBePrivate] = useState(false)
  const [cook, setCook] = useState('')
  const [dish, setDish] = useState('')
  const [servings, setServings] = useState('')
  const [katori, setKatori] = useState('')
  const [progress, setProgress] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  const tooBig = file !== null && file.size > MAX_BYTES

  useEffect(() => {
    api
      .health()
      .then((h) => setCanBePrivate(h.private_mode))
      .catch(() => undefined)
  }, [])

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!file || !consent || tooBig) return
    setError(null)
    setProgress(0)
    try {
      const { job, upload } = await api.createJob({
        cook: cook || undefined,
        dish: dish || undefined,
        servings: servings ? Number(servings) : undefined,
        katori_ml: katori ? Number(katori) : undefined,
        private_mode: privateMode,
        consent,
        filename: file.name,
        content_type: file.type || 'video/mp4',
        size_bytes: file.size,
      })
      await uploadVideo(upload.url, upload.headers, file, setProgress)
      await api.start(job.job_id)
      go(`/job/${job.job_id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
      setProgress(null)
    }
  }

  async function demo() {
    setError(null)
    try {
      const { job } = await api.demo(privateMode)
      go(`/job/${job.job_id}`)
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    }
  }

  return (
    <div className="space-y-6">
      <section className="pt-slide-in text-center">
        <div className="pt-float mb-2 text-5xl" aria-hidden>
          👵🏽🍲
        </div>
        <h1 className="text-4xl font-extrabold tracking-tight text-haldi-900">Save a family recipe</h1>
        <p className="mt-2 text-stone-600">
          Upload a video of someone cooking and talking. We turn every “thoda sa” and “jab tak”
          into a recipe a first-timer can follow, with the moment from the video to prove it.
        </p>
      </section>

      <section className="grid gap-3 sm:grid-cols-3">
        {TIPS.map(([icon, title, body]) => (
          <div key={title} className="card pt-pop">
            <div className="text-2xl">{icon}</div>
            <div className="font-semibold">{title}</div>
            <div className="text-sm text-stone-600">{body}</div>
          </div>
        ))}
      </section>

      <form onSubmit={submit} className="card space-y-4">
        <label className="block">
          <span className="font-semibold">Cooking video</span>
          <input
            type="file"
            accept="video/*"
            className="mt-1 block w-full text-sm"
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          />
          {tooBig && <span className="text-sm text-red-700">Videos up to 1 GB, please.</span>}
          <span className="text-xs text-stone-500">Up to 15 minutes. It stays private.</span>
        </label>

        <div className="grid gap-3 sm:grid-cols-2">
          <Field label="Cook's name" value={cook} onChange={setCook} placeholder="Dadi" />
          <Field label="Dish" value={dish} onChange={setDish} placeholder="Gajar ka halwa" />
          <Field label="Servings" value={servings} onChange={setServings} type="number" placeholder="4" />
          <Field label="Your katori ≈ ml" value={katori} onChange={setKatori} type="number" placeholder="150" />
        </div>

        {canBePrivate && (
          <label className="flex items-start gap-2">
            <input type="checkbox" checked={privateMode} onChange={(e) => setPrivateMode(e.target.checked)} className="mt-1" />
            <span>
              <span className="font-semibold">Private mode</span>
              <span className="block text-sm text-stone-600">
                Uses only Amazon Bedrock (Nova). Nothing is sent to Gemini.
              </span>
            </span>
          </label>
        )}

        <label className="flex items-start gap-2 rounded-xl bg-haldi-100 p-3">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="mt-1" />
          <span className="text-sm">
            The person in this video agreed to be recorded and to have this video processed.
          </span>
        </label>

        {error && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-800">{error}</p>}

        <div className="flex flex-wrap items-center gap-3">
          <button className="btn-primary" disabled={!file || !consent || tooBig || progress !== null}>
            {progress === null ? 'Make the recipe' : `Uploading ${Math.round(progress * 100)}%`}
          </button>
          <button type="button" className="btn-ghost" onClick={demo}>
            Try the demo video
          </button>
          <a className="ml-auto text-sm font-semibold text-haldi-700 underline" href="#/cookbook">
            Family cookbook →
          </a>
        </div>
      </form>
    </div>
  )
}

function Field(props: {
  label: string
  value: string
  onChange: (v: string) => void
  placeholder?: string
  type?: string
}) {
  return (
    <label className="block">
      <span className="text-sm font-semibold">{props.label}</span>
      <input
        type={props.type ?? 'text'}
        min={props.type === 'number' ? 1 : undefined}
        value={props.value}
        placeholder={props.placeholder}
        onChange={(e) => props.onChange(e.target.value)}
        className="mt-1 w-full rounded-lg border border-haldi-200 px-3 py-2"
      />
    </label>
  )
}
