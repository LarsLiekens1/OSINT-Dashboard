import { useEffect, useRef } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

// Kaartje met één punt (Leaflet + gratis OpenStreetMap-tiles)
export default function MapView({ lat, lon, zoom = 13 }) {
  const ref = useRef(null)

  useEffect(() => {
    const map = L.map(ref.current).setView([lat, lon], zoom)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map)
    // circleMarker i.p.v. standaard marker: geen losse icoon-afbeeldingen nodig
    L.circleMarker([lat, lon], { radius: 9, color: '#34d399', weight: 3, fillOpacity: 0.4 }).addTo(map)
    return () => map.remove() // opruimen bij wisselen van resultaat
  }, [lat, lon, zoom])

  return (
    <div>
      <div ref={ref} className="h-72 overflow-hidden rounded-md border border-zinc-800" />
      <a
        href={`https://www.openstreetmap.org/?mlat=${lat}&mlon=${lon}#map=${zoom}/${lat}/${lon}`}
        target="_blank"
        rel="noreferrer"
        className="mt-2 inline-block font-mono text-xs text-emerald-400 hover:underline"
      >
        {lat}, {lon} -&gt; open in OpenStreetMap
      </a>
    </div>
  )
}
