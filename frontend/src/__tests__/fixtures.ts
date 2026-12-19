import type { Question, Recipe } from '../api'

export const question: Question = {
  id: 'qty-ghee',
  kind: 'quantity',
  target: 'ghee',
  text: 'At 00:12 she said "thoda sa ghee daalo". How much ghee (घी)? It looks like 15-45 ml. Right?',
  text_hi: 'घी कितना? लगभग 15-45 ml। सही है?',
  frame_ts: 12,
  frame: null,
  clip: null,
  impact: 0.6,
  options: ['less', 'right', 'more', 'dont_know'],
  answer: null,
}

export const recipe: Recipe = {
  id: 'r1',
  title: 'Gajar ka halwa',
  cook: 'Dadi',
  servings: 4,
  utensil_ml: null,
  video_duration: 185,
  video_url: null,
  prerequisites: [{ text: 'Carrot, grated (done before filming)', ingredient: 'carrot', evidence_ts: [30], provenance: 'inferred' }],
  ingredients: [
    {
      name: 'ghee', name_hi: 'घी', qty: { min: 30, max: 45, unit: 'ml' }, said: 'thoda sa ghee daalo',
      provenance: 'seen', evidence_ts: [12], confidence: 0.8, user_confirmed: false, step_ns: [1],
      notes: [], per_step: {}, scales: true,
    },
    {
      name: 'cardamom', name_hi: 'इलायची', qty: { min: 4, max: 4, unit: 'piece' }, said: 'chaar elaichi',
      provenance: 'said', evidence_ts: [146], confidence: 0.7, user_confirmed: false, step_ns: [4],
      notes: [], per_step: {}, scales: false,
    },
  ],
  steps: [
    {
      n: 1, text: 'Heat the kadhai. Add ghee.', text_hi: 'कढ़ाई गरम करें। घी डालें।', quote: 'thoda sa ghee daalo',
      start: 2, end: 30, track: 'main', look_for: ['ghee shimmers'], sensory: [], heat: 'low',
      minutes: null, said_minutes: null, time_unknown: false, inferred: false, evidence_ts: [12],
      done_ts: null, user_confirmed: false, notes: [], before_thumb: null, done_thumb: null, clip: null,
    },
    {
      n: 2, text: 'Add carrots and stir until darker.', text_hi: null, quote: 'jab tak rang gehra na ho jaaye',
      start: 30, end: 90, track: 'meanwhile', look_for: ['deep orange'], sensory: ['khushboo badal jaayegi'],
      heat: null, minutes: null, said_minutes: null, time_unknown: true, inferred: false, evidence_ts: [36],
      done_ts: 76, user_confirmed: false, notes: [], before_thumb: null, done_thumb: null, clip: null,
    },
  ],
  questions: [question],
  warnings: [],
  safety: ['Hot ghee or oil splatters.'],
  eval: { confirmed: 0, total: 2 },
  model: 'offline',
  private_mode: false,
  language_codes: ['hi-IN'],
}
