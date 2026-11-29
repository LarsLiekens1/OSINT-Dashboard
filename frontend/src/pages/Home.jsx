import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { GROUPS, TOOLS } from '../tools.js'
import { api } from '../api.js'

export default function Home() {
  // null = still checking, true/false = backend online/offline
  const [online, setOnline] = useState(null)

  useEffect(() => {
    api('/health').then(() => setOnline(true)).catch(() => setOnline(false))
  }, [])

  return (
    <div>
      <pre className="mb-2 select-none font-mono text-[10px] leading-tight text-emerald-500/80 sm:text-xs">{String.raw`
  ____  _____ _____ _   _ _______
 / __ \/ ____|_   _| \ | |__   __|
| |  | | (___   | | |  \| |  | |
| |  | |\___ \  | | | . ' |  | |
| |__| |____) |_| |_| |\  |  | |
 \____/|_____/|_____|_| \_|  |_|   D A S H B O A R D`}</pre>
      <p className="mb-6 max-w-2xl text-sm text-zinc-400">
        A collection of self-built OSINT tools in one dashboard. Pick a tool below or in the sidebar.
      </p>

      <div className="mb-8 flex items-center gap-2 font-mono text-xs">
        <span
          className={`h-2 w-2 rounded-full ${online === null ? 'bg-zinc-500' : online ? 'bg-emerald-400' : 'bg-red-500'}`}
        />
        <span className="text-zinc-400">
          backend {online === null ? 'checking...' : online ? 'online' : 'offline - start the FastAPI server'}
        </span>
      </div>

      {GROUPS.map((group) => (
        <section key={group} className="mb-8">
          <h2 className="mb-3 font-mono text-xs uppercase tracking-widest text-zinc-500">{group}</h2>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {TOOLS.filter((t) => t.group === group).map((t) => (
              <Link
                key={t.id}
                to={`/${t.id}`}
                className="group rounded-lg border border-zinc-800 bg-zinc-900/60 p-5 transition-colors hover:border-emerald-500/50"
              >
                <div className="mb-3 inline-block rounded border border-zinc-700 px-2 py-0.5 font-mono text-xs text-emerald-400">
                  {t.badge}
                </div>
                <h3 className="font-medium text-zinc-100 group-hover:text-emerald-300">{t.name}</h3>
                <p className="mt-1 text-sm text-zinc-500">{t.desc}</p>
              </Link>
            ))}
          </div>
        </section>
      ))}
    </div>
  )
}
