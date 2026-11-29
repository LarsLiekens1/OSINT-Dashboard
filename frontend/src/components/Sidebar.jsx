import { NavLink } from 'react-router-dom'
import { GROUPS, TOOLS } from '../tools.js'

// Menu item style; the active item gets a green accent
const linkClass = ({ isActive }) =>
  `flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors ${
    isActive ? 'bg-emerald-500/10 text-emerald-300' : 'text-zinc-400 hover:bg-zinc-800/60 hover:text-zinc-100'
  }`

function Badge({ children }) {
  return (
    <span className="w-9 shrink-0 rounded border border-zinc-700 bg-zinc-900 py-0.5 text-center font-mono text-[10px] text-emerald-400">
      {children}
    </span>
  )
}

export default function Sidebar() {
  return (
    <aside className="flex w-60 shrink-0 flex-col border-r border-zinc-800 bg-zinc-950">
      <div className="border-b border-zinc-800 px-5 py-5 font-mono">
        <div className="text-lg font-bold text-emerald-400">&gt;_ OSINT</div>
        <div className="text-xs tracking-[0.3em] text-zinc-500">DASHBOARD</div>
      </div>
      <nav className="flex-1 space-y-1 overflow-y-auto p-3">
        <NavLink to="/" end className={linkClass}>
          <Badge>~</Badge> Home
        </NavLink>
        {GROUPS.map((group) => (
          <div key={group}>
            <div className="px-3 pb-1 pt-4 font-mono text-[10px] uppercase tracking-widest text-zinc-600">{group}</div>
            {TOOLS.filter((t) => t.group === group).map((t) => (
              <NavLink key={t.id} to={`/${t.id}`} className={linkClass}>
                <Badge>{t.badge}</Badge> {t.name}
              </NavLink>
            ))}
          </div>
        ))}
        <div className="px-3 pb-1 pt-4 font-mono text-[10px] uppercase tracking-widest text-zinc-600">Other</div>
        <NavLink to="/history" className={linkClass}>
          <Badge>H</Badge> History
        </NavLink>
      </nav>
    </aside>
  )
}
