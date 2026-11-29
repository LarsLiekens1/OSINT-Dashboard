import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, Button, KeyValue } from '../components/ui.jsx'
import MapView from '../components/MapView.jsx'
import { api } from '../api.js'

function Engines({ result }) {
  if (!result) return null
  return (
    <Card title="Search engines">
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
              {e.mode === 'upload' ? 'open & drop image ->' : 'search ->'}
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
  )
}

export default function ReverseImage({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [broken, setBroken] = useState(false)
  // upload mode
  const [preview, setPreview] = useState('')
  const [meta, setMeta] = useState(null)
  const [dragging, setDragging] = useState(false)

  async function searchUrl() {
    setLoading(true)
    setError('')
    setResult(null)
    setPreview('')
    setMeta(null)
    setBroken(false)
    try {
      setResult(await api(`/reverse-image?url=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  async function handleFile(file) {
    if (!file.type.startsWith('image/')) return setError('Please choose an image file.')
    setError('')
    setResult(null)
    setMeta(null)
    setPreview(URL.createObjectURL(file)) // shown locally, nothing is uploaded for the preview
    try {
      // Engine upload links (no url)
      setResult(await api('/reverse-image'))
      // Clues from the photo itself (EXIF/GPS/camera), via the metadata tool
      const body = new FormData()
      body.append('file', file)
      setMeta(await api('/metadata', { method: 'POST', body }))
    } catch (e) {
      setError(e.message)
    }
  }

  const gps = meta?.gps

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />

      <SearchForm value={query} onChange={setQuery} onSubmit={searchUrl} loading={loading} placeholder="https://example.com/photo.jpg" button="By URL" />

      <div className="mb-6 text-center font-mono text-xs text-zinc-600">— or upload a photo —</div>

      {/* Upload zone */}
      <label
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragging(false)
          if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0])
        }}
        className={`mb-6 flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-8 text-center transition-colors ${
          dragging ? 'border-emerald-500 bg-emerald-500/5' : 'border-zinc-700 hover:border-zinc-500'
        }`}
      >
        <span className="font-mono text-sm text-zinc-300">Drop a profile photo here or click to choose one</span>
        <span className="mt-1 font-mono text-xs text-zinc-600">the photo stays on your machine; only you open the search engines</span>
        <input
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => {
            if (e.target.files[0]) handleFile(e.target.files[0])
            e.target.value = ''
          }}
        />
      </label>

      <ErrorBox error={error} />

      <div className="grid gap-4 xl:grid-cols-3">
        {/* Preview: uploaded file or the URL */}
        {(preview || (result && result.url)) && (
          <Card title="Image">
            {broken ? (
              <p className="text-sm text-amber-300">[!] Could not load a preview (the links may still work).</p>
            ) : (
              <img
                src={preview || result.url}
                alt=""
                referrerPolicy="no-referrer"
                onError={() => setBroken(true)}
                className="max-h-80 w-full rounded object-contain"
              />
            )}
            {result?.url && <p className="mt-2 break-all font-mono text-xs text-zinc-600">{result.url}</p>}
          </Card>
        )}

        <div className={preview || result?.url ? 'xl:col-span-2' : 'xl:col-span-3'}>
          <Engines result={result} />
        </div>
      </div>

      {/* Clues from the uploaded photo's metadata */}
      {meta && (
        <div className="mt-4 space-y-4">
          {gps && (
            <Card title="GPS location found in this photo">
              <div className="grid gap-4 lg:grid-cols-2">
                <MapView lat={gps.lat} lon={gps.lon} zoom={15} />
                <KeyValue data={{ address: gps.address, lat: gps.lat, lon: gps.lon }} />
              </div>
            </Card>
          )}
          {meta.sections?.EXIF && (
            <Card title="Camera / EXIF clues">
              <KeyValue data={meta.sections.EXIF} />
              <p className="mt-2 font-mono text-xs text-zinc-600">// camera model and software can help confirm who took a photo.</p>
            </Card>
          )}
        </div>
      )}
    </div>
  )
}
