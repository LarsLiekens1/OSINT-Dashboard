// Herbruikbare UI-bouwstenen zodat alle tool-pagina's dezelfde stijl hebben.
import { useSearchParams } from 'react-router-dom'

// Zoekterm uit de URL (?q=...), bv. als je vanuit de geschiedenis komt
export function useInitialQuery() {
  const [params] = useSearchParams()
  return params.get('q') || ''
}

export function PageHeader({ badge, title, desc }) {
  return (
    <header className="mb-6">
      <div className="font-mono text-xs text-emerald-400">[{badge}]</div>
      <h1 className="text-2xl font-semibold text-zinc-100">{title}</h1>
      {desc && <p className="mt-1 text-sm text-zinc-400">{desc}</p>}
    </header>
  )
}

export function Card({ title, children, actions, className = '' }) {
  return (
    <section className={`rounded-lg border border-zinc-800 bg-zinc-900/60 p-5 ${className}`}>
      {(title || actions) && (
        <div className="mb-3 flex items-center justify-between gap-3">
          {title && <h2 className="font-mono text-sm uppercase tracking-wider text-zinc-400">{title}</h2>}
          {actions}
        </div>
      )}
      {children}
    </section>
  )
}

export function Input(props) {
  return (
    <input
      {...props}
      className={`w-full rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 font-mono text-sm text-zinc-100 placeholder-zinc-600 outline-none focus:border-emerald-500 ${props.className || ''}`}
    />
  )
}

export function Button({ children, variant = 'primary', className = '', ...props }) {
  const styles = {
    primary: 'bg-emerald-500 text-zinc-950 hover:bg-emerald-400',
    ghost: 'border border-zinc-700 text-zinc-300 hover:border-zinc-500 hover:text-zinc-100',
    danger: 'border border-red-500/40 text-red-300 hover:bg-red-500/10',
  }
  return (
    <button
      {...props}
      className={`rounded-md px-4 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${styles[variant]} ${className}`}
    >
      {children}
    </button>
  )
}

// Formulier met één invoerveld + knop (gebruikt door de meeste tools)
export function SearchForm({ value, onChange, onSubmit, placeholder, loading, button = 'Zoeken', children }) {
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        if (!loading && value.trim()) onSubmit()
      }}
      className="mb-6 flex flex-wrap gap-3"
    >
      <Input className="min-w-64 flex-1" value={value} onChange={(e) => onChange(e.target.value)} placeholder={placeholder} autoFocus />
      {children}
      <Button type="submit" disabled={loading || !value.trim()}>
        {loading ? 'Bezig...' : button}
      </Button>
    </form>
  )
}

export function ErrorBox({ error }) {
  if (!error) return null
  return (
    <div className="mb-6 rounded-md border border-red-500/40 bg-red-500/10 px-4 py-3 font-mono text-sm text-red-300">
      <span className="font-bold">[x]</span> {error}
    </div>
  )
}

export function Spinner({ text = 'Bezig...' }) {
  return (
    <div className="flex items-center gap-2 font-mono text-sm text-zinc-400">
      <span className="h-3 w-3 animate-spin rounded-full border-2 border-emerald-400 border-t-transparent" />
      {text}
    </div>
  )
}

// Tabel met label/waarde-rijen; objecten en lijsten worden als JSON getoond
export function KeyValue({ data }) {
  const entries = Object.entries(data || {})
  if (!entries.length) return <p className="text-sm text-zinc-500">Geen gegevens.</p>
  return (
    <table className="w-full text-sm">
      <tbody>
        {entries.map(([k, v]) => (
          <tr key={k} className="border-b border-zinc-800/70 last:border-0">
            <td className="w-1/3 py-1.5 pr-4 align-top font-mono text-xs text-zinc-500">{k}</td>
            <td className="break-all py-1.5 font-mono text-xs text-zinc-200">{formatValue(v)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

function formatValue(v) {
  if (v === null || v === undefined || v === '') return <span className="text-zinc-600">-</span>
  if (typeof v === 'boolean') return v ? 'ja' : 'nee'
  if (Array.isArray(v) && v.every((x) => typeof x !== 'object')) return v.length ? v.join(', ') : '-'
  if (typeof v === 'object') return JSON.stringify(v)
  return String(v)
}

// Gekleurd statuslabel (bv. gevonden / niet gevonden / fout)
export function Pill({ tone = 'zinc', children }) {
  const tones = {
    green: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
    red: 'bg-red-500/15 text-red-300 border-red-500/30',
    amber: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
    zinc: 'bg-zinc-800 text-zinc-400 border-zinc-700',
  }
  return <span className={`inline-block rounded border px-2 py-0.5 font-mono text-[11px] ${tones[tone]}`}>{children}</span>
}
