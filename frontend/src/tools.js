// One central list of all tools: used by the sidebar, the home page and the routes.
export const TOOLS = [
  { id: 'username', name: 'Username search', badge: '@', desc: 'Search a username on 470 validated sites: social media, dev, media, gaming and forums (live).' },
  { id: 'github', name: 'GitHub OSINT', badge: 'GH', desc: 'Profile, emails from commits, real timezone from git and activity pattern of a GitHub user.' },
  { id: 'metadata', name: 'Metadata extractor', badge: 'EX', desc: 'Metadata + GPS location from photos (incl. iPhone HEIC), videos, PDF and docx, and strip it.' },
  { id: 'reverse-image', name: 'Reverse image', badge: 'IMG', desc: 'Find where an image appears online: Google Lens, Bing, Yandex, TinEye and SauceNAO.' },
  { id: 'domain', name: 'Domain recon', badge: 'DNS', desc: 'WHOIS (RDAP), DNS records and subdomains via crt.sh.' },
  { id: 'ip', name: 'IP lookup', badge: 'IP', desc: 'Geolocation, ASN/ISP and reverse DNS of an IP address.' },
  { id: 'asn', name: 'ASN lookup', badge: 'AS', desc: 'Which IP ranges does an organisation own? ASN, prefixes and upstream providers.' },
  { id: 'email', name: 'Email check', badge: 'MX', desc: 'Format, MX records and disposable domain detection.' },
  { id: 'breach', name: 'Email breach', badge: 'LK', desc: 'Which data breaches is an email in? Never shows passwords (HIBP alternative).' },
  { id: 'accounts', name: 'Account check', badge: 'ACC', desc: 'On which services is an email registered? Silent checks only + public Gravatar profile.' },
  { id: 'password', name: 'Password breach', badge: '***', desc: 'Check whether a password has been leaked using k-anonymity (HIBP).' },
  { id: 'phone', name: 'Phone info', badge: '+32', desc: 'Country, type, carrier and validity of a phone number.' },
  { id: 'wayback', name: 'Wayback lookup', badge: 'WB', desc: 'Old snapshots of a URL via the Wayback Machine.' },
  { id: 'crypto', name: 'Crypto address', badge: '₿', desc: 'Balance and transactions of a Bitcoin or Ethereum address (public blockchain).' },
  { id: 'dorks', name: 'Dork generator', badge: 'G?', desc: 'Ready-made Google/Bing/DuckDuckGo search queries for a domain, email, name or phone.' },
]
