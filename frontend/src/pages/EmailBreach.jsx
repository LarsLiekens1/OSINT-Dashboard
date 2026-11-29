import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, Spinner, Pill } from '../components/ui.jsx'
import { api } from '../api.js'
import ExportButtons from '../components/ExportButtons.jsx'

// Colour of the risk label coming from XposedOrNot
const RISK_TONE = { Critical: 'red', High: 'red', Medium: 'amber', Low: 'amber', Unknown: 'zinc' }

export default function EmailBreach({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/breach?email=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="name@example.com" button="Check" />
      <ErrorBox error={error} />
      {loading && <Spinner text="Querying XposedOrNot..." />}

      {result && (
        <div className="space-y-4">
          {/* Headline verdict */}
          <div
            className={`rounded-md border px-4 py-3 font-mono text-sm ${
              result.breached ? 'border-red-500/40 bg-red-500/10 text-red-300' : 'border-emerald-500/40 bg-emerald-500/10 text-emerald-300'
            }`}
          >
            {result.breached
              ? `[x] ${result.email} appears in ${result.count} known data breach${result.count === 1 ? '' : 'es'}.`
              : `[ok] ${result.email} was not found in any known data breach.`}
          </div>

          {result.breached && (
            <>
              <div className="flex flex-wrap items-center gap-3">
                {result['risk label'] && (
                  <Pill tone={RISK_TONE[result['risk label']] || 'zinc'}>
                    risk: {result['risk label']} ({result['risk score']}/100)
                  </Pill>
                )}
                {result['passwords exposed'] && <Pill tone="red">passwords exposed</Pill>}
                <div className="ml-auto">
                  <ExportButtons data={result} csv={result.breaches} name={`breach-${result.email}`} />
                </div>
              </div>

              {/* All leaked data types across the breaches */}
              <Card title={`Exposed data types (${result['exposed data types'].length})`}>
                <div className="flex flex-wrap gap-2">
                  {result['exposed data types'].map((d) => (
                    <Pill key={d} tone={/password/i.test(d) ? 'red' : 'zinc'}>
                      {d}
                    </Pill>
                  ))}
                </div>
              </Card>

              {/* One card per breach */}
              <div className="space-y-3">
                {result.breaches.map((b) => (
                  <Card key={b.name}>
                    <div className="mb-2 flex flex-wrap items-center gap-3">
                      <span className="font-medium text-zinc-100">{b.name}</span>
                      {b.date && <span className="font-mono text-xs text-zinc-500">{b.date}</span>}
                      {b.domain && (
                        <a href={`https://${b.domain}`} target="_blank" rel="noreferrer" className="font-mono text-xs text-emerald-400 hover:underline">
                          {b.domain}
                        </a>
                      )}
                      {b.exposed_passwords && <Pill tone="red">password</Pill>}
                      {!b.verified && <Pill tone="amber">unverified</Pill>}
                    </div>
                    {b.description && <p className="mb-3 text-sm text-zinc-400">{b.description}</p>}
                    <div className="flex flex-wrap gap-x-6 gap-y-1 font-mono text-xs text-zinc-500">
                      {b.records != null && <span>records: {b.records.toLocaleString('en-US')}</span>}
                      {b.industry && <span>industry: {b.industry}</span>}
                      {b.password_storage && <span>password storage: {b.password_storage}</span>}
                    </div>
                    {b.exposed_data.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1.5">
                        {b.exposed_data.map((d) => (
                          <span key={d} className={`rounded border px-1.5 py-0.5 text-[11px] ${/password/i.test(d) ? 'border-red-500/30 text-red-300' : 'border-zinc-700 text-zinc-400'}`}>
                            {d}
                          </span>
                        ))}
                      </div>
                    )}
                  </Card>
                ))}
              </div>
            </>
          )}

          <p className="font-mono text-xs text-zinc-600">
            // {result.note}
          </p>
        </div>
      )}

      {!result && !loading && (
        <Card title="What does this show?">
          <p className="text-sm text-zinc-400">
            This tells you <span className="text-emerald-300">which</span> data breaches an email address appears in, when they
            happened and what kind of data leaked (emails, passwords, addresses...). It uses the free XposedOrNot database.
          </p>
          <p className="mt-2 text-sm text-zinc-500">
            It deliberately never shows the actual passwords. The only sources for that are stolen credential dumps, and a
            lookup like that would work for anyone's email, not just your own. Instead, use this to see <span className="text-zinc-300">where</span>{' '}
            to change your password, and use the Password breach tool to test a specific password.
          </p>
        </Card>
      )}
    </div>
  )
}
