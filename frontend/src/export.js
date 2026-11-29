// Export van resultaten naar JSON of CSV, volledig in de browser (geen backend nodig).

// Geneste objecten platslaan: { geo: { stad: 'X' } } -> { 'geo.stad': 'X' }
function flatten(obj, prefix = '', out = {}) {
  for (const [k, v] of Object.entries(obj ?? {})) {
    const key = prefix ? `${prefix}.${k}` : k
    if (v && typeof v === 'object' && !Array.isArray(v)) flatten(v, key, out)
    else out[key] = Array.isArray(v) ? v.map((x) => (typeof x === 'object' ? JSON.stringify(x) : x)).join('; ') : v
  }
  return out
}

function cell(v) {
  let s = v === null || v === undefined ? '' : String(v)
  // Bescherming tegen "CSV injection": Excel voert cellen die met = + - @ beginnen uit als formule
  if (typeof v !== 'number' && /^[=+\-@\t\r]/.test(s)) s = `'${s}`
  return `"${s.replace(/"/g, '""')}"`
}

export function toCsv(data) {
  // Lijst -> één rij per item; object -> rijen met veld/waarde
  const rows = Array.isArray(data)
    ? data.map((r) => flatten(r))
    : Object.entries(flatten(data)).map(([veld, waarde]) => ({ veld, waarde }))
  const cols = [...new Set(rows.flatMap((r) => Object.keys(r)))]
  return [cols.map(cell).join(','), ...rows.map((r) => cols.map((c) => cell(r[c])).join(','))].join('\r\n')
}

export function download(content, filename, type) {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const a = Object.assign(document.createElement('a'), { href: url, download: filename })
  a.click()
  URL.revokeObjectURL(url)
}

export function exportJson(data, name) {
  download(JSON.stringify(data, null, 2), `${name}-${stamp()}.json`, 'application/json')
}

export function exportCsv(data, name) {
  // ﻿ (BOM) zodat Excel de UTF-8 tekens (é, ë...) correct toont
  download('﻿' + toCsv(data), `${name}-${stamp()}.csv`, 'text/csv;charset=utf-8')
}

const stamp = () => new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')
