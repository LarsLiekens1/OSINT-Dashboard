import { useState } from 'react'
import { useInitialQuery, PageHeader, SearchForm, ErrorBox, Card, KeyValue, Spinner, Pill } from '../components/ui.jsx'
import ExportButtons from '../components/ExportButtons.jsx'
import { api } from '../api.js'

const fiat = (v, cur) => (v == null ? '-' : v.toLocaleString('en-US', { style: 'currency', currency: cur }))

export default function CryptoLookup({ tool }) {
  const [query, setQuery] = useState(useInitialQuery())
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function search() {
    setLoading(true)
    setError('')
    setResult(null)
    try {
      setResult(await api(`/crypto?address=${encodeURIComponent(query.trim())}`))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  const r = result
  return (
    <div>
      <PageHeader badge={tool.badge} title={tool.name} desc={tool.desc} />
      <SearchForm value={query} onChange={setQuery} onSubmit={search} loading={loading} placeholder="Bitcoin (1..., 3..., bc1...) or Ethereum (0x...) address" />
      <ErrorBox error={error} />
      {loading && <Spinner text="Reading the blockchain..." />}

      {r && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <Pill tone="green">{r.chain}</Pill>
              {r['ens name'] && <Pill tone="amber">{r['ens name']}</Pill>}
              {r.contract && <Pill tone="zinc">smart contract</Pill>}
              <a href={r.explorer} target="_blank" rel="noreferrer" className="break-all font-mono text-xs text-emerald-400 hover:underline">
                {r.address}
              </a>
            </div>
            <ExportButtons data={r} csv={r.transactions} name={`crypto-${r.symbol}`} />
          </div>

          {/* Headline numbers */}
          <div className="grid gap-4 sm:grid-cols-3">
            {[
              ['balance', `${r.balance} ${r.symbol}`, fiat(r['value (EUR)'], 'EUR')],
              ['transactions', r['transactions count']?.toLocaleString('en-US') ?? 'unknown', r['token transfers'] != null ? `${r['token transfers']} token transfers` : ''],
              r.chain === 'Bitcoin'
                ? ['received / sent', `${r['total received']} / ${r['total sent']}`, r.symbol]
                : ['value (USD)', fiat(r['value (USD)'], 'USD'), ''],
            ].map(([label, value, sub]) => (
              <Card key={label}>
                <div className="font-mono text-xs uppercase tracking-wider text-zinc-500">{label}</div>
                <div className="mt-1 break-all text-2xl font-semibold text-zinc-100">{value}</div>
                {sub && <div className="mt-1 font-mono text-xs text-zinc-500">{sub}</div>}
              </Card>
            ))}
          </div>

          <Card title={`Latest transactions (${r.transactions.length})`}>
            {r.transactions.length === 0 ? (
              <p className="text-sm text-zinc-500">No transactions.</p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-zinc-800 text-left font-mono text-xs text-zinc-500">
                    <th className="py-2 pr-4 font-normal">time (UTC)</th>
                    <th className="py-2 pr-4 font-normal">direction</th>
                    <th className="py-2 pr-4 text-right font-normal">amount</th>
                    <th className="py-2 font-normal">transaction</th>
                  </tr>
                </thead>
                <tbody>
                  {r.transactions.map((t) => (
                    <tr key={t.hash} className="border-b border-zinc-800/70 last:border-0">
                      <td className="whitespace-nowrap py-1.5 pr-4 font-mono text-xs text-zinc-400">{t.time}</td>
                      <td className="py-1.5 pr-4">
                        <Pill tone={t.direction === 'in' ? 'green' : 'amber'}>{t.direction}</Pill>
                      </td>
                      <td className="whitespace-nowrap py-1.5 pr-4 text-right font-mono text-xs text-zinc-200">
                        {t.amount} {r.symbol}
                      </td>
                      <td className="max-w-0 py-1.5">
                        <a href={t.url} target="_blank" rel="noreferrer" className="block truncate font-mono text-xs text-emerald-400 hover:underline">
                          {t.counterparty ? `${t.direction === 'in' ? 'from' : 'to'} ${t.counterparty}` : t.hash}
                        </a>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>

          <p className="font-mono text-xs text-zinc-600">
            // a blockchain is a public ledger: anyone can follow the money. Crypto is pseudonymous, not anonymous.
          </p>
        </div>
      )}

      {!r && !loading && (
        <Card title="Try it">
          <KeyValue
            data={{
              'Bitcoin genesis address (Satoshi)': '1A1zP1eP5QGefi2DMPTfTL5SLmv7DivfNa',
              'Ethereum Foundation (old)': '0xde0B295669a9FD93d5F28D9Ec85E40f4cb697BAe',
            }}
          />
        </Card>
      )}
    </div>
  )
}
