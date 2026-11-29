import { useEffect, useRef, useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, Pill, Button, Input } from '../components/ui.jsx'
import ExportButtons from '../components/ExportButtons.jsx'
import { api } from '../api.js'
import { download } from '../export.js'

// Markdown report of a search: found profiles per category + what could not be checked
function buildReport(username, results, total) {
  const found = results.filter((r) => r.status === 'found').sort((a, b) => a.site.localeCompare(b.site))
  const errors = results.filter((r) => r.status === 'error')
  const byCategory = {}
  found.forEach((r) => (byCategory[r.category] ||= []).push(r))
  const lines = [
    `# Username report: ${username}`,
    '',
    `Generated: ${new Date().toISOString().slice(0, 16).replace('T', ' ')} UTC - OSINT Dashboard`,
    '',
    `- Sites checked: ${results.length} of ${total}`,
    `- Found: **${found.length}**`,
    `- Not found: ${results.filter((r) => r.status === 'not_found').length}`,
    `- Could not be checked: ${errors.length}`,
    '',
    '## Found profiles',
    '',
  ]
  Object.keys(byCategory)
    .sort()
    .forEach((cat) => {
      lines.push(`### ${cat} (${byCategory[cat].length})`, '')
      byCategory[cat].forEach((r) => lines.push(`- [${r.site}](${r.url})`))
      lines.push('')
    })
  if (errors.length) {
    lines.push('## Could not be checked', '')
    errors.forEach((r) => lines.push(`- ${r.site}: ${r.detail}`))
    lines.push('')
  }
  lines.push(
    '> "Found" only means a profile with this name exists on that site. It does not prove it is the same person:',
    '> verify manually (profile photo, bio, links, writing style, activity times).',
  )
  return lines.join('\n')
}

// Same rule as the backend: instant feedback without a request
const USERNAME_RE = /^[A-Za-z0-9._-]{1,30}$/

const STATUS = {
  found: { label: 'found', tone: 'green' },
  not_found: { label: 'not found', tone: 'zinc' },
  error: { label: 'error', tone: 'amber' },
}

export default function UsernameSearch({ tool }) {
  const [username, setUsername] = useState(useInitialQuery())
  const [results, setResults] = useState([])
  const [total, setTotal] = useState(0)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')
  const [filter, setFilter] = useState('all')
  const [category, setCategory] = useState('all')
  const [siteFilter, setSiteFilter] = useState('')
  const [fullName, setFullName] = useState('')
  const [variants, setVariants] = useState([])
  const [variantError, setVariantError] = useState('')
  const [searched, setSearched] = useState('') // the username the current results belong to
  const sourceRef = useRef(null)

  // Close the stream cleanly when leaving the page
  useEffect(() => () => sourceRef.current?.close(), [])

  function stop() {
    sourceRef.current?.close()
    setRunning(false)
  }

  // Name -> username variants (e.g. "Jan Peeters" -> janpeeters, j.peeters, ...)
  async function generateVariants() {
    setVariantError('')
    try {
      setVariants((await api(`/username/permutations?name=${encodeURIComponent(fullName.trim())}`)).variants)
    } catch (e) {
      setVariantError(e.message)
    }
  }

  // Click a variant -> put it in the search field and start searching
  function searchVariant(v) {
    setUsername(v)
    start(v)
  }

  function start(value = username) {
    const name = value.trim()
    if (!USERNAME_RE.test(name)) {
      setError('Invalid username: 1-30 characters, only letters, digits, dot, _ and -.')
      return
    }
    stop()
    setResults([])
    setTotal(0)
    setError('')
    setSearched(name)
    setRunning(true)

    // EventSource = the browser side of Server-Sent Events: every message arrives live
    const source = new EventSource(`/api/username/stream?username=${encodeURIComponent(name)}`)
    sourceRef.current = source
    source.onmessage = (e) => {
      const msg = JSON.parse(e.data)
      if (msg.type === 'start') setTotal(msg.total)
      if (msg.type === 'result') setResults((r) => [...r, msg])
      if (msg.type === 'done') stop()
      if (msg.type === 'error') {
        stop()
        setError(msg.message) // e.g. rate limit
      }
    }
    source.onerror = () => {
      stop()
      setError('Lost connection to the backend. Is the server running?')
    }
  }

  // Category + site-name filters apply first, the status tabs count what's left
  const needle = siteFilter.trim().toLowerCase()
  const inScope = results.filter(
    (r) => (category === 'all' || r.category === category) && (!needle || r.site.toLowerCase().includes(needle)),
  )
  const counts = { all: inScope.length, found: 0, not_found: 0, error: 0 }
  inScope.forEach((r) => counts[r.status]++)

  // Categories with "found / total" for the dropdown
  const categories = [...new Set(results.map((r) => r.category))].sort().map((c) => {
    const inCat = results.filter((r) => r.category === c)
    return { id: c, found: inCat.filter((r) => r.status === 'found').length, total: inCat.length }
  })

  // Found profiles on top, then alphabetical
  const order = { found: 0, error: 1, not_found: 2 }
  const shown = inScope
    .filter((r) => filter === 'all' || r.status === filter)
    .sort((a, b) => order[a.status] - order[b.status] || a.site.localeCompare(b.site))

  const progress = total ? Math.round((results.length / total) * 100) : 0

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={username} onChange={setUsername} onSubmit={start} loading={running} placeholder="username, e.g. torvalds">
        {running && (
          <Button type="button" variant="ghost" onClick={stop}>
            Stop
          </Button>
        )}
      </SearchForm>
      <ErrorBox error={error} />

      {/* Only know a real name? Generate the usernames that person is likely to use */}
      <Card title="Only know a name? Generate username variants" className="mb-6">
        <form
          onSubmit={(e) => {
            e.preventDefault()
            if (fullName.trim()) generateVariants()
          }}
          className="flex flex-wrap gap-3"
        >
          <Input value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="full name, e.g. Jan Peeters" className="min-w-64 flex-1" />
          <Button type="submit" variant="ghost" disabled={!fullName.trim()}>
            Generate
          </Button>
        </form>
        {variantError && <p className="mt-2 font-mono text-xs text-red-300">[x] {variantError}</p>}
        {variants.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-2">
            {variants.map((v) => (
              <button
                key={v}
                type="button"
                disabled={running}
                onClick={() => searchVariant(v)}
                className={`rounded border px-2 py-1 font-mono text-xs disabled:opacity-40 ${
                  v === searched ? 'border-emerald-500 text-emerald-300' : 'border-zinc-700 text-zinc-300 hover:border-emerald-500/60'
                }`}
              >
                {v}
              </button>
            ))}
          </div>
        )}
        <p className="mt-3 font-mono text-xs text-zinc-600">
          // click a variant to search it. Max 5 searches per minute, so pick the most likely ones first.
        </p>
      </Card>

      {(running || results.length > 0) && (
        <Card>
          {/* Progress bar */}
          <div className="mb-4">
            <div className="mb-1 flex justify-between font-mono text-xs text-zinc-500">
              <span>{running ? 'searching...' : 'done'}</span>
              <span>
                {results.length}/{total} sites
              </span>
            </div>
            <div className="h-1.5 overflow-hidden rounded bg-zinc-800">
              <div className="h-full bg-emerald-500 transition-all" style={{ width: `${progress}%` }} />
            </div>
          </div>

          {/* Category + site filters */}
          <div className="mb-3 flex flex-wrap gap-2">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="rounded-md border border-zinc-700 bg-zinc-950 px-2 py-1.5 font-mono text-xs text-zinc-300"
            >
              <option value="all">all categories</option>
              {categories.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.id} ({c.found}/{c.total} found)
                </option>
              ))}
            </select>
            <input
              value={siteFilter}
              onChange={(e) => setSiteFilter(e.target.value)}
              placeholder="filter sites..."
              className="min-w-48 flex-1 rounded-md border border-zinc-700 bg-zinc-950 px-3 py-1.5 font-mono text-xs text-zinc-200 placeholder-zinc-600 outline-none focus:border-emerald-500"
            />
          </div>

          {/* Filter tabs with counts + export */}
          <div className="mb-4 flex flex-wrap items-center gap-2">
            {!running && results.length > 0 && (
              <div className="order-last ml-auto flex gap-2">
                <button
                  type="button"
                  onClick={() => download(buildReport(searched, results, total), `report-${searched}.md`, 'text/markdown')}
                  className="rounded border border-emerald-500/50 px-2.5 py-1 font-mono text-xs text-emerald-300 hover:bg-emerald-500/10"
                >
                  report .md
                </button>
                <ExportButtons data={results} name={`username-${searched}`} />
              </div>
            )}
            {[
              ['all', 'all'],
              ['found', 'found'],
              ['not_found', 'not found'],
              ['error', 'error'],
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
        // note: "found" means a profile with that name exists, not that it belongs to the same person.
      </p>
    </div>
  )
}
