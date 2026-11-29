import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { PageHeader, ErrorBox, Button } from '../components/ui.jsx'
import { api, postJson } from '../api.js'
import { exportJson, download } from '../export.js'

// A readable Markdown report of a case: cards grouped by type + the connections between them
function caseReport(data) {
  const { case: c, nodes, edges } = data
  const byType = {}
  nodes.forEach((n) => (byType[n.type] ||= []).push(n))
  const name = (id) => nodes.find((n) => n.id === id)?.label || `#${id}`
  const lines = [
    `# Case report: ${c.name}`,
    '',
    `Generated: ${new Date().toISOString().slice(0, 16).replace('T', ' ')} UTC - OSINT Dashboard`,
    `Cards: ${nodes.length} · Connections: ${edges.length}`,
    '',
    '## Entities',
    '',
  ]
  Object.keys(byType).sort().forEach((type) => {
    lines.push(`### ${type} (${byType[type].length})`, '')
    byType[type].forEach((n) => {
      lines.push(`- **${n.label}**${n.url ? ` — ${n.url}` : ''}`)
      if (n.notes) n.notes.split('\n').forEach((l) => lines.push(`  - ${l}`))
    })
    lines.push('')
  })
  if (edges.length) {
    lines.push('## Connections', '')
    edges.forEach((e) => lines.push(`- ${name(e.source_id)} —${e.label ? ` ${e.label} —` : ''}→ ${name(e.target_id)}`))
    lines.push('')
  }
  return lines.join('\n')
}

// Card types: badge, colour (top bar) and which dashboard tool a card can pivot to.
const TYPES = {
  person: { badge: 'PER', color: '#f87171', tool: null },
  username: { badge: '@', color: '#34d399', tool: 'username' },
  email: { badge: 'MX', color: '#60a5fa', tool: 'email' },
  phone: { badge: '+32', color: '#fbbf24', tool: 'phone' },
  domain: { badge: 'DNS', color: '#a78bfa', tool: 'domain' },
  ip: { badge: 'IP', color: '#22d3ee', tool: 'ip' },
  account: { badge: 'ACC', color: '#2dd4bf', tool: 'accounts' },
  photo: { badge: 'IMG', color: '#f472b6', tool: 'reverse-image' },
  link: { badge: 'URL', color: '#38bdf8', tool: null },
  note: { badge: 'NOTE', color: '#a3a3a3', tool: null },
  location: { badge: 'GEO', color: '#fb923c', tool: null },
  other: { badge: '?', color: '#71717a', tool: null },
}
const TYPE_LIST = Object.keys(TYPES)
const CARD_W = 190
const anchor = (n) => ({ x: n.x + CARD_W / 2, y: n.y + 18 }) // the "pin" at the top of a card

const boardApi = {
  patch: (path, body) => api(path, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) }),
  del: (path) => api(path, { method: 'DELETE' }),
}

export default function Board({ tool }) {
  const [cases, setCases] = useState([])
  const [active, setActive] = useState(null)
  const [data, setData] = useState(null) // {case, nodes, edges}
  const [error, setError] = useState('')
  const [connectFrom, setConnectFrom] = useState(null)
  const [editing, setEditing] = useState(null) // node being edited
  const [saving, setSaving] = useState(false)
  const boardRef = useRef(null)
  const drag = useRef(null)

  const loadCases = useCallback(async () => {
    try {
      const list = await api('/board/cases')
      setCases(list)
      return list
    } catch (e) {
      setError(e.message)
      return []
    }
  }, [])

  const loadCase = useCallback(async (id) => {
    if (!id) return setData(null)
    try {
      setData(await api(`/board/cases/${id}`))
    } catch (e) {
      setError(e.message)
    }
  }, [])

  useEffect(() => {
    loadCases().then((list) => {
      if (list.length) {
        setActive(list[0].id)
      }
    })
  }, [loadCases])

  useEffect(() => {
    loadCase(active)
  }, [active, loadCase])

  const nodes = data?.nodes || []
  const edges = data?.edges || []

  // ---- cases ----
  async function newCase() {
    const name = prompt('New case name:', 'New investigation')
    if (!name) return
    const { id } = await postJson('/board/cases', { name })
    await loadCases()
    setActive(id)
  }
  async function renameCase() {
    const name = prompt('Rename case:', data.case.name)
    if (!name) return
    await boardApi.patch(`/board/cases/${active}`, { name })
    await loadCases()
    loadCase(active)
  }
  async function deleteCase() {
    if (!confirm(`Delete case "${data.case.name}" and everything on it? This cannot be undone.`)) return
    await boardApi.del(`/board/cases/${active}`)
    const list = await loadCases()
    setActive(list[0]?.id || null)
  }

  // ---- nodes ----
  async function addNode(type) {
    // Place near the top-left of what's currently scrolled into view, with a little scatter
    const el = boardRef.current
    const x = (el?.scrollLeft || 0) + 80 + Math.random() * 120
    const y = (el?.scrollTop || 0) + 80 + Math.random() * 80
    const label = type === 'note' ? 'Note...' : 'New ' + type
    const { id } = await postJson(`/board/cases/${active}/nodes`, { type, label, x, y })
    await loadCase(active)
    setEditing({ id, type, label, notes: '', url: '', x, y })
  }
  async function saveNode(patch) {
    setSaving(true)
    await boardApi.patch(`/board/nodes/${editing.id}`, patch).catch((e) => setError(e.message))
    setSaving(false)
    setEditing(null)
    loadCase(active)
  }
  async function deleteNode(id) {
    await boardApi.del(`/board/nodes/${id}`)
    setEditing(null)
    loadCase(active)
  }

  // ---- edges ----
  async function connectTo(targetId) {
    if (connectFrom === targetId) return setConnectFrom(null)
    try {
      await postJson(`/board/cases/${active}/edges`, { source: connectFrom, target: targetId, label: '' })
      loadCase(active)
    } catch (e) {
      setError(e.message)
    }
    setConnectFrom(null)
  }
  async function editEdge(edge) {
    const label = prompt('Label for this connection (e.g. "owns", "same person"):', edge.label || '')
    if (label === null) return
    await boardApi.patch(`/board/edges/${edge.id}?label=${encodeURIComponent(label)}`)
    loadCase(active)
  }
  async function deleteEdge(id) {
    await boardApi.del(`/board/edges/${id}`)
    loadCase(active)
  }

  // ---- dragging ----
  function onNodeMouseDown(e, node) {
    if (e.button !== 0) return
    const rect = boardRef.current.getBoundingClientRect()
    drag.current = {
      id: node.id,
      dx: e.clientX - rect.left + boardRef.current.scrollLeft - node.x,
      dy: e.clientY - rect.top + boardRef.current.scrollTop - node.y,
    }
  }
  useEffect(() => {
    function move(e) {
      if (!drag.current) return
      const rect = boardRef.current.getBoundingClientRect()
      const x = Math.max(0, e.clientX - rect.left + boardRef.current.scrollLeft - drag.current.dx)
      const y = Math.max(0, e.clientY - rect.top + boardRef.current.scrollTop - drag.current.dy)
      setData((d) => ({ ...d, nodes: d.nodes.map((n) => (n.id === drag.current.id ? { ...n, x, y } : n)) }))
    }
    async function up() {
      if (!drag.current) return
      const node = (data?.nodes || []).find((n) => n.id === drag.current.id)
      const id = drag.current.id
      drag.current = null
      if (node) boardApi.patch(`/board/nodes/${id}`, { x: node.x, y: node.y }).catch(() => {})
    }
    window.addEventListener('mousemove', move)
    window.addEventListener('mouseup', up)
    return () => {
      window.removeEventListener('mousemove', move)
      window.removeEventListener('mouseup', up)
    }
  }, [data])

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <ErrorBox error={error} />

      <div className="flex gap-4">
        {/* Case list */}
        <aside className="w-48 shrink-0">
          <Button variant="primary" className="mb-3 w-full !py-1.5 text-xs" onClick={newCase}>
            + New case
          </Button>
          <ul className="space-y-1">
            {cases.map((c) => (
              <li key={c.id}>
                <button
                  onClick={() => setActive(c.id)}
                  className={`w-full rounded px-3 py-2 text-left text-sm ${
                    c.id === active ? 'bg-emerald-500/10 text-emerald-300' : 'text-zinc-400 hover:bg-zinc-800/60'
                  }`}
                >
                  <div className="truncate">{c.name}</div>
                  <div className="font-mono text-[10px] text-zinc-600">{c.nodes} cards</div>
                </button>
              </li>
            ))}
            {cases.length === 0 && <li className="px-3 font-mono text-xs text-zinc-600">no cases yet</li>}
          </ul>
        </aside>

        {/* Board */}
        <div className="min-w-0 flex-1">
          {!active ? (
            <div className="rounded-lg border border-dashed border-zinc-700 p-12 text-center text-sm text-zinc-500">
              Create a case to start your investigation board.
            </div>
          ) : (
            <>
              {/* Toolbar */}
              <div className="mb-3 flex flex-wrap items-center gap-2">
                <span className="font-mono text-sm text-zinc-300">{data?.case.name}</span>
                <button onClick={renameCase} className="font-mono text-xs text-zinc-500 hover:text-zinc-200">[rename]</button>
                <button onClick={deleteCase} className="font-mono text-xs text-red-400/70 hover:text-red-300">[delete]</button>
                <button onClick={() => exportJson(data, `case-${data.case.name}`)} className="font-mono text-xs text-zinc-500 hover:text-zinc-200">[export]</button>
                <button onClick={() => download(caseReport(data), `report-${data.case.name}.md`, 'text/markdown')} className="font-mono text-xs text-emerald-400/80 hover:text-emerald-300">[report]</button>
                <span className="mx-1 text-zinc-700">|</span>
                <span className="font-mono text-[11px] text-zinc-600">add:</span>
                {TYPE_LIST.map((t) => (
                  <button
                    key={t}
                    onClick={() => addNode(t)}
                    className="rounded border border-zinc-700 px-2 py-0.5 font-mono text-[11px] text-zinc-300 hover:border-emerald-500/60"
                    style={{ borderLeftColor: TYPES[t].color, borderLeftWidth: 3 }}
                  >
                    {t}
                  </button>
                ))}
              </div>
              {connectFrom && (
                <div className="mb-2 font-mono text-xs text-amber-300">
                  Connecting... click another card to link, or press the link button again to cancel.
                </div>
              )}

              {/* The corkboard */}
              <div
                ref={boardRef}
                onClick={(e) => {
                  if (e.target === e.currentTarget) setConnectFrom(null)
                }}
                className="relative h-[70vh] overflow-auto rounded-lg border border-zinc-800"
                style={{
                  backgroundColor: '#0c0a09',
                  backgroundImage: 'radial-gradient(#27272a 1px, transparent 1px)',
                  backgroundSize: '24px 24px',
                }}
              >
                <div className="relative" style={{ width: 2600, height: 1700 }}>
                  {/* Connection strings */}
                  <svg className="pointer-events-none absolute inset-0 h-full w-full">
                    {edges.map((edge) => {
                      const a = nodes.find((n) => n.id === edge.source_id)
                      const b = nodes.find((n) => n.id === edge.target_id)
                      if (!a || !b) return null
                      const p1 = anchor(a)
                      const p2 = anchor(b)
                      const mx = (p1.x + p2.x) / 2
                      const my = (p1.y + p2.y) / 2
                      return (
                        <g key={edge.id} className="pointer-events-auto">
                          <line x1={p1.x} y1={p1.y} x2={p2.x} y2={p2.y} stroke="#b45309" strokeWidth="1.5" />
                          <circle cx={p1.x} cy={p1.y} r="3" fill="#f59e0b" />
                          <circle cx={p2.x} cy={p2.y} r="3" fill="#f59e0b" />
                          <text
                            x={mx}
                            y={my - 4}
                            textAnchor="middle"
                            className="cursor-pointer fill-amber-300 font-mono"
                            fontSize="11"
                            onClick={() => editEdge(edge)}
                          >
                            {edge.label || '+ label'}
                          </text>
                          <circle cx={mx} cy={my + 7} r="7" fill="#1c1917" className="cursor-pointer" onClick={() => deleteEdge(edge.id)} />
                          <text x={mx} y={my + 11} textAnchor="middle" fontSize="10" className="pointer-events-none fill-red-400">×</text>
                        </g>
                      )
                    })}
                  </svg>

                  {/* Cards */}
                  {nodes.map((n) => {
                    const t = TYPES[n.type] || TYPES.other
                    const isConnecting = connectFrom === n.id
                    return (
                      <div
                        key={n.id}
                        className={`absolute w-[190px] select-none rounded-md border bg-zinc-900 shadow-lg ${
                          isConnecting ? 'border-amber-400 ring-2 ring-amber-400/40' : 'border-zinc-700'
                        }`}
                        style={{ left: n.x, top: n.y }}
                      >
                        {/* Header = drag handle + pin */}
                        <div
                          onMouseDown={(e) => onNodeMouseDown(e, n)}
                          className="flex cursor-grab items-center gap-2 rounded-t-md px-2 py-1 active:cursor-grabbing"
                          style={{ backgroundColor: t.color + '22', borderBottom: `2px solid ${t.color}` }}
                        >
                          <span className="rounded px-1 font-mono text-[10px]" style={{ color: t.color }}>{t.badge}</span>
                          <span className="flex-1 truncate text-xs font-medium text-zinc-100">{n.label}</span>
                        </div>
                        <div className="p-2">
                          {n.type === 'photo' && n.url && (
                            <img src={n.url} alt="" referrerPolicy="no-referrer" className="mb-2 max-h-28 w-full rounded object-cover" />
                          )}
                          {n.notes && <p className="mb-1 whitespace-pre-wrap break-words text-xs text-zinc-400">{n.notes}</p>}
                          {n.url && (
                            <a href={n.url} target="_blank" rel="noreferrer" className="block truncate font-mono text-[11px] text-emerald-400 hover:underline">
                              {n.url}
                            </a>
                          )}
                          <div className="mt-2 flex items-center gap-2 font-mono text-[11px]">
                            <button onClick={() => setEditing(n)} className="text-zinc-500 hover:text-zinc-200">edit</button>
                            <button
                              onClick={() => (connectFrom ? connectTo(n.id) : setConnectFrom(n.id))}
                              className={isConnecting ? 'text-amber-300' : 'text-zinc-500 hover:text-emerald-300'}
                            >
                              link
                            </button>
                            {t.tool && (
                              <Link to={`/${t.tool}?q=${encodeURIComponent(n.label)}`} className="text-zinc-500 hover:text-emerald-300" title="Open in tool">
                                pivot
                              </Link>
                            )}
                            <button onClick={() => deleteNode(n.id)} className="ml-auto text-zinc-600 hover:text-red-400">del</button>
                          </div>
                        </div>
                      </div>
                    )
                  })}
                </div>
              </div>
              <p className="mt-2 font-mono text-xs text-zinc-600">
                // drag cards by their coloured header. Everything saves automatically to the local database. "pivot" opens the matching tool.
              </p>
            </>
          )}
        </div>
      </div>

      {/* Edit panel */}
      {editing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4" onClick={() => setEditing(null)}>
          <div className="w-full max-w-md rounded-lg border border-zinc-700 bg-zinc-900 p-5" onClick={(e) => e.stopPropagation()}>
            <h3 className="mb-3 font-mono text-sm uppercase tracking-wider text-zinc-400">Edit card</h3>
            <NodeEditor node={editing} saving={saving} onSave={saveNode} onDelete={() => deleteNode(editing.id)} onCancel={() => setEditing(null)} />
          </div>
        </div>
      )}
    </div>
  )
}

function NodeEditor({ node, saving, onSave, onDelete, onCancel }) {
  const [type, setType] = useState(node.type)
  const [label, setLabel] = useState(node.label)
  const [notes, setNotes] = useState(node.notes || '')
  const [url, setUrl] = useState(node.url || '')
  const input = 'w-full rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 font-mono text-sm text-zinc-100 outline-none focus:border-emerald-500'

  return (
    <div className="space-y-3">
      <select value={type} onChange={(e) => setType(e.target.value)} className={input}>
        {TYPE_LIST.map((t) => (
          <option key={t} value={t}>{t}</option>
        ))}
      </select>
      <input className={input} value={label} onChange={(e) => setLabel(e.target.value)} placeholder="label" autoFocus />
      <textarea className={input} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="notes" rows={4} />
      <input className={input} value={url} onChange={(e) => setUrl(e.target.value)} placeholder="url (link, or image for a photo card)" />
      <div className="flex items-center gap-2">
        <Button onClick={() => onSave({ type, label, notes, url })} disabled={saving || !label.trim()}>
          {saving ? 'Saving...' : 'Save'}
        </Button>
        <Button variant="ghost" onClick={onCancel}>Cancel</Button>
        <button onClick={onDelete} className="ml-auto font-mono text-xs text-red-400 hover:text-red-300">delete card</button>
      </div>
    </div>
  )
}
