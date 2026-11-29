import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue } from '../components/ui.jsx'
import { api } from '../api.js'

export default function MacLookup({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function run() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/mac?mac=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={run} loading={loading} placeholder="44:38:39:FF:EF:57" button="Look up" />
      <ErrorBox error={error} />
      {result && (
        <Card title={result.vendor}>
          <KeyValue data={{ mac: result.mac, oui: result.oui, vendor: result.vendor,
            'locally administered (randomised)': result.locally_administered, multicast: result.multicast }} />
          <p className="mt-3 font-mono text-xs text-zinc-600">// {result.note}</p>
        </Card>
      )}
    </div>
  )
}
