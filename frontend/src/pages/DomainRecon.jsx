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
      {web.favicon && (
        <div className="mt-4 flex flex-wrap items-center gap-3 rounded border border-zinc-800 p-3">
          <img src={web.favicon.url} alt="" referrerPolicy="no-referrer" className="h-8 w-8 rounded bg-zinc-800 object-contain" />
          <div className="font-mono text-xs">
            <div className="text-zinc-500">favicon hash (Shodan murmur3)</div>
            <div className="text-zinc-200">{web.favicon.hash}</div>
          </div>
          <div className="ml-auto flex gap-2">
            {[
              ['Shodan', web.favicon.shodan],
              ['FOFA', web.favicon.fofa],
            ].map(([label, href]) => (
              <a
                key={label}
                href={href}
                target="_blank"
                rel="noreferrer"
                className="rounded border border-zinc-700 px-2 py-1 font-mono text-xs text-zinc-400 hover:border-emerald-500/60 hover:text-emerald-300"
              >
                servers with this icon on {label} -&gt;
              </a>
            ))}
          </div>
          <p className="w-full font-mono text-[11px] text-zinc-600">
            // same favicon = same website software or brand: can reveal test servers or the real server behind a CDN.
          </p>
        </div>
      )}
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

// Was this website/company itself ever breached?
function BreachesCard({ data }) {
  if (!data) return null
  return (
    <Card
      title="Data breaches of this domain (XposedOrNot)"
      className="xl:col-span-2"
      actions={data.count ? <Pill tone="red">{data.count} breach{data.count === 1 ? '' : 'es'}</Pill> : null}
    >
      {data.error ? (
        <SectionError error={data.error} />
      ) : data.count === 0 ? (
        <p className="text-sm text-zinc-500">No known breaches of this domain.</p>
      ) : (
        <ul className="divide-y divide-zinc-800/70">
          {data.breaches.map((b) => (
            <li key={b.name} className="py-2.5">
              <div className="flex flex-wrap items-center gap-3">
                <span className="font-medium text-zinc-100">{b.name}</span>
                <span className="font-mono text-xs text-zinc-500">{b.date}</span>
                {b.records != null && <span className="font-mono text-xs text-zinc-500">{b.records.toLocaleString('en-US')} records</span>}
                {b['password storage'] && <span className="font-mono text-xs text-zinc-500">passwords: {b['password storage']}</span>}
              </div>
              {b.description && <p className="mt-1 text-sm text-zinc-400">{b.description}</p>}
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {b['exposed data'].map((d) => (
                  <span
                    key={d}
                    className={`rounded border px-1.5 py-0.5 text-[11px] ${/password/i.test(d) ? 'border-red-500/30 text-red-300' : 'border-zinc-700 text-zinc-400'}`}
                  >
                    {d}
                  </span>
                ))}
              </div>
            </li>
          ))}
        </ul>
      )}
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
          <BreachesCard data={result.breaches} />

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
