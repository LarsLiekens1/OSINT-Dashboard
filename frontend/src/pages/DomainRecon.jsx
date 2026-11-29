import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Spinner, Input } from '../components/ui.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

// Toont een foutmelding van één onderdeel (bv. crt.sh down) zonder de rest te blokkeren
function SectionError({ error }) {
  return <p className="font-mono text-sm text-amber-300">[!] {error}</p>
}

export default function DomainRecon({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [subFilter, setSubFilter] = useState('')

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    setSubFilter('')
    try {
      setResult(await api(`/domain?domain=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const whois = result?.whois
  const subs = result?.subdomains
  const filtered = subs?.subdomains?.filter((s) => s.includes(subFilter.toLowerCase())) || []

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="example.com" />
      <ErrorBox error={error} />
      {loading && <Spinner text="WHOIS, DNS en crt.sh bevragen (crt.sh kan traag zijn)..." />}

      {result && (
        <div className="grid gap-4 xl:grid-cols-2">
          <div className="flex justify-end xl:col-span-2">
            <ExportButtons data={result} name={`domain-${result.domain}`} />
          </div>
          <Card title={`WHOIS${whois.bron ? ` - ${whois.bron}` : ''}`}>
            {whois.error ? (
              <SectionError error={whois.error} />
            ) : whois.raw ? (
              <pre className="max-h-96 overflow-auto whitespace-pre-wrap font-mono text-xs text-zinc-300">{whois.raw}</pre>
            ) : (
              <KeyValue data={Object.fromEntries(Object.entries(whois).filter(([k]) => k !== 'bron'))} />
            )}
          </Card>

          <Card title="DNS-records">
            {result.dns.error ? (
              <SectionError error={result.dns.error} />
            ) : (
              <table className="w-full text-sm">
                <tbody>
                  {Object.entries(result.dns).map(([type, values]) => (
                    <tr key={type} className="border-b border-zinc-800/70 last:border-0">
                      <td className="w-20 py-1.5 align-top font-mono text-xs text-emerald-400">{type}</td>
                      <td className="py-1.5 font-mono text-xs text-zinc-200">
                        {values.length ? values.map((v) => <div key={v} className="break-all">{v}</div>) : <span className="text-zinc-600">-</span>}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>

          <Card title={`Subdomeinen (crt.sh)${subs.count !== undefined ? ` - ${subs.count}` : ''}`} className="xl:col-span-2">
            {subs.error ? (
              <SectionError error={subs.error} />
            ) : subs.count === 0 ? (
              <p className="text-sm text-zinc-500">Geen certificaten gevonden.</p>
            ) : (
              <>
                <Input value={subFilter} onChange={(e) => setSubFilter(e.target.value)} placeholder="filter subdomeinen..." className="mb-3" />
                <ul className="grid max-h-96 gap-x-6 overflow-y-auto font-mono text-xs text-zinc-300 sm:grid-cols-2 lg:grid-cols-3">
                  {filtered.map((s) => (
                    <li key={s} className="truncate py-0.5">{s}</li>
                  ))}
                </ul>
                <p className="mt-3 font-mono text-xs text-zinc-600">
                  {filtered.length} getoond - gebaseerd op {subs.certificates} certificaten
                </p>
              </>
            )}
          </Card>
        </div>
      )}
    </div>
  )
}
