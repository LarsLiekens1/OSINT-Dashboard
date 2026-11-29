// Export results to JSON or CSV, entirely in the browser (no backend needed).

// Flatten nested objects: { geo: { city: 'X' } } -> { 'geo.city': 'X' }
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
  // Protection against "CSV injection": Excel runs cells starting with = + - @ as formulas
  if (typeof v !== 'number' && /^[=+\-@\t\r]/.test(s)) s = `'${s}`
  return `"${s.replace(/"/g, '""')}"`
}

export function toCsv(data) {
  // List -> one row per item; object -> field/value rows
  const rows = Array.isArray(data)
    ? data.map((r) => flatten(r))
    : Object.entries(flatten(data)).map(([field, value]) => ({ field, value }))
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
  // \ufeff (BOM) so Excel shows UTF-8 characters (é, ë...) correctly
  download('\ufeff' + toCsv(data), `${name}-${stamp()}.csv`, 'text/csv;charset=utf-8')
}

const stamp = () => new Date().toISOString().slice(0, 19).replace(/[:T]/g, '-')
