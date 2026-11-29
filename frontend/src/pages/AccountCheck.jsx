import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Spinner, Pill } from '../components/ui.jsx'
import ExportButtons from '../components/ExportButtons.jsx'
import { api } from '../api.js'

const STATUS = {
  registered: { label: 'registered', tone: 'red' },
  not_registered: { label: 'not registered', tone: 'zinc' },
  unknown: { label: 'unknown', tone: 'amber' },
  error: { label: 'error', tone: 'amber' },
}

export default function AccountCheck({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/accounts?email=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const grav = result?.results.find((r) => r.service === 'Gravatar' && r.profile)?.profile

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="name@example.com" button="Check" />
      <ErrorBox error={error} />
      {loading && <Spinner text="Checking services (silently, no emails are sent)..." />}

      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Pill tone={result.registered ? 'red' : 'green'}>
              registered on {result.registered} of {result.checked} services
            </Pill>
            <ExportButtons data={result} csv={result.results.map(({ profile, ...r }) => r)} name="accounts" />
          </div>

          <div className="grid gap-4 xl:grid-cols-2">
            <Card title="Services">
              <ul className="divide-y divide-zinc-800/70">
                {result.results.map((r) => (
                  <li key={r.service} className="flex flex-wrap items-center gap-3 py-2">
                    <span className="w-32">
                      <Pill tone={STATUS[r.status].tone}>{STATUS[r.status].label}</Pill>
                    </span>
                    <span className="w-32 font-medium text-zinc-200">{r.service}</span>
                    <span className="flex-1 font-mono text-xs text-zinc-500">{r.detail}</span>
                  </li>
                ))}
              </ul>
            </Card>

            {grav && (
              <Card title="Gravatar profile (public)">
                <div className="mb-3 flex items-center gap-3">
                  {grav.avatar && <img src={grav.avatar} alt="" referrerPolicy="no-referrer" className="h-14 w-14 rounded-full border border-zinc-700" />}
                  <div>
                    <div className="text-zinc-100">{grav.name}</div>
                    <div className="font-mono text-xs text-zinc-500">{[grav['job title'], grav.company].filter(Boolean).join(' @ ')}</div>
                  </div>
                </div>
                <KeyValue data={{ location: grav.location, pronouns: grav.pronouns, about: grav.about }} />
                {grav['linked accounts'].length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-2">
                    {grav['linked accounts'].map((a) => (
                      <a
                        key={a.url}
                        href={a.url}
                        target="_blank"
                        rel="noreferrer"
                        className="rounded border border-zinc-700 px-2 py-1 font-mono text-xs text-emerald-400 hover:border-emerald-500/60"
                      >
                        {a.service}
                      </a>
                    ))}
                  </div>
                )}
              </Card>
            )}
          </div>
        </div>
      )}

      <Card title="How does this work - and why no 'forgot password' trick?" className="mt-6">
        <p className="text-sm text-zinc-400">
          Many websites reveal whether an email address has an account: the sign-up form says "this email is already in
          use", or the login step shows the login methods of an existing account. This tool only uses those{' '}
          <span className="text-emerald-300">silent</span> checks, plus public Gravatar profiles.
        </p>
        <p className="mt-2 text-sm text-zinc-500">
          Many OSINT tools abuse "forgot password" forms instead. That sends a reset email to the owner - they notice
          someone is looking - and it misuses the website. That's why it is deliberately not used here. Defence for
          websites: always answer "if an account exists, you'll get an email", whatever the address.
        </p>
      </Card>
    </div>
  )
}
