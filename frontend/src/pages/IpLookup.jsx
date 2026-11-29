import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Spinner } from '../components/ui.jsx'
import MapView from '../components/MapView.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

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
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="8.8.8.8, 2606:4700::1111 of example.com" />
      <ErrorBox error={error} />
      {loading && <Spinner />}

      {result && (
        <div className="grid gap-4 xl:grid-cols-2">
          <div className="flex justify-end xl:col-span-2">
            <ExportButtons data={result} name={`ip-${result.ip}`} />
          </div>
          <Card title="Adres">
            <KeyValue data={{ ip: result.ip, versie: result.versie, 'reverse DNS': result.reverse_dns }} />
            {result.opmerking && <p className="mt-3 font-mono text-sm text-amber-300">[!] {result.opmerking}</p>}
          </Card>
          {geo && (
            <Card title={`Geolocatie & netwerk - ${geo.bron}`}>
              <KeyValue data={Object.fromEntries(Object.entries(geo).filter(([k]) => !['bron', 'lat', 'lon'].includes(k)))} />
            </Card>
          )}
          {geo?.lat != null && (
            <Card title="Kaart" className="xl:col-span-2">
              <MapView lat={geo.lat} lon={geo.lon} zoom={10} />
              <p className="mt-2 font-mono text-xs text-zinc-600">// IP-geolocatie is een schatting (vaak de stad of het datacenter van de provider).</p>
            </Card>
          )}
        </div>
      )}
    </div>
  )
}
