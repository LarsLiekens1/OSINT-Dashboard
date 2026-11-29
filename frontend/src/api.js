// Kleine fetch-wrapper: geeft JSON terug of gooit een duidelijke (Nederlandse) foutmelding.
export async function api(path, options = {}) {
  let res
  try {
    res = await fetch(`/api${path}`, options)
  } catch {
    throw new Error('Backend niet bereikbaar. Draait de server op poort 8000?')
  }
  const data = await res.json().catch(() => null)
  if (!res.ok) throw new Error(errorText(res.status, data))
  return data
}

// FastAPI geeft fouten als { detail: "..." } of als lijst (validatiefouten)
export function errorText(status, data) {
  const d = data?.detail
  if (typeof d === 'string') return d
  if (Array.isArray(d)) return d.map((e) => e.msg).join(', ')
  if (status === 429) return 'Te veel requests (rate limit). Probeer het zo meteen opnieuw.'
  if (status === 504) return 'De externe bron reageerde niet op tijd (timeout).'
  return `Er ging iets mis (HTTP ${status}).`
}

// Helper om JSON te POSTen
export const postJson = (path, body) =>
  api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
