import { useState } from 'react'
import { PageHeader, ErrorBox, Card, KeyValue, Button, Spinner } from '../components/ui.jsx'
import MapView from '../components/MapView.jsx'
import ExportButtons from '../components/ExportButtons.jsx'
import { api, errorText } from '../api.js'

const ACCEPT = '.jpg,.jpeg,.png,.webp,.heic,.heif,.mp4,.mov,.m4v,.pdf,.docx'
const VIDEO = /\.(mp4|mov|m4v)$/i
// Same limits as the backend: videos are much larger than photos
const maxMb = (name) => (VIDEO.test(name) ? 100 : 10)

// Shown when an image or video has no GPS: the most common reasons
function NoGps({ kind }) {
  return (
    <Card title="No GPS location found">
      <ul className="list-disc space-y-1 pl-5 text-sm text-zinc-400">
        <li>Location was turned off in the camera app when the {kind === 'video' ? 'video' : 'photo'} was taken.</li>
        <li>
          The file was sent via WhatsApp, Messenger, Instagram, Facebook, X, Discord... these platforms strip metadata
          on upload. Ask for the original file (e.g. via email or as a "document").
        </li>
        <li>Screenshots and edited/exported images usually contain no GPS.</li>
        <li>The file was already cleaned (like with the "Download clean version" button).</li>
      </ul>
    </Card>
  )
}

export default function Metadata({ tool }) {
  const [file, setFile] = useState(null)
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [dragging, setDragging] = useState(false)

  async function analyse(f) {
    setFile(f)
    setResult(null)
    setError('')
    // Check in the browser first: saves an upload if it's too large anyway
    if (f.size > maxMb(f.name) * 1024 * 1024) return setError(`File is too large (max ${maxMb(f.name)} MB).`)
    setLoading(true)
    try {
      const body = new FormData()
      body.append('file', f)
      setResult(await api('/metadata', { method: 'POST', body }))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  // Fetch the clean version and offer it as a download (HEIC comes back as .jpg)
  async function downloadClean() {
    const body = new FormData()
    body.append('file', file)
    try {
      const res = await fetch('/api/metadata/clean', { method: 'POST', body })
      if (!res.ok) throw new Error(errorText(res.status, await res.json().catch(() => null)))
      const name = res.headers.get('content-disposition')?.match(/filename="([^"]+)"/)?.[1] || `clean_${file.name}`
      const url = URL.createObjectURL(await res.blob())
      const a = Object.assign(document.createElement('a'), { href: url, download: name })
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setError(e.message === 'Failed to fetch' ? 'Backend unreachable.' : e.message)
    }
  }

  const gps = result?.gps
  const media = result && ['image', 'video'].includes(result.kind)

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />

      {/* Upload zone: click or drag */}
      <label
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragging(false)
          if (e.dataTransfer.files[0]) analyse(e.dataTransfer.files[0])
        }}
        className={`mb-6 flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-10 text-center transition-colors ${
          dragging ? 'border-emerald-500 bg-emerald-500/5' : 'border-zinc-700 hover:border-zinc-500'
        }`}
      >
        <span className="font-mono text-sm text-zinc-300">{file ? file.name : 'Drop a file here or click to choose one'}</span>
        <span className="mt-1 font-mono text-xs text-zinc-600">
          photos: jpg, png, webp, heic (iPhone) - videos: mp4, mov - documents: pdf, docx
        </span>
        <span className="font-mono text-xs text-zinc-600">max 10 MB, videos max 100 MB</span>
        <input
          type="file"
          accept={ACCEPT}
          className="hidden"
          onChange={(e) => {
            if (e.target.files[0]) analyse(e.target.files[0])
            e.target.value = '' // so picking the same file again also works
          }}
        />
      </label>

      <ErrorBox error={error} />
      {loading && <Spinner text="Reading metadata..." />}

      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="font-mono text-xs text-zinc-500">
              {result.filename} - {(result.size / 1024).toFixed(1)} KB - {result.kind}
            </p>
            <div className="flex items-center gap-3">
              <ExportButtons data={result} name="metadata" />
              {result.kind !== 'video' && (
                <Button variant="ghost" onClick={downloadClean}>
                  Download clean version
                </Button>
              )}
            </div>
          </div>

          {gps && (
            <Card title="GPS location">
              <div className="grid gap-4 lg:grid-cols-3">
                <div className="lg:col-span-2">
                  <MapView lat={gps.lat} lon={gps.lon} zoom={16} />
                </div>
                <div>
                  {gps.address && (
                    <p className="mb-3 rounded border border-emerald-500/30 bg-emerald-500/5 p-2 text-sm text-emerald-200">{gps.address}</p>
                  )}
                  <KeyValue data={Object.fromEntries(Object.entries(gps).filter(([k]) => k !== 'address'))} />
                  <div className="mt-3 flex flex-wrap gap-2 font-mono text-xs">
                    <a
                      href={`https://www.google.com/maps?q=${gps.lat},${gps.lon}`}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded border border-zinc-700 px-2 py-1 text-zinc-400 hover:text-emerald-300"
                    >
                      Google Maps
                    </a>
                    <a
                      href={`https://www.google.com/maps/@?api=1&map_action=pano&viewpoint=${gps.lat},${gps.lon}`}
                      target="_blank"
                      rel="noreferrer"
                      className="rounded border border-zinc-700 px-2 py-1 text-zinc-400 hover:text-emerald-300"
                    >
                      Street View
                    </a>
                  </div>
                  <p className="mt-3 font-mono text-[11px] text-zinc-600">// address via OpenStreetMap Nominatim</p>
                </div>
              </div>
            </Card>
          )}
          {media && !gps && <NoGps kind={result.kind} />}

          {Object.keys(result.sections).length === 0 && <p className="text-sm text-zinc-500">No metadata found.</p>}
          {Object.entries(result.sections).map(([name, data]) => (
            <Card key={name} title={name}>
              <KeyValue data={data} />
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
