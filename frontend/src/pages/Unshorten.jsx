import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, Pill } from '../components/ui.jsx'
import { api } from '../api.js'

export default function Unshorten({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function run() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/unshorten?url=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={run} loading={loading} placeholder="https://bit.ly/..." button="Expand" />
      <ErrorBox error={error} />

      {result && (
        <div className="space-y-4">
          <Card title="Final destination">
            <a href={result.final_url} target="_blank" rel="noreferrer" className="break-all font-mono text-sm text-emerald-400 hover:underline">
              {result.final_url}
            </a>
            <p className="mt-1 font-mono text-xs text-zinc-500">{result.hops} redirect(s) → {result.final_host}</p>
          </Card>
          <Card title="Redirect chain">
            <ol className="space-y-2">
              {result.chain.map((hop, i) => (
                <li key={i} className="flex flex-wrap items-center gap-2 border-l-2 border-zinc-800 pl-3">
                  <Pill tone={typeof hop.status === 'number' ? (hop.status < 400 ? 'green' : 'red') : 'amber'}>{hop.status}</Pill>
                  <a href={hop.url} target="_blank" rel="noreferrer" className="break-all font-mono text-xs text-zinc-300 hover:text-emerald-300">{hop.url}</a>
                </li>
              ))}
            </ol>
            <p className="mt-3 font-mono text-xs text-zinc-600">// {result.note}</p>
          </Card>
        </div>
      )}
    </div>
  )
}
