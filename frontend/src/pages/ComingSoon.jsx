import { PageHeader } from '../components/ui.jsx'

// Placeholder voor tools die nog niet gebouwd zijn
export default function ComingSoon({ tool }) {
  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <p className="font-mono text-sm text-zinc-500">// binnenkort beschikbaar</p>
    </div>
  )
}
