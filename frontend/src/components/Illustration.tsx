// Small animated drawings for a step, picked from what the step says. Decoration only.
import type { Art } from './art'

const LABELS: Record<Art, string> = {
  pan: 'A pan on the flame',
  bowl: 'A bowl being whisked',
  board: 'A knife on a chopping board',
  pour: 'Pouring into a bowl',
  plate: 'A plate being served',
  basket: 'Ingredients being gathered',
}

const steam = (xs: number[], y: number) =>
  xs.map((x, i) => (
    <path key={x} d={`M${x} ${y} q-6 -10 0 -20 q6 -10 0 -20`} fill="none" stroke="#d6d3d1" strokeWidth="3" strokeLinecap="round" className="pt-steam" style={{ animationDelay: `${i * 0.6}s` }} />
  ))

const bowl = <path d="M60 80 Q120 160 180 80 Z" fill="#b45309" />

const DRAWINGS: Record<Art, React.ReactNode> = {
  pan: (
    <>
      <g className="pt-flicker" style={{ transformOrigin: '120px 140px' }}>
        <path d="M100 142 Q105 122 112 132 Q116 116 122 130 Q128 118 132 134 Q138 124 140 142 Z" fill="#f97316" />
      </g>
      {steam([95, 120, 145], 62)}
      <path d="M40 78 Q120 150 200 78 Z" fill="#44403c" />
      <ellipse cx="120" cy="78" rx="80" ry="12" fill="#57534e" />
      <ellipse cx="120" cy="80" rx="70" ry="8" fill="#fbbf24" className="pt-bubble" />
    </>
  ),
  bowl: (
    <>
      {bowl}
      <ellipse cx="120" cy="80" rx="60" ry="10" fill="#fde68a" className="pt-bubble" />
      <g className="pt-stir" style={{ transformOrigin: '120px 90px' }}>
        <path d="M118 30 h5 v35 h-5 z" fill="#78716c" />
        <path d="M120 64 q-18 20 0 30 q18 -10 0 -30 M120 64 v30" fill="none" stroke="#78716c" strokeWidth="3" />
      </g>
    </>
  ),
  board: (
    <>
      <rect x="40" y="90" width="160" height="30" rx="8" fill="#d97706" />
      {[60, 82, 104].map((x) => (
        <rect key={x} x={x} y="74" width="16" height="18" rx="4" fill="#fb7185" />
      ))}
      <g className="pt-stir" style={{ transformOrigin: '180px 80px' }}>
        <path d="M122 62 h50 v16 h-50 q-6 -6 0 -16 z" fill="#d6d3d1" />
        <rect x="172" y="64" width="34" height="11" rx="5" fill="#57534e" />
      </g>
    </>
  ),
  pour: (
    <>
      <path d="M130 18 l44 14 -12 32 -40 -16 z" fill="#e7e5e4" stroke="#a8a29e" strokeWidth="3" />
      <path d="M124 44 Q108 56 112 82" fill="none" stroke="#fdba74" strokeWidth="7" strokeLinecap="round" className="pt-pour" />
      {bowl}
      <ellipse cx="120" cy="80" rx="60" ry="10" fill="#fed7aa" className="pt-bubble" />
    </>
  ),
  plate: (
    <>
      {steam([105, 135], 66)}
      <ellipse cx="120" cy="112" rx="86" ry="18" fill="#fff" stroke="#fdba74" strokeWidth="4" />
      <path d="M76 106 q44 -52 88 0 z" fill="#f59e0b" />
      {[100, 122, 142].map((x, i) => (
        <circle key={x} cx={x} cy={90 - (i % 2) * 10} r="5" fill="#16a34a" className="pt-sparkle" style={{ animationDelay: `${i * 0.4}s` }} />
      ))}
    </>
  ),
  basket: (
    <>
      <circle cx="96" cy="72" r="18" fill="#ef4444" className="pt-float" />
      <circle cx="128" cy="64" r="20" fill="#f59e0b" className="pt-float" style={{ animationDelay: '0.5s' }} />
      <circle cx="152" cy="76" r="15" fill="#22c55e" className="pt-float" style={{ animationDelay: '1s' }} />
      <path d="M58 82 h124 l-14 44 h-96 z" fill="#b45309" />
      <path d="M58 82 h124" stroke="#78350f" strokeWidth="7" strokeLinecap="round" />
    </>
  ),
}

export default function Illustration({ art }: { art: Art }) {
  return (
    <svg viewBox="0 0 240 150" className="h-full w-full" role="img" aria-label={LABELS[art]}>
      {DRAWINGS[art]}
    </svg>
  )
}
