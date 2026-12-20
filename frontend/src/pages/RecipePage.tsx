import { useEffect, useRef, useState } from 'react'
import { api, type Choice, type Phrase, type Question, type Recipe } from '../api'
import AskDadi from '../components/AskDadi'
import CookMode from '../components/CookMode'
import SlideshowRecipe from '../components/SlideshowRecipe'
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

  useEffect(() => {
    api
      .transcript(id)
      .then(setPhrases)
      .catch(() => setPhrases([])) // captions are extra; the recipe still works without them
  }, [id])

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
    v.scrollIntoView?.({ behavior: 'smooth', block: 'nearest' })
    v.play()?.catch(() => undefined)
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
        <header>
          <h1 className="text-3xl font-extrabold text-haldi-900">{recipe.title}</h1>
          <p className="text-sm text-stone-500">
            {recipe.cook && <>by {recipe.cook} · </>}
            {recipe.private_mode
              ? '🔒 Private mode (Amazon Nova)'
              : ['offline', 'replay'].includes(recipe.model)
                ? 'no live model'
                : `Strands Agents (AWS open source) · ${recipe.model}`}
            {recipe.eval.total > 0 && ` · ${recipe.eval.confirmed}/${recipe.eval.total} amounts confirmed by the cook`}
          </p>
        </header>

        {recipe.warnings.length > 0 && (
          <ul className="space-y-1 text-sm text-amber-900">
            {recipe.warnings.map((w) => (
              <li key={w}>⚠ {w}</li>
            ))}
          </ul>
        )}

        <SlideshowRecipe
          recipe={recipe}
          phrases={phrases}
          lang={lang}
          servings={servings}
          videoRef={video}
          onJump={jump}
          onCook={() => setCooking(true)}
          keys={!cooking}
          tabs={
            <nav className="flex gap-1 rounded-full bg-white p-1 ring-1 ring-haldi-100">
              <a href={`#/recipe/${id}`} className={`rounded-full px-4 py-1.5 text-sm font-semibold ${tab === 'card' ? 'bg-orange-600 text-white' : 'text-stone-500'}`}>
                Recipe
              </a>
              <a href={`#/recipe/${id}/ask`} className={`rounded-full px-4 py-1.5 text-sm font-semibold ${tab === 'ask' ? 'bg-orange-600 text-white' : 'text-stone-500'}`}>
                Ask Dadi{pending > 0 && ` (${pending})`}
              </a>
            </nav>
          }
          actions={
            <>
              <button className="btn-ghost py-1.5 text-sm" onClick={() => setLang(lang === 'en' ? 'hi' : 'en')}>
                {lang === 'en' ? 'हिंदी' : 'English'}
              </button>
              <ServingsControl value={servings} onChange={setServings} />
              <button className="btn-primary py-1.5 text-sm" onClick={() => setCooking(true)}>
                🍳 <CookLabel />
              </button>
            </>
          }
        >
          {tab === 'ask' ? (
            <div className="space-y-4">
              <AskDadi questions={recipe.questions} lang={lang} busy={busy} onAnswer={answer} />
              <a className="btn-primary w-full" href={`#/recipe/${id}`}>
                See the recipe →
              </a>
            </div>
          ) : undefined}
        </SlideshowRecipe>

        <footer className="flex flex-wrap justify-end gap-3 text-sm text-stone-500">
          <a className="underline" href={share} target="_blank" rel="noreferrer">
            Share on WhatsApp
          </a>
          <button className="underline hover:text-red-700" onClick={remove}>
            Delete recipe and video
          </button>
        </footer>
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
