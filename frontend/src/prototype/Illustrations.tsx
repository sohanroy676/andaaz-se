import type { Art } from './mock'

/** Hand-drawn style SVG illustration for a step. Pure decoration; animated by prototype.css. */
export default function Illustration({ art }: { art: Art }) {
  return (
    <svg viewBox="0 0 240 150" className="h-full w-full" role="img" aria-label={LABELS[art]}>
      <defs>
        <radialGradient id="flame" cx="50%" cy="80%" r="60%">
          <stop offset="0%" stopColor="#fde68a" />
          <stop offset="60%" stopColor="#f97316" />
          <stop offset="100%" stopColor="#dc2626" />
        </radialGradient>
      </defs>
      {art === 'serve' ? <Bowl /> : <Kadhai art={art} />}
    </svg>
  )
}

const LABELS: Record<Art, string> = {
  ghee: 'Ghee melting in a kadhai over a low flame',
  carrots: 'Grated carrots falling into the kadhai',
  milk: 'Milk pouring into the kadhai',
  sugar: 'Sugar sprinkling into the halwa',
  cardamom: 'Cardamom and nuts dropping in',
  serve: 'A bowl of warm halwa',
}

const FILL: Record<Exclude<Art, 'serve'>, string> = {
  ghee: '#fcd34d',
  carrots: '#f97316',
  milk: '#fed7aa',
  sugar: '#ea580c',
  cardamom: '#c2410c',
}

function Kadhai({ art }: { art: Exclude<Art, 'serve'> }) {
  return (
    <g>
      {/* flame */}
      <g className="pt-flicker" style={{ transformOrigin: '120px 140px' }}>
        <path d="M100 142 Q105 122 112 132 Q116 116 122 130 Q128 118 132 134 Q138 124 140 142 Z" fill="url(#flame)" />
      </g>
      {/* steam */}
      {[95, 120, 145].map((x, i) => (
        <path
          key={x}
          d={`M${x} 62 q-6 -10 0 -20 q6 -10 0 -20`}
          fill="none"
          stroke="#d6d3d1"
          strokeWidth="3"
          strokeLinecap="round"
          className="pt-steam"
          style={{ animationDelay: `${i * 0.6}s` }}
        />
      ))}
      {/* pan */}
      <path d="M40 78 Q120 150 200 78 Z" fill="#44403c" />
      <ellipse cx="120" cy="78" rx="80" ry="12" fill="#57534e" />
      <ellipse cx="120" cy="80" rx="70" ry="8" fill={FILL[art]} className="pt-bubble" />
      <path d="M36 76 q-10 -2 -12 6 M204 76 q10 -2 12 6" stroke="#44403c" strokeWidth="5" fill="none" strokeLinecap="round" />
      {art === 'ghee' && <Drops color="#fbbf24" />}
      {art === 'carrots' && <Shreds />}
      {art === 'milk' && <Pour />}
      {art === 'sugar' && <Drops color="#ffffff" small />}
      {art === 'cardamom' && <Nuts />}
      {/* spoon */}
      <g className="pt-stir" style={{ transformOrigin: '150px 80px' }}>
        <rect x="146" y="20" width="6" height="64" rx="3" fill="#a16207" transform="rotate(18 150 80)" />
      </g>
    </g>
  )
}

function Drops({ color, small = false }: { color: string; small?: boolean }) {
  return (
    <g>
      {[0, 1, 2, 3, 4].map((i) => (
        <circle
          key={i}
          cx={95 + i * 12}
          cy={10}
          r={small ? 2.5 : 4}
          fill={color}
          stroke="#d97706"
          strokeWidth={small ? 0.5 : 0}
          className="pt-fall"
          style={{ animationDelay: `${i * 0.35}s` }}
        />
      ))}
    </g>
  )
}

function Shreds() {
  return (
    <g>
      {[0, 1, 2, 3, 4, 5].map((i) => (
        <rect
          key={i}
          x={88 + i * 11}
          y={6}
          width="3"
          height="12"
          rx="1.5"
          fill="#fb923c"
          className="pt-fall"
          style={{ animationDelay: `${i * 0.25}s`, transform: `rotate(${i * 25}deg)`, transformBox: 'fill-box' }}
        />
      ))}
      <text x="40" y="40" fontSize="28">🥕</text>
    </g>
  )
}

function Pour() {
  return (
    <g>
      <path d="M150 10 l30 -6 l6 20 l-28 10 Z" fill="#e7e5e4" stroke="#a8a29e" />
      <path d="M152 26 Q140 50 130 76" stroke="#fff7ed" strokeWidth="6" fill="none" strokeLinecap="round" className="pt-pour" />
    </g>
  )
}

function Nuts() {
  return (
    <g>
      {['💚', '🥜', '💚', '🥜'].map((e, i) => (
        <text key={i} x={88 + i * 18} y={20} fontSize="14" className="pt-fall" style={{ animationDelay: `${i * 0.4}s` }}>
          {e}
        </text>
      ))}
    </g>
  )
}

function Bowl() {
  return (
    <g>
      <ellipse cx="120" cy="128" rx="80" ry="10" fill="#e7e5e4" />
      <path d="M50 80 Q120 160 190 80 Z" fill="#fef3c7" stroke="#d97706" strokeWidth="3" />
      <ellipse cx="120" cy="80" rx="70" ry="14" fill="#ea580c" />
      {[95, 112, 130, 146].map((x, i) => (
        <ellipse key={x} cx={x} cy={76 + (i % 2) * 4} rx="5" ry="2.5" fill="#fef9c3" transform={`rotate(${i * 30} ${x} 78)`} />
      ))}
      {[100, 125, 150].map((x, i) => (
        <path
          key={x}
          d={`M${x} 60 q-6 -10 0 -20 q6 -10 0 -20`}
          fill="none"
          stroke="#d6d3d1"
          strokeWidth="3"
          strokeLinecap="round"
          className="pt-steam"
          style={{ animationDelay: `${i * 0.5}s` }}
        />
      ))}
      <text x="22" y="40" fontSize="22" className="pt-sparkle">✨</text>
      <text x="196" y="52" fontSize="18" className="pt-sparkle" style={{ animationDelay: '0.7s' }}>✨</text>
    </g>
  )
}
