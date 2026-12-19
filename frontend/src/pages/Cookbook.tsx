import { useEffect, useState } from 'react'
import { api, mediaUrl, type RecipeSummary } from '../api'

export default function Cookbook() {
  const [items, setItems] = useState<RecipeSummary[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    api.recipes().then(setItems).catch((e) => setError(e instanceof Error ? e.message : String(e)))
  }, [])
  if (error) return <p className="card text-red-800">{error}</p>
  if (!items) return <p className="text-center text-stone-500">Loading…</p>
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-haldi-900">Family cookbook</h1>
      {items.length === 0 && (
        <p className="card">
          No recipes yet. <a className="underline" href="#/">Save the first one.</a>
        </p>
      )}
      <ul className="grid gap-3 sm:grid-cols-2">
        {items.map((r) => (
          <li key={r.id}>
            <a href={`#/recipe/${r.id}`} className="card flex gap-3 hover:ring-haldi-500">
              {r.thumb && <img src={mediaUrl(r.thumb) ?? undefined} alt="" className="h-20 w-28 rounded-lg object-cover" />}
              <div>
                <div className="font-semibold">{r.title}</div>
                <div className="text-sm text-stone-600">{r.cook ? `by ${r.cook}` : 'family recipe'}</div>
                <div className="text-xs text-stone-500">
                  {r.ingredients} ingredients · {r.steps} steps
                  {r.pending_questions > 0 && ` · ${r.pending_questions} to ask`}
                </div>
              </div>
            </a>
          </li>
        ))}
      </ul>
    </div>
  )
}
