import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Pill, Input } from '../components/ui.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

export default function TlsInspect({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [filter, setFilter] = useState('')

  async function run() {
    setLoading(true)
    setError('')
    setResult(null)
    setFilter('')
    try {
      setResult(await api(`/tls?domain=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const sans = result?.sans.filter((s) => s.includes(filter.trim().toLowerCase())) || []

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={run} loading={loading} placeholder="example.com" button="Inspect" />
      <ErrorBox error={error} />

      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Pill tone={result.expired ? 'red' : result.days_left < 21 ? 'amber' : 'green'}>
              {result.expired ? 'expired' : `valid, ${result.days_left} days left`}
            </Pill>
            <ExportButtons data={result} csv={result.sans.map((s) => ({ san: s }))} name={`tls-${result.host}`} />
          </div>
          <Card title="Certificate">
            <KeyValue data={{ subject: result.subject, issuer: result.issuer, 'valid from': result.valid_from,
              'valid until': result.valid_until, 'TLS version': result.tls_version, cipher: result.cipher, serial: result.serial }} />
          </Card>
          <Card title={`Covered hostnames (SANs) - ${result.san_count}`}>
            <Input value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="filter hostnames..." className="mb-3" />
            <ul className="grid max-h-80 gap-x-6 overflow-y-auto font-mono text-xs sm:grid-cols-2 lg:grid-cols-3">
              {sans.map((s) => (
                <li key={s} className="truncate py-0.5">
                  <a href={`/domain?q=${s.replace(/^\*\./, '')}`} className="text-zinc-300 hover:text-emerald-300">{s}</a>
                </li>
              ))}
            </ul>
            <p className="mt-3 font-mono text-xs text-zinc-600">// one certificate often covers many domains: each is a lead.</p>
          </Card>
        </div>
      )}
    </div>
  )
}
