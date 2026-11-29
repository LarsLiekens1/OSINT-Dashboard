import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Spinner, Pill } from '../components/ui.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

export default function EmailCheck({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/email?email=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  // Verdict colour: red = disposable, amber = can't receive mail, green = ok
  const tone = !result ? 'zinc' : result.disposable ? 'red' : !result['can receive mail'] ? 'amber' : 'green'

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="name@example.com" button="Check" />
      <ErrorBox error={error} />
      {loading && <Spinner />}
      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Pill tone={tone}>{result.verdict}</Pill>
            <ExportButtons data={result} name="email" />
          </div>
          <Card title="Result">
            <KeyValue data={Object.fromEntries(Object.entries(result).filter(([k]) => k !== 'verdict'))} />
          </Card>
          <p className="font-mono text-xs text-zinc-600">
            // no email is sent: we only look at the format and the DNS of the domain.
          </p>
        </div>
      )}
    </div>
  )
}
