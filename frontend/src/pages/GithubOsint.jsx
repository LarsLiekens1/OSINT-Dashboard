import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Spinner, Pill } from '../components/ui.jsx'
import BarChart from '../components/BarChart.jsx'
import ExportButtons from '../components/ExportButtons.jsx'
import { api } from '../api.js'

const HOURS = Array.from({ length: 24 }, (_, h) => String(h).padStart(2, '0'))

export default function GithubOsint({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/github?username=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const a = result?.activity
  const gitTz = a ? Object.keys(a['git timezones']) : []

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="GitHub username, e.g. gvanrossum" />
      <ErrorBox error={error} />
      {loading && <Spinner text="Reading profile, repos, commits and activity..." />}

      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <a href={result.url} target="_blank" rel="noreferrer" className="flex items-center gap-3">
              <img src={result.avatar} alt="" className="h-10 w-10 rounded-full border border-zinc-700" />
              <span className="font-mono text-sm text-emerald-400 hover:underline">github.com/{result.username}</span>
            </a>
            <ExportButtons data={result} csv={result.emails} name={`github-${result.username}`} />
          </div>

          <div className="grid gap-4 xl:grid-cols-2">
            <Card title="Profile">
              <KeyValue data={{ ...result.profile, organisations: result.organisations }} />
            </Card>

            <div className="space-y-4">
              {/* Emails are the most important finding: git stores them in every commit */}
              <Card title={`Email addresses from commits (${result.emails.length})`}>
                {result.emails.length === 0 ? (
                  <p className="text-sm text-zinc-500">No commits found in the user's own recent repos.</p>
                ) : (
                  <ul className="space-y-1.5">
                    {result.emails.map((e) => (
                      <li key={e.email} className="flex flex-wrap items-center gap-2 font-mono text-sm">
                        <span className={e.private ? 'text-zinc-500' : 'text-red-300'}>{e.email}</span>
                        <span className="text-xs text-zinc-600">{e.commits} commits</span>
                        {e.private ? <Pill tone="green">noreply (private)</Pill> : <Pill tone="red">exposed</Pill>}
                      </li>
                    ))}
                  </ul>
                )}
                {result['commit names'].length > 0 && (
                  <p className="mt-3 font-mono text-xs text-zinc-500">names used in commits: {result['commit names'].join(', ')}</p>
                )}
                <p className="mt-3 font-mono text-xs text-zinc-600">
                  // git writes the author's email into every commit. Hide it with GitHub's "keep my email private" setting.
                </p>
              </Card>

              <Card title="Timezone">
                <div className="space-y-2 text-sm">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="w-48 text-zinc-500">from git commits (exact)</span>
                    {gitTz.length ? gitTz.map((tz) => <Pill key={tz} tone="red">{tz}</Pill>) : <span className="text-zinc-600">-</span>}
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="w-48 text-zinc-500">from activity (estimate)</span>
                    {a['estimated timezone'] ? <Pill tone="amber">{a['estimated timezone']}</Pill> : <span className="text-zinc-600">not enough data</span>}
                  </div>
                </div>
                <p className="mt-3 font-mono text-xs text-zinc-600">
                  // every commit stores the UTC offset of the author's computer. The estimate assumes the quietest 6 hours are 01:00-07:00 local time.
                </p>
              </Card>
            </div>
          </div>

          <Card title={`Activity pattern (${a.samples} events and commits, last ~90 days)`}>
            <div className="grid gap-6 lg:grid-cols-3">
              <div className="lg:col-span-2">
                <div className="mb-2 font-mono text-xs text-zinc-500">by hour of the day (UTC)</div>
                <BarChart labels={HOURS} values={a['by hour (UTC)']} />
              </div>
              <div>
                <div className="mb-2 font-mono text-xs text-zinc-500">by weekday</div>
                <BarChart labels={Object.keys(a['by weekday'])} values={Object.values(a['by weekday'])} />
              </div>
            </div>
          </Card>

          <div className="grid gap-4 xl:grid-cols-2">
            <Card title={`Repositories (${result.repos.own} own, ${result.repos.forks} forks, ${result.repos.stars} stars)`}>
              <ul className="divide-y divide-zinc-800/70">
                {result.repos.top.map((r) => (
                  <li key={r.name} className="py-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <a href={r.url} target="_blank" rel="noreferrer" className="font-mono text-sm text-emerald-400 hover:underline">
                        {r.name}
                      </a>
                      <span className="font-mono text-xs text-zinc-500">★ {r.stars}</span>
                      {r.language && <span className="font-mono text-xs text-zinc-600">{r.language}</span>}
                      <span className="font-mono text-xs text-zinc-600">pushed {r.pushed}</span>
                    </div>
                    {r.description && <p className="text-xs text-zinc-500">{r.description}</p>}
                  </li>
                ))}
              </ul>
            </Card>
            <Card title="Languages and activity types">
              <KeyValue data={{ ...result.repos.languages, ...Object.fromEntries(Object.entries(a['event types']).map(([k, v]) => [`event: ${k}`, v])) }} />
              {!result['token used'] && (
                <p className="mt-3 font-mono text-xs text-zinc-600">// no GITHUB_TOKEN set: about 8 lookups per hour. A free token in .env raises that a lot.</p>
              )}
            </Card>
          </div>
        </div>
      )}
    </div>
  )
}
