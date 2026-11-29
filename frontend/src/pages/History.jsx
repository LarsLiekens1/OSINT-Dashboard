import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { PageHeader, ErrorBox, Card, Spinner } from '../components/ui.jsx'
import ExportButtons from '../components/ExportButtons.jsx'
import { api } from '../api.js'
import { TOOLS } from '../tools.js'

const toolName = (id) => TOOLS.find((t) => t.id === id)?.name || id
// Tools where the search term can be pre-filled again via ?q=
const REPEATABLE = ['username', 'github', 'domain', 'ip', 'asn', 'email', 'breach', 'accounts', 'discord', 'phone', 'wayback', 'dorks', 'crypto', 'reverse-image', 'tls', 'unshorten', 'mac']

export default function History() {
  const [items, setItems] = useState(null)
  const [tool, setTool] = useState('')
  const [error, setError] = useState('')

  async function load() {
    setError('')
    try {
      setItems(await api(`/history${tool ? `?tool=${tool}` : ''}`))
    } catch (e) {
      setError(e.message)
      setItems([])
    }
  }

  useEffect(() => {
    load()
  }, [tool]) // eslint-disable-line react-hooks/exhaustive-deps

  async function remove(id) {
    await api(`/history/${id}`, { method: 'DELETE' }).catch((e) => setError(e.message))
    load()
  }

  async function clearAll() {
    if (!confirm('Clear the entire history? This cannot be undone.')) return
    await api('/history', { method: 'DELETE' }).catch((e) => setError(e.message))
    load()
  }

  return (
    <div>
      <PageHeader badge="H" title="Search history" desc="All searches are stored locally in SQLite. Passwords never are." />
      <ErrorBox error={error} />
      <Card
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={tool}
              onChange={(e) => setTool(e.target.value)}
              className="rounded border border-zinc-700 bg-zinc-950 px-2 py-1 font-mono text-xs text-zinc-300"
            >
              <option value="">all tools</option>
              {TOOLS.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </select>
            {items?.length > 0 && <ExportButtons data={items} name="history" />}
            <button
              onClick={clearAll}
              disabled={!items?.length}
              className="rounded border border-red-500/40 px-2.5 py-1 font-mono text-xs text-red-300 hover:bg-red-500/10 disabled:opacity-40"
            >
              clear all
            </button>
          </div>
        }
        title={items ? `${items.length} items` : ''}
      >
        {!items ? (
          <Spinner />
        ) : items.length === 0 ? (
          <p className="text-sm text-zinc-500">No searches yet.</p>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-zinc-800 text-left font-mono text-xs text-zinc-500">
                <th className="py-2 pr-4 font-normal">time</th>
                <th className="py-2 pr-4 font-normal">tool</th>
                <th className="py-2 pr-4 font-normal">query</th>
                <th className="py-2 pr-4 font-normal">result</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {items.map((h) => (
                <tr key={h.id} className="border-b border-zinc-800/70 last:border-0">
                  <td className="whitespace-nowrap py-1.5 pr-4 font-mono text-xs text-zinc-500">{h.created_at.replace('T', ' ')}</td>
                  <td className="whitespace-nowrap py-1.5 pr-4 text-zinc-300">{toolName(h.tool)}</td>
                  <td className="break-all py-1.5 pr-4 font-mono text-xs">
                    {REPEATABLE.includes(h.tool) ? (
                      <Link to={`/${h.tool}?q=${encodeURIComponent(h.query)}`} className="text-emerald-400 hover:underline">
                        {h.query}
                      </Link>
                    ) : (
                      <span className="text-zinc-300">{h.query}</span>
                    )}
                  </td>
                  <td className="py-1.5 pr-4 text-xs text-zinc-400">{h.summary}</td>
                  <td className="py-1.5 text-right">
                    <button onClick={() => remove(h.id)} className="font-mono text-xs text-zinc-600 hover:text-red-400" title="Delete">
                      [x]
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  )
}
