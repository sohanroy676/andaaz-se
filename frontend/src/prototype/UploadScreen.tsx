import { useRef, useState } from 'react'

/** Step 1 of the prototype: pick a video (kept in the browser only) or use the sample. */
export default function UploadScreen({ onStart }: { onStart: (file: File | null) => void }) {
  const input = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [drag, setDrag] = useState(false)
  const [consent, setConsent] = useState(false)

  const pick = (f: File | undefined) => {
    if (f && f.type.startsWith('video/')) setFile(f)
  }

  return (
    <div className="pt-grain flex min-h-[calc(100vh-56px)] items-center justify-center px-4 py-10">
      <div className="w-full max-w-2xl text-center">
        <div className="pt-float mb-4 text-6xl" aria-hidden>
          👵🏽🍲
        </div>
        <h1 className="pt-slide-in text-4xl font-extrabold tracking-tight text-haldi-900 sm:text-5xl">
          Dadi's recipe, <span className="text-orange-600">step by step</span>
        </h1>
        <p className="pt-slide-in mx-auto mt-3 max-w-lg text-lg text-stone-600" style={{ animationDelay: '0.1s' }}>
          Upload a video of someone cooking and talking. We turn every "thoda sa" and "jab tak" into a recipe anyone can
          follow.
        </p>

        <div
          className={`pt-pop mt-8 cursor-pointer rounded-3xl border-2 border-dashed bg-white/80 p-8 shadow-sm transition ${
            drag ? 'scale-[1.02] border-orange-500 bg-orange-50' : 'border-haldi-200 hover:border-orange-400'
          }`}
          style={{ animationDelay: '0.2s' }}
          onClick={() => input.current?.click()}
          onDragOver={(e) => {
            e.preventDefault()
            setDrag(true)
          }}
          onDragLeave={() => setDrag(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDrag(false)
            pick(e.dataTransfer.files[0])
          }}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => e.key === 'Enter' && input.current?.click()}
        >
          <input
            ref={input}
            type="file"
            accept="video/*"
            className="hidden"
            onChange={(e) => pick(e.target.files?.[0])}
          />
          {file ? (
            <div className="pt-pop">
              <div className="text-4xl">🎬</div>
              <p className="mt-2 font-semibold text-stone-800">{file.name}</p>
              <p className="text-sm text-stone-500">{(file.size / 1e6).toFixed(1)} MB · click to change</p>
            </div>
          ) : (
            <>
              <div className="text-4xl">📹</div>
              <p className="mt-2 text-lg font-semibold text-stone-800">Drop your cooking video here</p>
              <p className="text-sm text-stone-500">or click to choose · MP4, MOV · up to 1 GB</p>
            </>
          )}
        </div>

        <label className="mt-5 flex items-center justify-center gap-2 text-sm text-stone-600">
          <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} className="size-4 accent-orange-600" />
          The cook in this video agreed to have it processed.
        </label>

        <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
          <button
            className="btn rounded-full bg-orange-600 px-7 py-3 text-lg text-white shadow-lg shadow-orange-600/30 hover:bg-orange-700 disabled:opacity-40"
            disabled={!file || !consent}
            onClick={() => onStart(file)}
          >
            Make my recipe ✨
          </button>
          <button className="btn-ghost rounded-full px-6 py-3" onClick={() => onStart(null)}>
            Try the sample: Gajar ka halwa 🥕
          </button>
        </div>
        <p className="mt-4 text-xs text-stone-400">Prototype: your video stays in this browser tab. Nothing is uploaded.</p>
      </div>
    </div>
  )
}
