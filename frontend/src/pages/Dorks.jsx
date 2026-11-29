import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, Pill } from '../components/ui.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

const KINDS = ['auto', 'domain', 'email', 'name', 'phone']

export default function Dorks({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [kind, setKind] = useState('auto')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState('')

  async function generate() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/dorks?target=${encodeURIComponent(query.trim())}&kind=${kind}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  // Copy a query to the clipboard, with a short "copied" confirmation
  async function copy(text) {
    await navigator.clipboard.writeText(text)
    setCopied(text)
    setTimeout(() => setCopied(''), 1500)
  }

  // Group the dorks per category (Discovery, Files, Leaks...)
  const groups = {}
  result?.dorks.forEach((d) => (groups[d.group] ||= []).push(d))

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={generate} loading={loading} placeholder="example.com, name@example.com, john doe or +32 470 12 34 56" button="Generate">
        <select
          value={kind}
          onChange={(e) => setKind(e.target.value)}
          className="rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 font-mono text-sm text-zinc-200"
          title="Type of target (auto = detect)"
        >
          {KINDS.map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
      </SearchForm>
      <ErrorBox error={error} />

      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2">
              <Pill tone="green">{result.kind}</Pill>
              <span className="font-mono text-xs text-zinc-500">
                {result.count} dorks for {result.target}
              </span>
            </div>
            <ExportButtons data={result} csv={result.dorks.map(({ links, ...d }) => ({ ...d, google: links.google }))} name="dorks" />
          </div>

          {Object.entries(groups).map(([group, items]) => (
            <Card key={group} title={group}>
              <ul className="divide-y divide-zinc-800/70">
                {items.map((d) => (
                  <li key={d.query} className="py-2.5">
                    <div className="mb-1 text-sm text-zinc-300">{d.title}</div>
                    <div className="flex flex-wrap items-center gap-2">
                      <code className="flex-1 break-all rounded bg-zinc-950 px-2 py-1 font-mono text-xs text-emerald-300">{d.query}</code>
                      <button
                        onClick={() => copy(d.query)}
                        className="rounded border border-zinc-700 px-2 py-1 font-mono text-[11px] text-zinc-400 hover:text-zinc-100"
                      >
                        {copied === d.query ? 'copied' : 'copy'}
                      </button>
                      {Object.entries(d.links).map(([engine, url]) => (
                        <a
                          key={engine}
                          href={url}
                          target="_blank"
                          rel="noreferrer"
                          className="rounded border border-zinc-700 px-2 py-1 font-mono text-[11px] text-zinc-400 hover:border-emerald-500/60 hover:text-emerald-300"
                        >
                          {engine}
                        </a>
                      ))}
                    </div>
                  </li>
                ))}
              </ul>
            </Card>
          ))}
          <p className="font-mono text-xs text-zinc-600">
            // nothing is searched automatically: you decide which links to open. Search engines may show a captcha if you open many at once.
          </p>
        </div>
      )}
    </div>
  )
}
