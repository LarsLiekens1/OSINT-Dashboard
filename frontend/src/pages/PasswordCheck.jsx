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
          placeholder="wachtwoord"
          autoComplete="off"
          className="min-w-64 flex-1"
        />
        <Button type="button" variant="ghost" onClick={() => setShow(!show)}>
          {show ? 'Verberg' : 'Toon'}
        </Button>
        <Button type="submit" disabled={loading || !password}>
          {loading ? 'Bezig...' : 'Check'}
        </Button>
      </form>
      <ErrorBox error={error} />

      {result && (
        <div className="mb-6 space-y-4">
          <div
            className={`rounded-md border px-4 py-3 font-mono text-sm ${
              result.gelekt ? 'border-red-500/40 bg-red-500/10 text-red-300' : 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
            }`}
          >
            {result.gelekt
              ? `[x] Dit wachtwoord kwam ${result['aantal keer gezien'].toLocaleString('nl-BE')} keer voor in datalekken. Gebruik het niet!`
              : '[ok] Niet gevonden in bekende datalekken (wat niet betekent dat het sterk is).'}
          </div>
          <Card title="Technische details" actions={<ExportButtons data={result} name="password-check" />}>
            <KeyValue data={result} />
          </Card>
        </div>
      )}

      {/* Uitleg van k-anonymity */}
      <Card title="Waarom is dit veilig? (k-anonymity)">
        <ol className="list-decimal space-y-1 pl-5 text-sm text-zinc-400">
          <li>Het wachtwoord wordt gehasht met SHA-1 (40 tekens).</li>
          <li>
            Alleen de <span className="text-emerald-300">eerste 5 tekens</span> van die hash gaan naar Have I Been Pwned.
          </li>
          <li>HIBP stuurt alle (honderden) gelekte hashes terug die met die 5 tekens beginnen.</li>
          <li>De vergelijking met de rest van de hash gebeurt lokaal, bij ons.</li>
        </ol>
        <p className="mt-3 text-sm text-zinc-500">
          HIBP ziet dus nooit je wachtwoord of de volledige hash, en weet niet welke van die honderden kandidaten je zocht.
          Met padding (nepresultaten) verraadt zelfs de grootte van het antwoord niets. Het wachtwoord wordt ook niet opgeslagen
          in de geschiedenis.
        </p>
      </Card>
    </div>
  )
}
