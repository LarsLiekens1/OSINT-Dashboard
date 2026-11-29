import { useEffect, useState } from 'react'
import { useLocation, useSearchParams } from 'react-router-dom'
import { api, postJson } from '../api.js'

// Map the current tool page to the most likely board card type
const ROUTE_TYPE = {
  username: 'username', github: 'username', accounts: 'email', email: 'email', breach: 'email', headers: 'email',
  domain: 'domain', tls: 'domain', ip: 'ip', asn: 'ip', phone: 'phone', discord: 'account', crypto: 'account',
  'reverse-image': 'photo', pfp: 'photo', geo: 'location', wayback: 'link', unshorten: 'link', mac: 'other',
}
const TYPES = ['person', 'username', 'email', 'phone', 'domain', 'ip', 'account', 'photo', 'link', 'note', 'location', 'other']

// A floating "+ board" button available on every page: drop the current finding onto the active case.
export default function AddToBoard() {
  const location = useLocation()
  const [params] = useSearchParams()
  const [open, setOpen] = useState(false)
  const [cases, setCases] = useState([])
  const [caseId, setCaseId] = useState(() => localStorage.getItem('activeCase') || '')
  const [type, setType] = useState('note')
  const [label, setLabel] = useState('')
  const [toast, setToast] = useState('')

  const route = location.pathname.replace('/', '')
  const hidden = route === 'board' || route === 'history'

  // When opening, load cases and pre-fill type + label from the current page/query
  async function openPanel() {
    setType(ROUTE_TYPE[route] || 'note')
    setLabel(params.get('q') || '')
    try {
      const list = await api('/board/cases')
      setCases(list)
      if (!caseId && list[0]) setCaseId(String(list[0].id))
    } catch {
      setCases([])
    }
    setOpen(true)
  }

  function remember(id) {
    setCaseId(id)
    localStorage.setItem('activeCase', id)
  }

  async function add() {
    if (!label.trim()) return
    let id = caseId
    if (!id) {
      const name = prompt('No case yet. Name a new case:', 'My investigation')
      if (!name) return
      id = String((await postJson('/board/cases', { name })).id)
      remember(id)
    }
    await postJson(`/board/cases/${id}/nodes`, { type, label: label.trim(), x: 60 + Math.random() * 200, y: 60 + Math.random() * 160 })
    setOpen(false)
    setToast('Added to board')
    setTimeout(() => setToast(''), 2000)
  }

  useEffect(() => {
    setOpen(false)
  }, [location.pathname])

  if (hidden) return null

  return (
    <>
      {toast && (
        <div className="fixed bottom-6 right-6 z-50 rounded-md border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 font-mono text-xs text-emerald-300">
          {toast}
        </div>
      )}
      {!open ? (
        <button
          onClick={openPanel}
          title="Add the current finding to an investigation board"
          className="fixed bottom-6 right-6 z-40 rounded-full border border-emerald-500/50 bg-zinc-900 px-4 py-2 font-mono text-xs text-emerald-300 shadow-lg hover:bg-emerald-500/10"
        >
          + board
        </button>
      ) : (
        <div className="fixed bottom-6 right-6 z-50 w-72 rounded-lg border border-zinc-700 bg-zinc-900 p-4 shadow-xl">
          <div className="mb-2 font-mono text-xs uppercase tracking-wider text-zinc-400">Add to board</div>
          <select value={caseId} onChange={(e) => remember(e.target.value)} className="mb-2 w-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1.5 font-mono text-xs text-zinc-200">
            <option value="">+ new case...</option>
            {cases.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
          <div className="mb-2 flex gap-2">
            <select value={type} onChange={(e) => setType(e.target.value)} className="rounded border border-zinc-700 bg-zinc-950 px-2 py-1.5 font-mono text-xs text-zinc-200">
              {TYPES.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
            <input value={label} onChange={(e) => setLabel(e.target.value)} placeholder="label" autoFocus className="min-w-0 flex-1 rounded border border-zinc-700 bg-zinc-950 px-2 py-1.5 font-mono text-xs text-zinc-100 outline-none focus:border-emerald-500" />
          </div>
          <div className="flex gap-2">
            <button onClick={add} disabled={!label.trim()} className="flex-1 rounded bg-emerald-500 py-1.5 text-xs font-medium text-zinc-950 hover:bg-emerald-400 disabled:opacity-40">Add</button>
            <button onClick={() => setOpen(false)} className="rounded border border-zinc-700 px-3 py-1.5 text-xs text-zinc-400 hover:text-zinc-100">Cancel</button>
          </div>
        </div>
      )}
    </>
  )
}
