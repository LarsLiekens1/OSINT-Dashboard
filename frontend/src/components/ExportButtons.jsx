import { exportCsv, exportJson } from '../export.js'

// Twee kleine knoppen: JSON bevat alles, CSV kan een eigen (platte) dataset krijgen
export default function ExportButtons({ data, csv = data, name }) {
  const cls = 'rounded border border-zinc-700 px-2.5 py-1 font-mono text-xs text-zinc-400 hover:border-emerald-500/60 hover:text-emerald-300'
  return (
    <div className="flex gap-2">
      <button type="button" className={cls} onClick={() => exportJson(data, name)}>
        export .json
      </button>
      <button type="button" className={cls} onClick={() => exportCsv(csv, name)}>
        export .csv
      </button>
    </div>
  )
}
