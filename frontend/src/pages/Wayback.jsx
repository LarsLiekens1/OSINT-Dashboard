import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, Spinner, Pill } from '../components/ui.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

export default function Wayback({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [year, setYear] = useState('alle')

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    setYear('alle')
    try {
      setResult(await api(`/wayback?url=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const snaps = result?.snapshots || []
  const years = [...new Set(snaps.map((s) => s.datum.slice(0, 4)))]
  const shown = year === 'alle' ? snaps : snaps.filter((s) => s.datum.startsWith(year))
  const first = result?.['eerste snapshot']

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="example.com of https://example.com/pagina" />
      <ErrorBox error={error} />
      {loading && <Spinner text="Wayback Machine bevragen (kan even duren)..." />}

      {result && !first && <p className="text-sm text-zinc-500">Geen snapshots gevonden voor {result.url}.</p>}
      {first && (
        <div className="space-y-4">
          <div className="flex justify-end">
            {/* CSV: één rij per snapshot; JSON: alles */}
            <ExportButtons data={result} csv={snaps} name="wayback" />
          </div>
          <Card title="Eerste snapshot ooit">
            <a href={first.archief} target="_blank" rel="noreferrer" className="font-mono text-sm text-emerald-400 hover:underline">
              {first.datum} - {first.origineel}
            </a>
          </Card>
          <Card
            title={`Recente snapshots (${shown.length})`}
            actions={
              <select
                value={year}
                onChange={(e) => setYear(e.target.value)}
                className="rounded border border-zinc-700 bg-zinc-950 px-2 py-1 font-mono text-xs text-zinc-300"
              >
                <option value="alle">alle jaren</option>
                {years.map((y) => (
                  <option key={y}>{y}</option>
                ))}
              </select>
            }
          >
            <ul className="divide-y divide-zinc-800/70">
              {shown.map((s) => (
                <li key={s.archief} className="flex flex-wrap items-center gap-3 py-1.5 text-sm">
                  <span className="w-36 font-mono text-xs text-zinc-400">{s.datum}</span>
                  <Pill tone={s.status === '200' ? 'green' : s.status?.startsWith('3') ? 'amber' : 'zinc'}>{s.status}</Pill>
                  <a href={s.archief} target="_blank" rel="noreferrer" className="flex-1 truncate font-mono text-xs text-emerald-400 hover:underline">
                    {s.origineel}
                  </a>
                </li>
              ))}
            </ul>
            <p className="mt-3 font-mono text-xs text-zinc-600">// max. één snapshot per dag, de 100 meest recente</p>
          </Card>
        </div>
      )}
    </div>
  )
}
