import { useCallback, useEffect, useRef, useState } from 'react'
import { api, mediaUrl, type Choice, type Phrase, type Question, type Recipe } from '../api'
import AskDadi from '../components/AskDadi'
import CookMode from '../components/CookMode'
import RecipeCard from '../components/RecipeCard'
import SyncedVideo from '../components/SyncedVideo'
import { LangContext, useT, type Lang } from '../i18n'
import { go } from '../router'

export default function RecipePage({ id, tab }: { id: string; tab: 'card' | 'ask' }) {
  const [recipe, setRecipe] = useState<Recipe | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [lang, setLang] = useState<Lang>('en')
  const [servings, setServings] = useState(4)
  const [busy, setBusy] = useState(false)
  const [cooking, setCooking] = useState(false)
  const video = useRef<HTMLVideoElement>(null)
  const [phrases, setPhrases] = useState<Phrase[]>([])
  const [active, setActive] = useState<number[]>([])
  const [follow, setFollow] = useState(true)
  const onActive = useCallback((ns: number[]) => setActive(ns), [])

  useEffect(() => {
    api
      .transcript(id)
      .then(setPhrases)
      .catch(() => setPhrases([])) // captions are extra; the recipe still works without them
  }, [id])

  useEffect(() => {
    // Keep the current step in sight, but not before the video has been started or moved.
    if (!follow || !active.length || !video.current?.currentTime) return
    document.getElementById(`step-${active[0]}`)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [active, follow])

  useEffect(() => {
    api
      .recipe(id)
      .then((r) => {
        setRecipe(r)
        setServings(r.servings ?? 4)
      })
      .catch((err) => setError(err instanceof Error ? err.message : String(err)))
  }, [id])

  if (error) return <p className="card text-red-800">{error}</p>
  if (!recipe) return <p className="text-center text-stone-500">Loading…</p>

  const pending = recipe.questions.filter((q) => !q.answer).length

  async function answer(q: Question, choice: Choice, text?: string) {
    setBusy(true)
    try {
      setRecipe(await api.answer(id, q.id, choice, text))
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
    }
  }

  function jump(t: number) {
    const v = video.current
    if (!v) return
    v.currentTime = t
    v.play().catch(() => undefined)
  }

  async function remove() {
    if (!window.confirm('Delete this recipe, its video and all clips?')) return
    await api.deleteJob(id)
    go('/cookbook')
  }

  const share = `https://wa.me/?text=${encodeURIComponent(`${recipe.title} — ${window.location.href}`)}`

  return (
    <LangContext.Provider value={lang}>
      <div className="space-y-4">
        <header className="space-y-2">
          <h1 className="text-3xl font-bold text-haldi-900">{recipe.title}</h1>
          <p className="text-sm text-stone-600">
            {recipe.cook && <>by {recipe.cook} · </>}
            {recipe.private_mode
              ? '🔒 Private mode (Amazon Nova)'
              : ['offline', 'replay'].includes(recipe.model)
                ? 'no live model'
                : `Strands Agents (AWS open source) · ${recipe.model}`}
            {recipe.eval.total > 0 && ` · ${recipe.eval.confirmed}/${recipe.eval.total} amounts confirmed by the cook`}
          </p>
          <div className="flex flex-wrap items-center gap-2">
            <button className="btn-ghost" onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}>
              {lang === 'en' ? 'हिंदी' : 'English'}
            </button>
            <ServingsControl value={servings} onChange={setServings} />
            <button className="btn-primary" onClick={() => setCooking(true)}>
              🍳 <CookLabel />
            </button>
          </div>
        </header>

        <div className={recipe.video_url ? 'lg:grid lg:grid-cols-2 lg:items-start lg:gap-6' : ''}>
          {recipe.video_url && (
            <div className="sticky top-0 z-[5] bg-haldi-50 py-2 lg:top-4">
              <SyncedVideo
                videoRef={video}
                src={mediaUrl(recipe.video_url) ?? ''}
                phrases={phrases}
                steps={recipe.steps}
                lang={lang}
                follow={follow}
                onFollow={setFollow}
                onActive={onActive}
              />
            </div>
          )}
          <div className="space-y-4">
            <nav className="flex gap-2 border-b border-haldi-200">
              <a href={`#/recipe/${id}`} className={`px-3 py-2 font-semibold ${tab === 'card' ? 'border-b-2 border-haldi-700' : 'text-stone-500'}`}>
                Recipe
              </a>
              <a href={`#/recipe/${id}/ask`} className={`px-3 py-2 font-semibold ${tab === 'ask' ? 'border-b-2 border-haldi-700' : 'text-stone-500'}`}>
                Ask Dadi {pending > 0 && <span className="rounded-full bg-haldi-700 px-2 text-xs text-white">{pending}</span>}
              </a>
            </nav>

            {recipe.warnings.length > 0 && (
              <ul className="space-y-1 text-sm text-amber-900">
                {recipe.warnings.map((w) => (
                  <li key={w}>⚠ {w}</li>
                ))}
              </ul>
            )}

            {tab === 'ask' ? (
              <>
                <AskDadi questions={recipe.questions} lang={lang} busy={busy} onAnswer={answer} />
                <a className="btn-primary w-full" href={`#/recipe/${id}`}>
                  See the recipe →
                </a>
              </>
            ) : (
              <RecipeCard recipe={recipe} lang={lang} servings={servings} activeSteps={active} onJump={jump} />
            )}

            <footer className="flex flex-wrap gap-2 pt-4">
              <a className="btn-ghost" href={share} target="_blank" rel="noreferrer">
                Share on WhatsApp
              </a>
              <button className="btn-ghost text-red-700" onClick={remove}>
                Delete recipe and video
              </button>
            </footer>
          </div>
        </div>
        {cooking && <CookMode recipe={recipe} lang={lang} onExit={() => setCooking(false)} />}
      </div>
    </LangContext.Provider>
  )
}

function CookLabel() {
  const t = useT()
  return <>{t('cookMode')}</>
}

function ServingsControl({ value, onChange }: { value: number; onChange: (n: number) => void }) {
  const t = useT()
  return (
    <span className="inline-flex items-center gap-2 rounded-xl border border-haldi-200 bg-white px-2 py-1">
      <button aria-label="fewer servings" className="px-2 text-lg" onClick={() => onChange(Math.max(1, value - 1))}>
        −
      </button>
      <span className="text-sm">
        {t('servings')}: <b data-testid="servings">{value}</b>
      </span>
      <button aria-label="more servings" className="px-2 text-lg" onClick={() => onChange(value + 1)}>
        +
      </button>
    </span>
  )
}
