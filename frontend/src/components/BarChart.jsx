import { useState } from 'react'

// Simple single-series bar chart (no library): thin bars, 2px gap, rounded tops,
// a tooltip per bar on hover, and a hidden table for screen readers.
export default function BarChart({ labels, values, unit = 'events', height = 120, highlight = [] }) {
  const [hover, setHover] = useState(null)
  const max = Math.max(1, ...values)

  return (
    <div>
      <div className="relative" style={{ height }}>
        {/* Recessive baseline */}
        <div className="absolute inset-x-0 bottom-0 border-b border-zinc-800" />
        <div className="absolute inset-0 flex items-end gap-[2px]">
          {values.map((v, i) => (
            <div
              key={labels[i]}
              // Hit target is the full column, bigger than the bar itself
              className="flex h-full flex-1 cursor-default items-end"
              onMouseEnter={() => setHover(i)}
              onMouseLeave={() => setHover(null)}
            >
              <div
                className={`w-full rounded-t ${highlight.includes(i) ? 'bg-emerald-300' : 'bg-emerald-500'} ${
                  hover === i ? 'opacity-100' : hover === null ? 'opacity-90' : 'opacity-50'
                }`}
                style={{ height: v ? `${Math.max(2, (v / max) * 100)}%` : 0 }}
              />
            </div>
          ))}
        </div>
        {hover !== null && (
          <div
            className="pointer-events-none absolute -top-2 z-10 -translate-x-1/2 -translate-y-full rounded border border-zinc-700 bg-zinc-950 px-2 py-1 font-mono text-[11px] whitespace-nowrap text-zinc-200"
            style={{ left: `${((hover + 0.5) / values.length) * 100}%` }}
          >
            {labels[hover]}: {values[hover]} {unit}
          </div>
        )}
      </div>
      {/* Axis labels: only every few labels when there are many bars */}
      <div className="mt-1 flex gap-[2px] font-mono text-[10px] text-zinc-600">
        {labels.map((l, i) => (
          <span key={l} className="flex-1 text-center">
            {values.length <= 12 || i % 3 === 0 ? l : ''}
          </span>
        ))}
      </div>
      {/* Table view for screen readers */}
      <table className="sr-only">
        <tbody>
          {labels.map((l, i) => (
            <tr key={l}>
              <th>{l}</th>
              <td>{values[i]}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
