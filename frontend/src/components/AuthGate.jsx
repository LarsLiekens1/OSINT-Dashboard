import { useEffect, useState } from 'react'
import { api, postJson } from '../api.js'

// Shows a login screen only when the backend requires one (DASHBOARD_PASSWORD set).
// Otherwise it renders the app straight away.
export default function AuthGate({ children }) {
  const [state, setState] = useState(null) // null = checking
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function check() {
    try {
      setState(await api('/auth'))
    } catch {
      setState({ required: false, authenticated: true }) // backend down: let the app show its own offline state
    }
  }

  useEffect(() => {
    check()
  }, [])

  async function login(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await postJson('/login', { password })
      await check()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  if (state === null) return null
  if (!state.required || state.authenticated) return children

  return (
    <div className="flex h-full items-center justify-center bg-zinc-950 p-4">
      <form onSubmit={login} className="w-full max-w-sm rounded-lg border border-zinc-800 bg-zinc-900 p-6">
        <div className="mb-1 font-mono text-lg font-bold text-emerald-400">&gt;_ OSINT</div>
        <div className="mb-5 font-mono text-xs tracking-[0.3em] text-zinc-500">DASHBOARD</div>
        <label className="mb-1 block font-mono text-xs text-zinc-500">password</label>
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoFocus
          className="mb-3 w-full rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 font-mono text-sm text-zinc-100 outline-none focus:border-emerald-500"
        />
        {error && <p className="mb-3 font-mono text-xs text-red-300">[x] {error}</p>}
        <button type="submit" disabled={busy || !password} className="w-full rounded-md bg-emerald-500 py-2 text-sm font-medium text-zinc-950 hover:bg-emerald-400 disabled:opacity-50">
          {busy ? 'Checking...' : 'Unlock'}
        </button>
      </form>
    </div>
  )
}
