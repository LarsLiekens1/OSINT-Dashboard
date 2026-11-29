import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card } from '../components/ui.jsx'
import { api } from '../api.js'

export default function ReverseImage({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [broken, setBroken] = useState(false)

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    setBroken(false)
    try {
      setResult(await api(`/reverse-image?url=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="https://example.com/photo.jpg" button="Build links" />
      <ErrorBox error={error} />

      {result && (
        <div className="grid gap-4 xl:grid-cols-3">
          <Card title="Image">
            {broken ? (
              <p className="text-sm text-amber-300">[!] The image could not be loaded for a preview (the links may still work).</p>
            ) : (
              // no-referrer: the image host doesn't learn that you are researching this image
              <img src={result.url} alt="" referrerPolicy="no-referrer" onError={() => setBroken(true)} className="max-h-80 w-full rounded object-contain" />
            )}
            <p className="mt-2 break-all font-mono text-xs text-zinc-600">{result.url}</p>
          </Card>

          <Card title="Search engines" className="xl:col-span-2">
            <ul className="divide-y divide-zinc-800/70">
              {result.engines.map((e) => (
                <li key={e.name} className="flex flex-wrap items-center justify-between gap-3 py-2.5">
                  <div>
                    <div className="text-sm text-zinc-200">{e.name}</div>
                    <div className="font-mono text-xs text-zinc-500">best for: {e['best for']}</div>
                  </div>
                  <a
                    href={e.link}
                    target="_blank"
                    rel="noreferrer"
                    className="rounded border border-zinc-700 px-3 py-1.5 font-mono text-xs text-emerald-400 hover:border-emerald-500/60"
                  >
                    search -&gt;
                  </a>
                </li>
              ))}
            </ul>
            <ul className="mt-4 list-disc space-y-1 pl-5 text-sm text-zinc-400">
              {result.tips.map((t) => (
                <li key={t}>{t}</li>
              ))}
            </ul>
            <p className="mt-3 font-mono text-xs text-zinc-600">
              // face search engines (like PimEyes) are deliberately left out: finding every photo of someone's face is a stalking tool.
            </p>
          </Card>
        </div>
      )}
    </div>
  )
}
