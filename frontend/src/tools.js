// Eén centrale lijst van alle tools: gebruikt door de sidebar, de homepagina en de routes.
export const TOOLS = [
  { id: 'username', name: 'Username search', badge: '@', desc: 'Zoek een gebruikersnaam op 100 sites: socials, dev, media en gaming (live).' },
  { id: 'metadata', name: 'Metadata extractor', badge: 'EX', desc: 'Lees EXIF/metadata uit afbeeldingen, PDF en docx en strip ze.' },
  { id: 'domain', name: 'Domain recon', badge: 'DNS', desc: 'WHOIS (RDAP), DNS-records en subdomeinen via crt.sh.' },
  { id: 'ip', name: 'IP lookup', badge: 'IP', desc: 'Geolocatie, ASN/ISP en reverse DNS van een IP-adres.' },
  { id: 'email', name: 'Email check', badge: 'MX', desc: 'Formaat, MX-records en wegwerpdomein-detectie.' },
  { id: 'password', name: 'Password breach', badge: '***', desc: 'Check of een wachtwoord gelekt is via k-anonymity (HIBP).' },
  { id: 'phone', name: 'Phone info', badge: '+32', desc: 'Land, type, provider en geldigheid van een telefoonnummer.' },
  { id: 'wayback', name: 'Wayback lookup', badge: 'WB', desc: 'Oude snapshots van een URL via de Wayback Machine.' },
]
