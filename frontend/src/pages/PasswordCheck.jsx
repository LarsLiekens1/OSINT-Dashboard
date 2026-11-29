import { useState } from 'react'
import { PageHeader, ErrorBox, Card, KeyValue, Button, Input } from '../components/ui.jsx'
import { postJson } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

export default function PasswordCheck({ tool }) {
  const [password, setPassword] = useState('')
  const [show, setShow] = useState(false)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function check(e) {
    e.preventDefault()
    if (!password) return
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await postJson('/password', { password }))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <form onSubmit={check} className="mb-6 flex flex-wrap gap-3">
        <Input
          type={show ? 'text' : 'password'}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          placeholder="password"
          autoComplete="off"
          className="min-w-64 flex-1"
        />
        <Button type="button" variant="ghost" onClick={() => setShow(!show)}>
          {show ? 'Hide' : 'Show'}
        </Button>
        <Button type="submit" disabled={loading || !password}>
          {loading ? 'Working...' : 'Check'}
        </Button>
      </form>
      <ErrorBox error={error} />

      {result && (
        <div className="mb-6 space-y-4">
          <div
            className={`rounded-md border px-4 py-3 font-mono text-sm ${
              result.breached ? 'border-red-500/40 bg-red-500/10 text-red-300' : 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
            }`}
          >
            {result.breached
              ? `[x] This password appeared ${result['times seen'].toLocaleString('en-US')} times in data breaches. Don't use it!`
              : "[ok] Not found in known data breaches (which doesn't mean it's strong)."}
          </div>
          <Card title="Technical details" actions={<ExportButtons data={result} name="password-check" />}>
            <KeyValue data={result} />
          </Card>
        </div>
      )}

      {/* Explanation of k-anonymity */}
      <Card title="Why is this safe? (k-anonymity)">
        <ol className="list-decimal space-y-1 pl-5 text-sm text-zinc-400">
          <li>The password is hashed with SHA-1 (40 characters).</li>
          <li>
            Only the <span className="text-emerald-300">first 5 characters</span> of that hash are sent to Have I Been Pwned.
          </li>
          <li>HIBP returns all (hundreds of) leaked hashes that start with those 5 characters.</li>
          <li>The comparison with the rest of the hash happens locally, on our side.</li>
        </ol>
        <p className="mt-3 text-sm text-zinc-500">
          So HIBP never sees your password or the full hash, and doesn't know which of those hundreds of candidates you were
          looking for. With padding (fake results) even the size of the response reveals nothing. The password is also never
          stored in the history.
        </p>
      </Card>
    </div>
  )
}
