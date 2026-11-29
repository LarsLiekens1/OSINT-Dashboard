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

  // Kleur van de conclusie: rood = wegwerp, oranje = kan geen mail ontvangen, groen = ok
  const tone = !result ? 'zinc' : result.wegwerpdomein ? 'red' : !result['kan mail ontvangen'] ? 'amber' : 'green'

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="naam@example.com" button="Check" />
      <ErrorBox error={error} />
      {loading && <Spinner />}
      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Pill tone={tone}>{result.conclusie}</Pill>
            <ExportButtons data={result} name="email" />
          </div>
          <Card title="Resultaat">
            <KeyValue data={Object.fromEntries(Object.entries(result).filter(([k]) => k !== 'conclusie'))} />
          </Card>
          <p className="font-mono text-xs text-zinc-600">
            // er wordt geen mail verstuurd: we kijken alleen naar het formaat en de DNS van het domein.
          </p>
        </div>
      )}
    </div>
  )
}
