import { useEffect, useState } from 'react'
import { PageHeader, Card, Pill, Button, Spinner, ErrorBox } from '../components/ui.jsx'
import { api } from '../api.js'

export default function BreachDemo({ tool }) {
  const [data, setData] = useState(null)
  const [reveal, setReveal] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api(`/breach-demo?reveal=${reveal}`).then(setData).catch((e) => setError(e.message))
  }, [reveal])

  if (error) return <div><PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} /><ErrorBox error={error} /></div>
  if (!data) return <div><PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} /><Spinner /></div>

  const Pw = ({ children }) => <code className="rounded bg-zinc-950 px-1.5 py-0.5 font-mono text-xs text-red-300">{children}</code>

  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />

      {/* Unmissable banner: this is fake data */}
      <div className="mb-6 rounded-md border border-amber-500/50 bg-amber-500/10 px-4 py-3 font-mono text-sm text-amber-200">
        [!] {data.disclaimer}
      </div>

      <div className="mb-6 flex items-center gap-3">
        <Button variant={reveal ? 'danger' : 'ghost'} onClick={() => setReveal(!reveal)}>
          {reveal ? 'Hide passwords' : 'Reveal passwords'}
        </Button>
        <span className="font-mono text-xs text-zinc-600">// the "reveal" moment for a live demo - still fully fictional</span>
      </div>

      <div className="space-y-4">
        {data.personas.map((p) => (
          <Card key={p.email} title={p.name}>
            <div className="mb-3 flex flex-wrap items-center gap-2">
              <code className="font-mono text-sm text-emerald-400">{p.email}</code>
            </div>
            <p className="mb-4 text-sm text-zinc-400">{p.note}</p>

            {/* Combolist: email:password pairs */}
            <div className="mb-4">
              <div className="mb-2 flex items-center gap-2">
                <Pill tone="red">combolist</Pill>
                <span className="font-mono text-xs text-zinc-500">email:password pairs from various dumps</span>
              </div>
              <div className="space-y-1 rounded bg-zinc-950/60 p-3 font-mono text-xs">
                {p.combolist.map((c, i) => (
                  <div key={i} className="flex flex-wrap gap-2">
                    <span className="text-zinc-600">{c.source}:</span>
                    <span className="text-zinc-300">{c.email}</span>
                    <span className="text-zinc-600">:</span>
                    <Pw>{c.password}</Pw>
                  </div>
                ))}
              </div>
            </div>

            {/* Stealer log: the full picture */}
            {p.stealer_log && (
              <div>
                <div className="mb-2 flex items-center gap-2">
                  <Pill tone="red">stealer log</Pill>
                  <span className="font-mono text-xs text-zinc-500">everything the browser stored, taken at once</span>
                </div>
                <div className="rounded bg-zinc-950/60 p-3 font-mono text-xs text-zinc-300">
                  <div className="mb-2 grid gap-x-6 gap-y-1 sm:grid-cols-2">
                    {['malware family', 'infection date', 'machine', 'ip at infection', 'browser cookies', 'crypto wallets'].map((k) => (
                      <div key={k}>
                        <span className="text-zinc-600">{k}: </span>
                        {p.stealer_log[k]}
                      </div>
                    ))}
                  </div>
                  <div className="mt-2 border-t border-zinc-800 pt-2">
                    <div className="mb-1 text-zinc-600">saved logins:</div>
                    {p.stealer_log['saved logins'].map((l, i) => (
                      <div key={i} className="flex flex-wrap gap-2">
                        <span className="text-emerald-400">{l.url}</span>
                        <span className="text-zinc-300">{l.login}</span>
                        <Pw>{l.password}</Pw>
                      </div>
                    ))}
                  </div>
                  <div className="mt-2 border-t border-zinc-800 pt-2 text-zinc-400">
                    <span className="text-zinc-600">autofill: </span>
                    {Object.entries(p.stealer_log.autofill).map(([k, v]) => `${k}: ${v}`).join(' · ')}
                  </div>
                </div>
              </div>
            )}
          </Card>
        ))}

        <div className="grid gap-4 lg:grid-cols-2">
          <Card title="What are you looking at?">
            <dl className="space-y-2 text-sm">
              {Object.entries(data.fields).map(([k, v]) => (
                <div key={k}>
                  <dt className="font-mono text-xs uppercase tracking-wider text-emerald-400">{k}</dt>
                  <dd className="text-zinc-400">{v}</dd>
                </div>
              ))}
            </dl>
          </Card>
          <Card title="Takeaways">
            <ul className="list-disc space-y-1.5 pl-5 text-sm text-zinc-400">
              {data.lessons.map((l) => (
                <li key={l}>{l}</li>
              ))}
            </ul>
            <p className="mt-3 font-mono text-xs text-zinc-600">
              // to check a real email safely, use Email breach. To test a real password, use Password breach.
            </p>
          </Card>
        </div>
      </div>
    </div>
  )
}
