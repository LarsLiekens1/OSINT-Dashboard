import { Routes, Route } from 'react-router-dom'
import Sidebar from './components/Sidebar.jsx'
import Disclaimer from './components/Disclaimer.jsx'
import Home from './pages/Home.jsx'
import ComingSoon from './pages/ComingSoon.jsx'
import UsernameSearch from './pages/UsernameSearch.jsx'
import Metadata from './pages/Metadata.jsx'
import DomainRecon from './pages/DomainRecon.jsx'
import IpLookup from './pages/IpLookup.jsx'
import EmailCheck from './pages/EmailCheck.jsx'
import PasswordCheck from './pages/PasswordCheck.jsx'
import PhoneInfo from './pages/PhoneInfo.jsx'
import Wayback from './pages/Wayback.jsx'
import { TOOLS } from './tools.js'

// Koppeling tool-id -> pagina-component (tools zonder pagina tonen "binnenkort")
const PAGES = {
  username: UsernameSearch,
  metadata: Metadata,
  domain: DomainRecon,
  ip: IpLookup,
  email: EmailCheck,
  password: PasswordCheck,
  phone: PhoneInfo,
  wayback: Wayback,
}

export default function App() {
  return (
    <div className="flex h-full">
      <Sidebar />
      <div className="flex min-w-0 flex-1 flex-col">
        <main className="flex-1 overflow-y-auto px-8 py-8">
          <Routes>
            <Route path="/" element={<Home />} />
            {TOOLS.map((t) => {
              const Page = PAGES[t.id]
              return <Route key={t.id} path={`/${t.id}`} element={Page ? <Page tool={t} /> : <ComingSoon tool={t} />} />
            })}
            <Route path="*" element={<p className="font-mono text-zinc-500">404 - pagina niet gevonden</p>} />
          </Routes>
        </main>
        <Disclaimer />
      </div>
    </div>
  )
}
