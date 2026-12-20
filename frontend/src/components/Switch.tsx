/** An on/off switch with its label. */
export default function Switch({ label, on, onChange }: { label: string; on: boolean; onChange: (on: boolean) => void }) {
  return (
    <label className="flex cursor-pointer items-center gap-2 text-sm font-medium text-stone-700">
      <input type="checkbox" role="switch" checked={on} onChange={(e) => onChange(e.target.checked)} className="peer sr-only" />
      <span className="h-5 w-9 rounded-full bg-stone-300 p-0.5 transition peer-checked:bg-orange-600 peer-focus-visible:ring-2 peer-focus-visible:ring-orange-400">
        <span className={`block size-4 rounded-full bg-white transition ${on ? 'translate-x-4' : ''}`} />
      </span>
      {label}
    </label>
  )
}
