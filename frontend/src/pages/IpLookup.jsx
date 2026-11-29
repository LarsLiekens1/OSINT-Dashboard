import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Spinner, Pill } from '../components/ui.jsx'
import MapView from '../components/MapView.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

// Open ports, detected software and known vulnerabilities (Shodan InternetDB)
function ShodanCard({ data }) {
  const [allCves, setAllCves] = useState(false)
  if (data.error)
    return (
      <Card title="Open ports (Shodan InternetDB)" className="xl:col-span-2">
        <p className="font-mono text-sm text-amber-300">[!] {data.error}</p>
      </Card>
    )
  const risky = data.ports.filter((p) => p.risky).length
  // Newest CVEs first (CVE-2026-... before CVE-2006-...), show 24 unless "show all"
  const cves = [...data.vulns].sort((a, b) => b.localeCompare(a, 'en', { numeric: true }))
  const shownCves = allCves ? cves : cves.slice(0, 24)
  return (
    <Card
      title={`Open ports (Shodan InternetDB) - ${data.ports.length}`}
      className="xl:col-span-2"
      actions={
        <div className="flex gap-2">
          {risky > 0 && <Pill tone="red">{risky} risky</Pill>}
          {data.vulns.length > 0 && <Pill tone="red">{data.vulns.length} possible CVEs</Pill>}
        </div>
      }
    >
      {data.ports.length === 0 ? (
        <p className="text-sm text-zinc-500">{data.note || 'No open ports known.'}</p>
      ) : (
        <div className="mb-4 flex flex-wrap gap-2">
          {data.ports.map((p) => (
            <span
              key={p.port}
              className={`rounded border px-2 py-1 font-mono text-xs ${
                p.risky ? 'border-red-500/40 bg-red-500/10 text-red-300' : 'border-zinc-700 text-zinc-300'
              }`}
              title={p.risky ? 'This service should normally not be reachable from the internet' : ''}
            >
              {p.port} <span className="text-zinc-500">{p.service}</span>
            </span>
          ))}
        </div>
      )}
      {data.vulns.length > 0 && (
        <div className="mb-3">
          <div className="mb-1 font-mono text-xs text-zinc-500">
            possible vulnerabilities (CVE) - derived from the detected software versions, not confirmed
          </div>
          <div className="flex flex-wrap gap-1.5">
            {shownCves.map((v) => (
              <a
                key={v}
                href={`https://nvd.nist.gov/vuln/detail/${v}`}
                target="_blank"
                rel="noreferrer"
                className="rounded border border-red-500/30 px-1.5 py-0.5 font-mono text-[11px] text-red-300 hover:bg-red-500/10"
              >
                {v}
              </a>
            ))}
            {cves.length > 24 && (
              <button
                type="button"
                onClick={() => setAllCves(!allCves)}
                className="rounded border border-zinc-700 px-1.5 py-0.5 font-mono text-[11px] text-zinc-400 hover:text-zinc-100"
              >
                {allCves ? 'show less' : `show all ${cves.length}`}
              </button>
            )}
          </div>
        </div>
      )}
      <KeyValue data={{ software: data.cpes, hostnames: data.hostnames, tags: data.tags }} />
      <p className="mt-3 font-mono text-xs text-zinc-600">
        // data from Shodan's continuous internet scans; this tool never scans anything itself.
      </p>
    </Card>
  )
}

export default function IpLookup({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/ip?ip=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const geo = result?.geo
  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="8.8.8.8, 2606:4700::1111 or example.com" />
      <ErrorBox error={error} />
      {loading && <Spinner />}

      {result && (
        <div className="grid gap-4 xl:grid-cols-2">
          <div className="flex justify-end xl:col-span-2">
            <ExportButtons data={result} name={`ip-${result.ip}`} />
          </div>
          <Card title="Address">
            <KeyValue data={{ ip: result.ip, version: result.version, 'reverse DNS': result.reverse_dns }} />
            {result.note && <p className="mt-3 font-mono text-sm text-amber-300">[!] {result.note}</p>}
          </Card>
          {geo && (
            <Card title={`Geolocation & network - ${geo.source}`}>
              <KeyValue data={Object.fromEntries(Object.entries(geo).filter(([k]) => !['source', 'lat', 'lon'].includes(k)))} />
            </Card>
          )}
          {result.shodan && <ShodanCard data={result.shodan} />}
          {geo?.lat != null && (
            <Card title="Map" className="xl:col-span-2">
              <MapView lat={geo.lat} lon={geo.lon} zoom={10} />
              <p className="mt-2 font-mono text-xs text-zinc-600">// IP geolocation is an estimate (often the city or data centre of the provider).</p>
            </Card>
          )}
        </div>
      )}
    </div>
  )
}
