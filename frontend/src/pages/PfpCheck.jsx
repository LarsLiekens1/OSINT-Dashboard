import { useState } from 'react'
import { PageHeader, Card, ErrorBox, Button, Spinner, Pill, Input } from '../components/ui.jsx'
import { api } from '../api.js'

const STATUS = {
  match: { label: 'same picture', tone: 'green' },
  similar: { label: 'similar', tone: 'amber' },
  different: { label: 'different', tone: 'zinc' },
  found: { label: 'has avatar', tone: 'zinc' },
  default_avatar: { label: 'default avatar', tone: 'zinc' },
  no_account: { label: 'no account', tone: 'zinc' },
  error: { label: "couldn't load", tone: 'amber' },
}

export default function PfpCheck({ tool }) {
  const [username, setUsername] = useState('')
  const [file, setFile] = useState(null)
  const [preview, setPreview] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  function pick(f) {
    if (f && !f.type.startsWith('image/')) return setError('Please choose an image file.')
    setFile(f)
    setPreview(f ? URL.createObjectURL(f) : '')
    setError('')
  }

  async function run(e) {
    e.preventDefault()
    if (!username.trim()) return
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const body = new FormData()
      body.append('username', username.trim())
      if (file) body.append('file', file)
      setResult(await api('/pfp', { method: 'POST', body }))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  // Found profiles first, matches on top
  const order = { match: 0, similar: 1, found: 2, different: 3, default_avatar: 4, error: 5, no_account: 6 }
  const results = result ? [...result.results].sort((a, b) => order[a.status] - order[b.status]) : []

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />

      <form onSubmit={run} className="mb-6 space-y-3">
        <div className="flex flex-wrap gap-3">
          <Input value={username} onChange={(e) => setUsername(e.target.value)} placeholder="username to check (e.g. torvalds)" className="min-w-64 flex-1" autoFocus />
          <Button type="submit" disabled={loading || !username.trim()}>
            {loading ? 'Checking...' : 'Check platforms'}
          </Button>
        </div>
        {/* Reference photo (e.g. the Instagram profile picture) */}
        <label className="flex cursor-pointer items-center gap-3 rounded-md border border-dashed border-zinc-700 px-4 py-3 hover:border-zinc-500">
          {preview ? (
            <img src={preview} alt="" className="h-12 w-12 rounded object-cover" />
          ) : (
            <span className="flex h-12 w-12 items-center justify-center rounded border border-zinc-700 font-mono text-xs text-zinc-600">IMG</span>
          )}
          <span className="font-mono text-xs text-zinc-400">
            {file ? file.name : 'optional: drop the profile photo here (e.g. the Instagram picture) to match against'}
          </span>
          <input type="file" accept="image/*" className="hidden" onChange={(e) => pick(e.target.files[0])} />
        </label>
      </form>

      <ErrorBox error={error} />
      {loading && <Spinner text="Fetching public avatars and comparing fingerprints..." />}

      {result && (
        <div className="space-y-4">
          {result.has_reference ? (
            <Pill tone={result.matches.length ? 'green' : 'zinc'}>
              {result.matches.length ? `same picture on: ${result.matches.join(', ')}` : 'no platform uses this exact picture'}
            </Pill>
          ) : (
            <p className="font-mono text-xs text-zinc-500">
              No reference photo given, so platforms are only grouped by whether they share the same picture with each other.
            </p>
          )}
          {result.shared_avatars.length > 0 && (
            <Card title="Platforms sharing the same picture">
              {result.shared_avatars.map((group, i) => (
                <div key={i} className="font-mono text-sm text-emerald-300">{group.join('  =  ')}</div>
              ))}
            </Card>
          )}

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {results.map((r) => (
              <div key={r.platform} className="rounded-lg border border-zinc-800 bg-zinc-900/60 p-4">
                <div className="mb-3 flex items-center gap-3">
                  {r.avatar ? (
                    <img src={r.avatar} alt="" referrerPolicy="no-referrer" className="h-12 w-12 rounded-full border border-zinc-700 object-cover" />
                  ) : (
                    <span className="flex h-12 w-12 items-center justify-center rounded-full border border-zinc-800 font-mono text-[10px] text-zinc-700">—</span>
                  )}
                  <div className="min-w-0 flex-1">
                    <a href={r.profile} target="_blank" rel="noreferrer" className="block truncate font-medium text-zinc-100 hover:text-emerald-300">
                      {r.platform}
                    </a>
                    <Pill tone={STATUS[r.status].tone}>{STATUS[r.status].label}</Pill>
                  </div>
                </div>
                {r.distance != null && (
                  <div className="font-mono text-xs text-zinc-600">
                    difference: {r.distance}/64 {r.distance <= 8 ? '(identical)' : r.distance <= 16 ? '(close)' : ''}
                  </div>
                )}
              </div>
            ))}
          </div>

          <p className="font-mono text-xs text-zinc-600">
            // compares the exact picture (perceptual hash), not the face. Instagram/TikTok/Facebook hide avatars behind a login, so they can't be checked.
          </p>
        </div>
      )}

      {!result && !loading && (
        <Card title="How to use this for an Instagram photo">
          <ol className="list-decimal space-y-1 pl-5 text-sm text-zinc-400">
            <li>Save the Instagram profile picture (screenshot or "save image").</li>
            <li>Type the person's username above and drop that photo in.</li>
            <li>The tool fetches the public avatar on GitHub, GitLab, Bluesky, Mastodon, Chess.com and Scratch, and tells you which ones use the <span className="text-emerald-300">same picture</span>.</li>
          </ol>
          <p className="mt-2 text-sm text-zinc-500">
            Same avatar + same username on another platform is strong evidence it is the same person. It matches the exact
            image, not the face, so it is not a face-search/stalking tool.
          </p>
        </Card>
      )}
    </div>
  )
}
