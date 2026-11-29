import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Spinner, Pill, Input } from '../components/ui.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

export default function AsnLookup({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState('')

  async function search(q = query) {
    setLoading(true)
    setError('')
    setResult(null)
    setFilter('')
    try {
      setResult(await api(`/asn?query=${encodeURIComponent(q.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  // Click on another match -> look that ASN up
  function pick(asn) {
    setQuery(`AS${asn}`)
    search(`AS${asn}`)
  }

  const prefixes = result ? [...result['prefixes v4'], ...result['prefixes v6']].filter((p) => p.includes(filter.trim())) : []

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={() => search()} loading={loading} placeholder="AS13335, 1.1.1.1 or an organisation name (e.g. cloudflare)" />
      <ErrorBox error={error} />
      {loading && <Spinner text="Querying RIPEstat (big networks can take up to 40 seconds the first time)..." />}

      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <Pill tone="green">{result.asn}</Pill>
              <span className="text-sm text-zinc-200">{result.holder}</span>
              {!result.announced && <Pill tone="amber">not announced</Pill>}
            </div>
            <ExportButtons data={result} csv={prefixes.map((p) => ({ asn: result.asn, prefix: p }))} name={`asn-${result.asn}`} />
          </div>

          <div className="grid gap-4 xl:grid-cols-2">
            <Card title="Overview">
              <KeyValue
                data={{
                  registry: result.registry,
                  ...result.whois,
                  'IPv4 prefixes': result['ipv4 prefixes'],
                  'IPv6 prefixes': result['ipv6 prefixes'],
                  'IPv4 addresses': result['ipv4 addresses'].toLocaleString('en-US'),
                  'upstream providers': result['upstream count'],
                  'downstream customers': result['downstream count'],
                }}
              />
            </Card>
            <Card title="Top upstream providers">
              <p className="mb-2 text-sm text-zinc-500">Networks this ASN buys internet access (transit) from.</p>
              <div className="flex flex-wrap gap-2">
                {result['top upstream'].map((a) => (
                  <button
                    key={a}
                    onClick={() => pick(a.slice(2))}
                    className="rounded border border-zinc-700 px-2 py-1 font-mono text-xs text-emerald-400 hover:border-emerald-500/60"
                  >
                    {a}
                  </button>
                ))}
                {result['top upstream'].length === 0 && (
                  <span className="text-sm text-zinc-600">
                    {result['upstream count'] === null ? 'unknown (RIPEstat did not answer in time, try again)' : 'none'}
                  </span>
                )}
              </div>
            </Card>
          </div>

          <Card title={`IP ranges (${result['ipv4 prefixes']} IPv4 / ${result['ipv6 prefixes']} IPv6)`}>
            <Input value={filter} onChange={(e) => setFilter(e.target.value)} placeholder="filter prefixes..." className="mb-3" />
            <ul className="grid max-h-96 gap-x-6 overflow-y-auto font-mono text-xs sm:grid-cols-2 lg:grid-cols-4">
              {prefixes.map((p) => (
                <li key={p} className="py-0.5">
                  {/* Click an IPv4 range -> open the first address in IP lookup */}
                  {p.includes('.') ? (
                    <Link to={`/ip?q=${p.split('/')[0]}`} className="text-zinc-300 hover:text-emerald-300">
                      {p}
                    </Link>
                  ) : (
                    <span className="text-zinc-400">{p}</span>
                  )}
                </li>
              ))}
            </ul>
            <p className="mt-3 font-mono text-xs text-zinc-600">// max. 500 IPv4 and 200 IPv6 ranges shown</p>
          </Card>

          {result['other matches'].length > 0 && (
            <Card title="Other matching ASNs">
              <ul className="divide-y divide-zinc-800/70 text-sm">
                {result['other matches'].map((m) => (
                  <li key={m.asn} className="flex gap-3 py-1.5">
                    <button onClick={() => pick(m.asn)} className="w-24 text-left font-mono text-xs text-emerald-400 hover:underline">
                      AS{m.asn}
                    </button>
                    <span className="text-zinc-400">{m.name}</span>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </div>
      )}
    </div>
  )
}
