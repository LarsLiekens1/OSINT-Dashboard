import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Spinner, Input, Pill } from '../components/ui.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

// Shows the error of one part (e.g. crt.sh down) without blocking the rest
function SectionError({ error }) {
  return <p className="font-mono text-sm text-amber-300">[!] {error}</p>
}

// Website info: title, server, security headers, robots.txt and security.txt
function WebCard({ web }) {
  if (!web) return null
  if (web.error)
    return (
      <Card title="Website" className="xl:col-span-2">
        <SectionError error={web.error} />
      </Card>
    )
  const sec = web['security headers']
  const [have, total] = sec.score.split('/').map(Number)
  const tone = have >= total - 1 ? 'green' : have >= total / 2 ? 'amber' : 'red'
  return (
    <Card title="Website" className="xl:col-span-2" actions={<Pill tone={tone}>security headers {sec.score}</Pill>}>
      <div className="grid gap-6 lg:grid-cols-2">
        <KeyValue
          data={{
            'final url': web['final url'],
            status: web.status,
            https: web.https,
            title: web.title,
            server: web.server,
            'powered by': web['powered by'],
            generator: web.generator,
          }}
        />
        <div className="space-y-1 font-mono text-xs">
          {Object.entries(sec.present).map(([name, value]) => (
            <div key={name} className="break-all">
              <span className="text-emerald-400">[ok]</span> <span className="text-zinc-300">{name}</span>{' '}
              <span className="text-zinc-600">{value.length > 80 ? value.slice(0, 80) + '...' : value}</span>
            </div>
          ))}
          {Object.entries(sec.missing).map(([name, why]) => (
            <div key={name}>
              <span className="text-red-400">[--]</span> <span className="text-zinc-300">{name}</span>{' '}
              <span className="text-zinc-600">- {why}</span>
            </div>
          ))}
        </div>
      </div>
      {['robots.txt', 'security.txt'].map((file) => (
        <div key={file} className="mt-4">
          <div className="mb-1 font-mono text-xs text-zinc-500">{file}</div>
          {web[file] ? (
            <pre className="max-h-48 overflow-auto whitespace-pre-wrap rounded bg-zinc-950 p-2 font-mono text-xs text-zinc-400">{web[file]}</pre>
          ) : (
            <p className="font-mono text-xs text-zinc-600">not found</p>
          )}
        </div>
      ))}
    </Card>
  )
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
      {loading && <Spinner text="Querying WHOIS, DNS and crt.sh (crt.sh can be slow)..." />}

      {result && (
        <div className="grid gap-4 xl:grid-cols-2">
          <div className="flex justify-end xl:col-span-2">
            <ExportButtons data={result} name={`domain-${result.domain}`} />
          </div>
          <Card title={`WHOIS${whois.source ? ` - ${whois.source}` : ''}`}>
            {whois.error ? (
              <SectionError error={whois.error} />
            ) : whois.raw ? (
              <pre className="max-h-96 overflow-auto whitespace-pre-wrap font-mono text-xs text-zinc-300">{whois.raw}</pre>
            ) : (
              <KeyValue data={Object.fromEntries(Object.entries(whois).filter(([k]) => k !== 'source'))} />
            )}
          </Card>

          <Card title="DNS records">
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

          <WebCard web={result.web} />

          <Card title={`Subdomains (crt.sh)${subs.count !== undefined ? ` - ${subs.count}` : ''}`} className="xl:col-span-2">
            {subs.error ? (
              <SectionError error={subs.error} />
            ) : subs.count === 0 ? (
              <p className="text-sm text-zinc-500">No certificates found.</p>
            ) : (
              <>
                <Input value={subFilter} onChange={(e) => setSubFilter(e.target.value)} placeholder="filter subdomains..." className="mb-3" />
                <ul className="grid max-h-96 gap-x-6 overflow-y-auto font-mono text-xs text-zinc-300 sm:grid-cols-2 lg:grid-cols-3">
                  {filtered.map((s) => (
                    <li key={s} className="truncate py-0.5">{s}</li>
                  ))}
                </ul>
                <p className="mt-3 font-mono text-xs text-zinc-600">
                  {filtered.length} shown - based on {subs.certificates} certificates
                </p>
              </>
            )}
          </Card>
        </div>
      )}
    </div>
  )
}
