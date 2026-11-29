import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Pill } from '../components/ui.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

// Default country for numbers without a +country code
const REGIONS = ['BE', 'NL', 'FR', 'DE', 'LU', 'GB', 'US', 'ES', 'IT']

export default function PhoneInfo({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [region, setRegion] = useState('BE')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/phone?number=${encodeURIComponent(query.trim())}&region=${region}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="+32 470 12 34 56 or 0470 12 34 56" button="Analyse">
        <select
          value={region}
          onChange={(e) => setRegion(e.target.value)}
          className="rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 font-mono text-sm text-zinc-200"
          title="Default country (for numbers without a +country code)"
        >
          {REGIONS.map((r) => (
            <option key={r}>{r}</option>
          ))}
        </select>
      </SearchForm>
      <ErrorBox error={error} />
      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Pill tone={result.valid ? 'green' : 'red'}>{result.valid ? 'valid number' : 'invalid number'}</Pill>
            <ExportButtons data={result} name="phone" />
          </div>
          <Card title="Number info">
            <KeyValue data={result} />
          </Card>
        </div>
      )}
    </div>
  )
}
