import { useEffect, useRef, useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, Pill, Button } from '../components/ui.jsx'
import ExportButtons from '../components/ExportButtons.jsx'

// Zelfde regel als de backend: zo krijg je meteen feedback zonder request
const USERNAME_RE = /^[A-Za-z0-9._-]{1,30}$/

const STATUS = {
  found: { label: 'gevonden', tone: 'green' },
  not_found: { label: 'niet gevonden', tone: 'zinc' },
  error: { label: 'fout', tone: 'amber' },
}

export default function UsernameSearch({ tool }) {
  const [username, setUsername] = useState(useInitialQuery())
  const [results, setResults] = useState([])
  const [total, setTotal] = useState(0)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState('all')
  const sourceRef = useRef(null)

  // Bij het verlaten van de pagina de stream netjes sluiten
  useEffect(() => () => sourceRef.current?.close(), [])

  function stop() {
    sourceRef.current?.close()
    setRunning(false)
  }

  function start() {
    const name = username.trim()
    if (!USERNAME_RE.test(name)) {
      setError('Ongeldige gebruikersnaam: 1-30 tekens, alleen letters, cijfers, punt, _ en -.')
      return
    }
    stop()
    setResults([])
    setTotal(0)
    setError('')
    setRunning(true)

    // EventSource = de browser-kant van Server-Sent Events: elk bericht komt live binnen
    const source = new EventSource(`/api/username/stream?username=${encodeURIComponent(name)}`)
    sourceRef.current = source
    source.onmessage = (e) => {
      const msg = JSON.parse(e.data)
      if (msg.type === 'start') setTotal(msg.total)
      if (msg.type === 'result') setResults((r) => [...r, msg])
      if (msg.type === 'done') stop()
      if (msg.type === 'error') {
        stop()
        setError(msg.message) // bv. rate limit
      }
    }
    source.onerror = () => {
      stop()
      setError('Verbinding met de backend verbroken. Draait de server?')
    }
  }

  const counts = { all: results.length, found: 0, not_found: 0, error: 0 }
  results.forEach((r) => counts[r.status]++)

  // Gevonden profielen bovenaan, daarna alfabetisch
  const order = { found: 0, error: 1, not_found: 2 }
  const shown = results
    .filter((r) => filter === 'all' || r.status === filter)
    .sort((a, b) => order[a.status] - order[b.status] || a.site.localeCompare(b.site))

  const progress = total ? Math.round((results.length / total) * 100) : 0

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={username} onChange={setUsername} onSubmit={start} loading={running} placeholder="gebruikersnaam, bv. torvalds">
        {running && (
          <Button type="button" variant="ghost" onClick={stop}>
            Stop
          </Button>
        )}
      </SearchForm>
      <ErrorBox error={error} />

      {(running || results.length > 0) && (
        <Card>
          {/* Voortgangsbalk */}
          <div className="mb-4">
            <div className="mb-1 flex justify-between font-mono text-xs text-zinc-500">
              <span>{running ? 'zoeken...' : 'klaar'}</span>
              <span>
                {results.length}/{total} sites
              </span>
            </div>
            <div className="h-1.5 overflow-hidden rounded bg-zinc-800">
              <div className="h-full bg-emerald-500 transition-all" style={{ width: `${progress}%` }} />
            </div>
          </div>

          {/* Filter-tabs met aantallen + export */}
          <div className="mb-4 flex flex-wrap items-center gap-2">
            {!running && results.length > 0 && (
              <div className="order-last ml-auto">
                <ExportButtons data={results} name={`username-${username.trim()}`} />
              </div>
            )}
            {[
              ['all', 'alles'],
              ['found', 'gevonden'],
              ['not_found', 'niet gevonden'],
              ['error', 'fout'],
            ].map(([key, label]) => (
              <button
                key={key}
                onClick={() => setFilter(key)}
                className={`rounded px-3 py-1 font-mono text-xs ${
                  filter === key ? 'bg-emerald-500/15 text-emerald-300' : 'text-zinc-500 hover:text-zinc-300'
                }`}
              >
                {label} ({counts[key]})
              </button>
            ))}
          </div>

          <ul className="divide-y divide-zinc-800/70">
            {shown.map((r) => (
              <li key={r.site} className="flex flex-wrap items-center gap-3 py-2 text-sm">
                <span className="w-28">
                  <Pill tone={STATUS[r.status].tone}>{STATUS[r.status].label}</Pill>
                </span>
                <span className="w-52 font-medium text-zinc-200">{r.site}</span>
                <span className="w-16 font-mono text-xs text-zinc-600">{r.category}</span>
                {r.status === 'found' ? (
                  <a href={r.url} target="_blank" rel="noreferrer" className="flex-1 truncate font-mono text-xs text-emerald-400 hover:underline">
                    {r.url}
                  </a>
                ) : (
                  <span className="flex-1 font-mono text-xs text-zinc-600">{r.detail}</span>
                )}
              </li>
            ))}
          </ul>
        </Card>
      )}
      <p className="mt-4 font-mono text-xs text-zinc-600">
        // let op: "gevonden" betekent dat er een profiel met die naam bestaat, niet dat het dezelfde persoon is.
      </p>
    </div>
  )
}
