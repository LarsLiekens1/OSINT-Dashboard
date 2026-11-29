// Small fetch wrapper: returns JSON or throws a clear error message.
export async function api(path, options = {}) {
  let res
  try {
    res = await fetch(`/api${path}`, options)
  } catch {
    throw new Error('Backend unreachable. Is the server running on port 8000?')
  }
  const data = await res.json().catch(() => null)
  if (!res.ok) throw new Error(errorText(res.status, data))
  return data
}

// FastAPI returns errors as { detail: "..." } or as a list (validation errors)
export function errorText(status, data) {
  const d = data?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map((e) => e.msg).join(', ')
  if (status === 429) return 'Too many requests (rate limit). Try again in a moment.'
  if (status === 504) return 'The external source did not respond in time (timeout).'
  return `Something went wrong (HTTP ${status}).`
}

// Helper to POST JSON
export const postJson = (path, body) =>
  api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
