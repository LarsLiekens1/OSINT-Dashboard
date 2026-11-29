import { useState } from 'react'
import { PageHeader, ErrorBox, Card, KeyValue, Button, Pill } from '../components/ui.jsx'
import { postJson } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

export default function EmailHeaders({ tool }) {
  const [raw, setRaw] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function analyse() {
    if (!raw.trim()) return
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await postJson('/headers', { raw }))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const auth = result?.auth
  const tone = (v) => (v === 'pass' ? 'green' : v === 'fail' ? 'red' : 'zinc')

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <textarea
        value={raw}
        onChange={(e) => setRaw(e.target.value)}
        placeholder="Paste the full raw email headers here (in Gmail: ... -> Show original)"
        rows={7}
        className="mb-3 w-full rounded-md border border-zinc-700 bg-zinc-950 px-3 py-2 font-mono text-xs text-zinc-100 outline-none focus:border-emerald-500"
      />
      <div className="mb-6 flex items-center gap-3">
        <Button onClick={analyse} disabled={loading || !raw.trim()}>{loading ? 'Analysing...' : 'Analyse headers'}</Button>
        {result && <ExportButtons data={result} name="email-headers" />}
      </div>
      <ErrorBox error={error} />

      {result && (
        <div className="space-y-4">
          {result.flags.length > 0 && (
            <Card title="Spoofing signals">
              <ul className="space-y-1">
                {result.flags.map((f) => (
                  <li key={f} className="font-mono text-sm text-red-300">[!] {f}</li>
                ))}
              </ul>
            </Card>
          )}
          <div className="grid gap-4 xl:grid-cols-2">
            <Card title="Message" actions={
              <div className="flex gap-2">
                {['spf', 'dkim', 'dmarc'].map((k) => (
                  <Pill key={k} tone={tone(auth[k])}>{k}: {auth[k] || '-'}</Pill>
                ))}
              </div>
            }>
              <KeyValue data={{ from: result.from.address, 'from name': result.from.name, subject: result.subject,
                date: result.date, to: result.to, 'return path': result.return_path, 'reply to': result.reply_to,
                'message id': result.message_id }} />
            </Card>
            <Card title={`Origin & delivery path (${result.hops.length} hops)`}>
              {result.origin && (
                <p className="mb-3 font-mono text-sm">
                  <span className="text-zinc-500">originating IP: </span>
                  <a href={`/ip?q=${result.origin.ip}`} className="text-emerald-400 hover:underline">{result.origin.ip}</a>
                </p>
              )}
              <ol className="space-y-2">
                {result.hops.map((h, i) => (
                  <li key={i} className="border-l-2 border-zinc-800 pl-3 font-mono text-xs">
                    <div className="text-zinc-300">{h.from || '?'} <span className="text-zinc-600">→</span> {h.by || '?'}</div>
                    <div className="text-zinc-600">{[h.ip, h.date].filter(Boolean).join(' · ')}</div>
                  </li>
                ))}
              </ol>
            </Card>
          </div>
          <p className="font-mono text-xs text-zinc-600">// everything is parsed locally; no email is sent and nothing leaves your machine.</p>
        </div>
      )}
    </div>
  )
}
