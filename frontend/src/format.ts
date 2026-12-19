import type { Provenance, Quantity } from './api'

export function fmtTs(t: number): string {
  const s = Math.round(t)
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`
}

function nice(x: number): string {
  if (x >= 10) return String(Math.round(x))
  if (x >= 1) return String(Math.round(x * 2) / 2)
  // Small spoon amounts read better as fractions.
  const fractions: [number, string][] = [
    [0.125, '⅛'],
    [0.25, '¼'],
    [0.33, '⅓'],
    [0.5, '½'],
    [0.66, '⅔'],
    [0.75, '¾'],
  ]
  let best = fractions[0]
  for (const f of fractions) if (Math.abs(f[0] - x) < Math.abs(best[0] - x)) best = f
  return best[1]
}

export function fmtQty(q: Quantity, factor = 1): string {
  const lo = q.min * factor
  const hi = q.max * factor
  const unit = q.unit === 'piece' ? (hi > 1 ? 'pieces' : 'piece') : q.unit
  if (nice(lo) === nice(hi)) return `${nice(lo)} ${unit}`
  return `${nice(lo)}–${nice(hi)} ${unit}`
}

export const BADGES: Record<Provenance, { icon: string; en: string; hi: string; tone: string }> = {
  said: { icon: '🗣', en: 'said', hi: 'बोला', tone: 'bg-sky-100 text-sky-900' },
  seen: { icon: '👁', en: 'seen', hi: 'देखा', tone: 'bg-emerald-100 text-emerald-900' },
  inferred: { icon: '🧠', en: 'inferred', hi: 'अंदाज़ा', tone: 'bg-stone-200 text-stone-800' },
  user: { icon: '✅', en: "Dadi's answer", hi: 'दादी ने बताया', tone: 'bg-haldi-200 text-haldi-900' },
}
