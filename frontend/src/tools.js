// One central list of all tools: used by the sidebar, the home page and the routes.
// "group" decides under which heading a tool appears.
export const GROUPS = ['Casework', 'People & accounts', 'Infrastructure', 'Files & images', 'Search & money']

export const TOOLS = [
  // Casework
  { id: 'board', group: 'Casework', name: 'Investigation board', badge: 'BRD', desc: 'A detective corkboard: pin people, accounts, photos and notes, connect them with strings. Saves automatically.' },
  // People & accounts
  { id: 'username', group: 'People & accounts', name: 'Username search', badge: '@', desc: 'Search a username on 470 validated sites, or generate username variants from a real name (live).' },
  { id: 'github', group: 'People & accounts', name: 'GitHub OSINT', badge: 'GH', desc: 'Profile, emails from commits, real timezone from git and activity pattern of a GitHub user.' },
  { id: 'accounts', group: 'People & accounts', name: 'Account check', badge: 'ACC', desc: 'On which services is an email registered? Silent checks only + public Gravatar profile.' },
  { id: 'email', group: 'People & accounts', name: 'Email check', badge: 'MX', desc: 'Format, MX records and disposable domain detection.' },
  { id: 'breach', group: 'People & accounts', name: 'Email breach', badge: 'LK', desc: 'Which data breaches is an email in? Never shows passwords (HIBP alternative).' },
  { id: 'password', group: 'People & accounts', name: 'Password breach', badge: '***', desc: 'Check whether a password has been leaked using k-anonymity (HIBP).' },
  { id: 'phone', group: 'People & accounts', name: 'Phone info', badge: '+32', desc: 'Country, type, carrier and validity of a phone number.' },
  { id: 'headers', group: 'People & accounts', name: 'Email headers', badge: 'HDR', desc: 'Analyse raw email headers: delivery path, origin IP, SPF/DKIM/DMARC and spoofing signals.' },
  { id: 'discord', group: 'People & accounts', name: 'Discord OSINT', badge: 'DC', desc: 'Discord ID creation date, server behind an invite, and online members via the public widget.' },
  { id: 'breach-demo', group: 'People & accounts', name: 'Breach demo', badge: 'DEM', desc: 'Shows what leaked combolists and stealer logs look like, with fictional sample data (for talks).' },
  // Infrastructure
  { id: 'domain', group: 'Infrastructure', name: 'Domain recon', badge: 'DNS', desc: 'WHOIS, DNS, subdomains, security headers, favicon hash and breaches of a domain.' },
  { id: 'ip', group: 'Infrastructure', name: 'IP lookup', badge: 'IP', desc: 'Geolocation, ASN/ISP, reverse DNS, open ports and known CVEs of an IP address.' },
  { id: 'asn', group: 'Infrastructure', name: 'ASN lookup', badge: 'AS', desc: 'Which IP ranges does an organisation own? ASN, prefixes and upstream providers.' },
  { id: 'tls', group: 'Infrastructure', name: 'TLS certificate', badge: 'SSL', desc: 'Inspect a site certificate: issuer, validity and all hostnames it covers (SANs).' },
  { id: 'unshorten', group: 'Infrastructure', name: 'URL unshortener', badge: 'URL', desc: 'Expand a shortened link and show the full redirect chain without loading the page.' },
  { id: 'mac', group: 'Infrastructure', name: 'MAC lookup', badge: 'MAC', desc: 'Manufacturer behind a MAC address, and whether it is a randomised (private) address.' },
  { id: 'wayback', group: 'Infrastructure', name: 'Wayback lookup', badge: 'WB', desc: 'Old snapshots of a URL via the Wayback Machine.' },
  // Files & images
  { id: 'metadata', group: 'Files & images', name: 'Metadata extractor', badge: 'EX', desc: 'Metadata + GPS location from photos (incl. iPhone HEIC), videos, PDF and docx, and strip it.' },
  { id: 'reverse-image', group: 'Files & images', name: 'Reverse image', badge: 'IMG', desc: 'Upload a photo or paste a URL to find where it appears online, plus GPS/camera clues from the file.' },
  { id: 'pfp', group: 'Files & images', name: 'PFP cross-check', badge: 'PFP', desc: 'Which platforms use the same profile picture? Matches a photo against public avatars of a username.' },
  { id: 'geo', group: 'Files & images', name: 'Photo geolocation', badge: 'SUN', desc: 'Verify a photo: sun position (shadows) and historical weather for a place, date and time.' },
  // Search & money
  { id: 'dorks', group: 'Search & money', name: 'Dork generator', badge: 'G?', desc: 'Ready-made Google/Bing/DuckDuckGo search queries for a domain, email, name or phone.' },
  { id: 'crypto', group: 'Search & money', name: 'Crypto address', badge: '₿', desc: 'Balance and transactions of a Bitcoin or Ethereum address (public blockchain).' },
]
