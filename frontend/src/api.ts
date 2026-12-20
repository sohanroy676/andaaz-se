// Types mirror backend/andaaz/schemas.py. The API is same-origin (Vite proxies /api in dev);
// set VITE_API_BASE when the frontend is hosted apart from the backend (Amplify).

export type Provenance = 'said' | 'seen' | 'inferred' | 'user'
export type JobStatus = 'pending' | 'running' | 'needs_review' | 'ready' | 'error'
export type Choice = 'less' | 'right' | 'more' | 'dont_know' | 'value'

export interface Quantity {
  min: number
  max: number
  unit: string
}

export interface Ingredient {
  name: string
  name_hi: string | null
  qty: Quantity
  said: string | null
  provenance: Provenance
  evidence_ts: number[]
  confidence: number
  user_confirmed: boolean
  step_ns: number[]
  notes: string[]
  per_step: Record<string, Quantity>
  scales: boolean
}

export interface RecipeStep {
  n: number
  text: string
  text_hi: string | null
  quote: string | null
  start: number
  end: number
  track: 'main' | 'meanwhile'
  look_for: string[]
  sensory: string[]
  heat: string | null
  minutes: { min: number; max: number } | null
  said_minutes: number | null
  time_unknown: boolean
  inferred: boolean
  evidence_ts: number[]
  done_ts: number | null
  user_confirmed: boolean
  notes: string[]
  before_thumb: string | null
  done_thumb: string | null
  clip: string | null
}

export interface Question {
  id: string
  kind: 'quantity' | 'until' | 'duration' | 'visibility'
  target: string
  text: string
  text_hi: string | null
  frame_ts: number | null
  frame: string | null
  clip: string | null
  impact: number
  options: Choice[]
  answer: string | null
}

export interface Prerequisite {
  text: string
  ingredient: string | null
  evidence_ts: number[]
  provenance: Provenance
}

export interface Recipe {
  id: string
  title: string
  cook: string | null
  servings: number | null
  utensil_ml: number | null
  video_duration: number
  video_url: string | null
  prerequisites: Prerequisite[]
  ingredients: Ingredient[]
  steps: RecipeStep[]
  questions: Question[]
  warnings: string[]
  safety: string[]
  eval: { confirmed: number; total: number }
  model: string
  private_mode: boolean
  language_codes: string[]
}

export interface Phrase {
  start: number
  end: number
  text: string
  words: { start: number; end: number; text: string }[]
}

export interface Job {
  job_id: string
  stage: string
  status: JobStatus
  error: string | null
  created: string
  recipe_id: string | null
  private_mode: boolean
}

export interface JobMeta {
  cook?: string
  dish?: string
  servings?: number
  katori_ml?: number
  private_mode: boolean
  consent: boolean
  filename: string
  content_type: string
  size_bytes: number
}

export interface RecipeSummary {
  id: string
  title: string
  cook: string | null
  servings: number | null
  ingredients: number
  steps: number
  pending_questions: number
  thumb: string | null
}

const BASE = (import.meta.env.VITE_API_BASE as string | undefined)?.replace(/\/$/, '') ?? ''

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: init?.body ? { 'Content-Type': 'application/json', ...init.headers } : init?.headers,
  })
  if (!res.ok) {
    let message = res.statusText
    try {
      const body = await res.json()
      message = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail ?? body)
    } catch {
      /* not JSON */
    }
    throw new ApiError(res.status, message)
  }
  return (await res.json()) as T
}

/** Absolute URL for a link the API returned (local storage gives paths on the API host). */
export function mediaUrl(url: string | null): string | null {
  if (!url) return null
  return url.startsWith('/') ? `${BASE}${url}` : url
}

export const api = {
  health: () => call<{ model: string; storage: string; transcribe: string; private_mode: boolean }>('/api/health'),
  createJob: (meta: JobMeta) =>
    call<{ job: Job; upload: { url: string; headers: Record<string, string> } }>('/api/jobs', {
      method: 'POST',
      body: JSON.stringify(meta),
    }),
  start: (id: string) => call<{ ok: boolean }>(`/api/jobs/${id}/start`, { method: 'POST' }),
  retry: (id: string) => call<{ ok: boolean }>(`/api/jobs/${id}/retry`, { method: 'POST' }),
  demo: (privateMode: boolean) =>
    call<{ job: Job }>(`/api/demo?private_mode=${privateMode}`, { method: 'POST' }),
  job: (id: string) => call<Job>(`/api/jobs/${id}`),
  deleteJob: (id: string) => call<{ ok: boolean }>(`/api/jobs/${id}`, { method: 'DELETE' }),
  recipe: (id: string) => call<Recipe>(`/api/recipes/${id}`),
  transcript: (id: string) => call<Phrase[]>(`/api/recipes/${id}/transcript`),
  recipes: () => call<RecipeSummary[]>('/api/recipes'),
  answer: (id: string, questionId: string, choice: Choice, text?: string) =>
    call<Recipe>(`/api/recipes/${id}/answers`, {
      method: 'POST',
      body: JSON.stringify({ answers: [{ question_id: questionId, choice, text: text || null }] }),
    }),
  chat: (id: string, question: string, step?: number) =>
    call<{ answer: string; grounded: boolean }>(`/api/recipes/${id}/chat`, {
      method: 'POST',
      body: JSON.stringify({ question, step: step ?? null }),
    }),
}

/** PUT the video to the presigned URL with upload progress (fetch has no upload progress). */
export function uploadVideo(
  url: string,
  headers: Record<string, string>,
  file: File,
  onProgress: (fraction: number) => void,
): Promise<void> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('PUT', mediaUrl(url) ?? url)
    for (const [k, v] of Object.entries(headers)) xhr.setRequestHeader(k, v)
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress(e.loaded / e.total)
    xhr.onload = () =>
      xhr.status < 300 ? resolve() : reject(new ApiError(xhr.status, 'Upload failed'))
    xhr.onerror = () => reject(new ApiError(0, 'Network error during upload'))
    xhr.send(file)
  })
}
