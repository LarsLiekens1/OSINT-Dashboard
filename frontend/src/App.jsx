import { Routes, Route } from 'react-router-dom'
import Sidebar from './components/Sidebar.jsx'
import Disclaimer from './components/Disclaimer.jsx'
import AddToBoard from './components/AddToBoard.jsx'
import Home from './pages/Home.jsx'
import History from './pages/History.jsx'
import UsernameSearch from './pages/UsernameSearch.jsx'
import Metadata from './pages/Metadata.jsx'
import GithubOsint from './pages/GithubOsint.jsx'
import ReverseImage from './pages/ReverseImage.jsx'
import PfpCheck from './pages/PfpCheck.jsx'
import DomainRecon from './pages/DomainRecon.jsx'
import IpLookup from './pages/IpLookup.jsx'
import AsnLookup from './pages/AsnLookup.jsx'
import EmailCheck from './pages/EmailCheck.jsx'
import EmailBreach from './pages/EmailBreach.jsx'
import AccountCheck from './pages/AccountCheck.jsx'
import DiscordOsint from './pages/DiscordOsint.jsx'
import BreachDemo from './pages/BreachDemo.jsx'
import PasswordCheck from './pages/PasswordCheck.jsx'
import PhoneInfo from './pages/PhoneInfo.jsx'
import Wayback from './pages/Wayback.jsx'
import Dorks from './pages/Dorks.jsx'
import Board from './pages/Board.jsx'
import EmailHeaders from './pages/EmailHeaders.jsx'
import Unshorten from './pages/Unshorten.jsx'
import TlsInspect from './pages/TlsInspect.jsx'
import MacLookup from './pages/MacLookup.jsx'
import GeoHelper from './pages/GeoHelper.jsx'
import CryptoLookup from './pages/CryptoLookup.jsx'
import { TOOLS } from './tools.js'

// Mapping tool id -> page component
const PAGES = {
  username: UsernameSearch,
  metadata: Metadata,
  github: GithubOsint,
  'reverse-image': ReverseImage,
  pfp: PfpCheck,
  domain: DomainRecon,
  ip: IpLookup,
  asn: AsnLookup,
  email: EmailCheck,
  breach: EmailBreach,
  accounts: AccountCheck,
  discord: DiscordOsint,
  'breach-demo': BreachDemo,
  password: PasswordCheck,
  phone: PhoneInfo,
  wayback: Wayback,
  dorks: Dorks,
  crypto: CryptoLookup,
  board: Board,
  headers: EmailHeaders,
  unshorten: Unshorten,
  tls: TlsInspect,
  mac: MacLookup,
  geo: GeoHelper,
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
              // key = tool id: switching tools starts the page with a clean state
              return <Route key={t.id} path={`/${t.id}`} element={<Page key={t.id} tool={t} />} />
            })}
            <Route path="/history" element={<History />} />
            <Route path="*" element={<p className="font-mono text-zinc-500">404 - page not found</p>} />
          </Routes>
        </main>
        <Disclaimer />
      </div>
      <AddToBoard />
    </div>
  )
}
