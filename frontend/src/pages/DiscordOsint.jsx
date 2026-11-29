import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Spinner, Pill } from '../components/ui.jsx'
import ExportButtons from '../components/ExportButtons.jsx'
import { api } from '../api.js'

export default function DiscordOsint({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/discord?query=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const server = result?.server
  const widget = result?.widget

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="discord.gg/python, an invite code, or a Discord ID (numbers)" />
      <ErrorBox error={error} />
      {loading && <Spinner text="Querying Discord..." />}

      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Pill tone="green">{result.input}</Pill>
            <ExportButtons data={result} name="discord" />
          </div>

          {/* A plain Discord ID: just the decoded creation date */}
          {result.snowflake && (
            <Card title="Discord ID (snowflake)">
              <KeyValue data={result.snowflake} />
              <p className="mt-3 font-mono text-xs text-zinc-600">
                // every Discord ID (user, server or message) mathematically contains its creation date - no request needed.
              </p>
            </Card>
          )}

          {server && (
            <Card title="Server">
              <div className="flex gap-4">
                {server.icon && <img src={server.icon} alt="" referrerPolicy="no-referrer" className="h-16 w-16 rounded-lg border border-zinc-700" />}
                <div className="flex-1">
                  <div className="text-lg font-medium text-zinc-100">{server.name}</div>
                  {server.description && <p className="text-sm text-zinc-400">{server.description}</p>}
                  <div className="mt-1 flex flex-wrap gap-3 font-mono text-xs text-zinc-500">
                    <span className="text-emerald-400">{server.members?.toLocaleString('en-US')} members</span>
                    <span>{server['online now']?.toLocaleString('en-US')} online now</span>
                    {server.boosts != null && <span>{server.boosts} boosts (tier {server['boost tier']})</span>}
                  </div>
                </div>
              </div>
              <div className="mt-4">
                <KeyValue
                  data={{
                    'server id': server.id,
                    'created (UTC)': server['created (UTC)'],
                    'verification level': server['verification level'],
                    'vanity url': server['vanity url'] ? `discord.gg/${server['vanity url']}` : null,
                    nsfw: server.nsfw,
                    'invite points to': result['points to channel'],
                    'invite expires': result.expires,
                    features: server.features,
                  }}
                />
              </div>
            </Card>
          )}

          {widget && (
            <Card
              title="Server widget"
              actions={<Pill tone="amber">{widget['online count']} online</Pill>}
            >
              <p className="mb-3 text-sm text-zinc-400">
                This server has its public widget enabled, so the currently online members and channels are visible to anyone.
              </p>
              {widget.channels.length > 0 && (
                <p className="mb-3 font-mono text-xs text-zinc-500">channels: {widget.channels.join(', ')}</p>
              )}
              <div className="flex flex-wrap gap-1.5">
                {widget['online members (sample)'].map((m, i) => (
                  <span key={i} className="rounded border border-zinc-700 px-2 py-0.5 font-mono text-xs text-zinc-300">
                    <span className={m.status === 'dnd' ? 'text-red-400' : m.status === 'idle' ? 'text-amber-400' : 'text-emerald-400'}>●</span> {m.name}
                  </span>
                ))}
              </div>
              <p className="mt-3 font-mono text-xs text-zinc-600">// {widget.note}</p>
            </Card>
          )}

          {!widget && (server || result.snowflake) && (
            <p className="font-mono text-xs text-zinc-600">
              // no public widget: this server did not enable it (or the ID is not a server).
            </p>
          )}
        </div>
      )}

      {!result && !loading && (
        <Card title="What can this show - and what not?">
          <p className="text-sm text-zinc-400">
            Using only Discord's public endpoints (no bot, no login): the creation date hidden in any Discord ID, the
            server behind an invite link (name, member counts, boosts, verification), and the online members of a
            server whose admin enabled the public widget.
          </p>
          <p className="mt-2 text-sm text-zinc-500">
            Reading an arbitrary user's profile, their servers or message history is <span className="text-zinc-300">not</span>{' '}
            possible without a bot inside that server, so it is deliberately not built here.
          </p>
        </Card>
      )}
    </div>
  )
}
