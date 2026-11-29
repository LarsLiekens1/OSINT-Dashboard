import { useState } from 'react'
import { PageHeader, ErrorBox, Card, KeyValue, Button, Spinner } from '../components/ui.jsx'
import MapView from '../components/MapView.jsx'
import ExportButtons from '../components/ExportButtons.jsx'
import { api, errorText } from '../api.js'

const ACCEPT = '.jpg,.jpeg,.png,.webp,.pdf,.docx'
const MAX_MB = 10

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
    // Eerst in de browser checken: scheelt een upload als het toch te groot is
    if (f.size > MAX_MB * 1024 * 1024) return setError(`Bestand is te groot (max ${MAX_MB} MB).`)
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

  // Schone versie ophalen en als download aanbieden
  async function downloadClean() {
    const body = new FormData()
    body.append('file', file)
    try {
      const res = await fetch('/api/metadata/clean', { method: 'POST', body })
      if (!res.ok) throw new Error(errorText(res.status, await res.json().catch(() => null)))
      const url = URL.createObjectURL(await res.blob())
      const a = Object.assign(document.createElement('a'), { href: url, download: `clean_${file.name}` })
      a.click()
      URL.revokeObjectURL(url)
    } catch (e) {
      setError(e.message === 'Failed to fetch' ? 'Backend niet bereikbaar.' : e.message)
    }
  }

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />

      {/* Upload-zone: klikken of slepen */}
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
        <span className="font-mono text-sm text-zinc-300">{file ? file.name : 'Sleep een bestand hierheen of klik om te kiezen'}</span>
        <span className="mt-1 font-mono text-xs text-zinc-600">jpg, png, webp, pdf, docx - max {MAX_MB} MB</span>
        <input type="file" accept={ACCEPT} className="hidden" onChange={(e) => {
            if (e.target.files[0]) analyse(e.target.files[0])
            e.target.value = '' // zodat hetzelfde bestand opnieuw kiezen ook werkt
          }}
        />
      </label>

      <ErrorBox error={error} />
      {loading && <Spinner text="Metadata uitlezen..." />}

      {result && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="font-mono text-xs text-zinc-500">
              {result.filename} - {(result.size / 1024).toFixed(1)} KB - {result.kind}
            </p>
            <div className="flex items-center gap-3">
              <ExportButtons data={result} name="metadata" />
              <Button variant="ghost" onClick={downloadClean}>
                Download schone versie
              </Button>
            </div>
          </div>

          {result.gps && (
            <Card title="GPS-locatie">
              <MapView lat={result.gps.lat} lon={result.gps.lon} />
            </Card>
          )}

          {Object.keys(result.sections).length === 0 && <p className="text-sm text-zinc-500">Geen metadata gevonden.</p>}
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
