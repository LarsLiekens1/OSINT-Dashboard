import { useState } from 'react'
import { PageHeader, ErrorBox, Card, KeyValue, Button, Input } from '../components/ui.jsx'
import MapView from '../components/MapView.jsx'
import { api } from '../api.js'

export default function GeoHelper({ tool }) {
  const [coords, setCoords] = useState('')
  const [date, setDate] = useState(new Date().toISOString().slice(0, 10))
  const [time, setTime] = useState('12:00')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function run(e) {
    e.preventDefault()
    const m = coords.trim().match(/^(-?\d+(?:\.\d+)?)[,\s]+(-?\d+(?:\.\d+)?)$/)
    if (!m) return setError('Enter coordinates as "lat, lon", e.g. 50.8798, 4.7005.')
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/geo?lat=${m[1]}&lon=${m[2]}&date=${date}&time=${time}`))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <form onSubmit={run} className="mb-6 flex flex-wrap gap-3">
        <Input value={coords} onChange={(e) => setCoords(e.target.value)} placeholder="latitude, longitude (e.g. 50.8798, 4.7005)" className="min-w-64 flex-1" />
        <input type="date" value={date} onChange={(e) => setDate(e.target.value)} className="rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 font-mono text-sm text-zinc-200" />
        <input type="time" value={time} onChange={(e) => setTime(e.target.value)} className="rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 font-mono text-sm text-zinc-200" title="UTC" />
        <Button type="submit" disabled={loading}>{loading ? '...' : 'Check'}</Button>
      </form>
      <ErrorBox error={error} />

      {result && (
        <div className="space-y-4">
          <div className="grid gap-4 xl:grid-cols-2">
            <Card title="Sun">
              <KeyValue data={result.sun_events} />
              <div className="mt-3 border-t border-zinc-800 pt-3">
                <div className="mb-1 font-mono text-xs text-zinc-500">at {result['time (UTC)']} UTC:</div>
                <KeyValue data={result.sun_at_time} />
              </div>
            </Card>
            <Card title="Weather on that day">
              {result.weather.error ? (
                <p className="font-mono text-sm text-amber-300">[!] {result.weather.error}</p>
              ) : (
                <KeyValue data={result.weather} />
              )}
              <div className="mt-3 flex flex-wrap gap-2">
                {Object.entries(result.links).map(([name, url]) => (
                  <a key={name} href={url} target="_blank" rel="noreferrer" className="rounded border border-zinc-700 px-2 py-1 font-mono text-xs text-zinc-400 hover:border-emerald-500/60 hover:text-emerald-300">{name}</a>
                ))}
              </div>
            </Card>
          </div>
          <Card title="Location">
            <MapView lat={result.lat} lon={result.lon} zoom={13} />
          </Card>
          <p className="font-mono text-xs text-zinc-600">// verify a photo: do the shadows match the sun's position, and was the weather as shown? Times are UTC.</p>
        </div>
      )}

      {!result && !loading && (
        <Card title="What is this for?">
          <p className="text-sm text-zinc-400">
            Photo geolocation verification. Once you think you know where and when a photo was taken, this checks the
            sun's position (for shadow direction and length) and the historical weather for that day, so you can confirm
            or disprove it. Tip: read the GPS and date straight from the Metadata extractor.
          </p>
        </Card>
      )}
    </div>
  )
}
