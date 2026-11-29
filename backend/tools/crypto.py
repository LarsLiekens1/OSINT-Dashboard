# Crypto address lookup: balance and transactions of a Bitcoin or Ethereum address.
# Blockchains are completely public: every transaction ever made can be read by anyone.
# Sources (free, no key): mempool.space (Bitcoin), Blockscout (Ethereum), CoinGecko (prices).
import asyncio
import re
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query

import history
import net

router = APIRouter()

BTC_RE = re.compile(r"^(?:[13][a-km-zA-HJ-NP-Z1-9]{25,34}|bc1[a-z0-9]{25,87})$")  # legacy/P2SH or bech32
ETH_RE = re.compile(r"^0x[a-fA-F0-9]{40}$")


async def prices() -> dict:
    # Current price in EUR and USD; if CoinGecko is down we simply show no fiat value
    try:
        return await net.get_json("https://api.coingecko.com/api/v3/simple/price",
                                  params={"ids": "bitcoin,ethereum", "vs_currencies": "eur,usd"})
    except HTTPException:
        return {}


def ts(unix: int | None) -> str | None:
    return datetime.fromtimestamp(unix, timezone.utc).strftime("%Y-%m-%d %H:%M") if unix else None


async def bitcoin(addr: str) -> dict:
    info, txs = await asyncio.gather(
        net.get_json(f"https://mempool.space/api/address/{addr}"),
        net.get_json(f"https://mempool.space/api/address/{addr}/txs"),
    )
    chain, pool = info["chain_stats"], info["mempool_stats"]
    sat = 100_000_000  # 1 BTC = 100 million satoshi
    received = chain["funded_txo_sum"] + pool["funded_txo_sum"]
    sent = chain["spent_txo_sum"] + pool["spent_txo_sum"]
    transactions = []
    for tx in txs[:25]:
        # Net effect on this address: outputs TO it minus inputs FROM it
        incoming = sum(o.get("value", 0) for o in tx.get("vout", []) if o.get("scriptpubkey_address") == addr)
        outgoing = sum((i.get("prevout") or {}).get("value", 0) for i in tx.get("vin", [])
                       if (i.get("prevout") or {}).get("scriptpubkey_address") == addr)
        delta = incoming - outgoing
        transactions.append({
            "hash": tx["txid"],
            "time": ts((tx.get("status") or {}).get("block_time")) or "unconfirmed",
            "direction": "in" if delta >= 0 else "out",
            "amount": round(abs(delta) / sat, 8),
            "url": f"https://mempool.space/tx/{tx['txid']}",
        })
    return {
        "chain": "Bitcoin", "symbol": "BTC", "coingecko": "bitcoin",
        "balance": round((received - sent) / sat, 8),
        "total received": round(received / sat, 8),
        "total sent": round(sent / sat, 8),
        "transactions count": chain["tx_count"] + pool["tx_count"],
        "transactions": transactions,
        "explorer": f"https://mempool.space/address/{addr}",
    }


async def ethereum(addr: str) -> dict:
    base = f"https://eth.blockscout.com/api/v2/addresses/{addr}"

    async def counters_or_empty():
        # Counting is slow for huge addresses: don't let it break the whole lookup
        try:
            return await net.get_json(base + "/counters", timeout=20)
        except HTTPException:
            return {}

    info, counters, txs = await asyncio.gather(
        net.get_json(base, timeout=20), counters_or_empty(), net.get_json(base + "/transactions", timeout=20),
    )
    wei = 10 ** 18  # 1 ETH = 10^18 wei
    transactions = []
    for tx in (txs.get("items") or [])[:25]:
        outgoing = (tx.get("from") or {}).get("hash", "").lower() == addr.lower()
        other = (tx.get("to") if outgoing else tx.get("from")) or {}
        transactions.append({
            "hash": tx["hash"],
            "time": (tx.get("timestamp") or "")[:16].replace("T", " ") or None,
            "direction": "out" if outgoing else "in",
            "amount": round(int(tx.get("value") or 0) / wei, 6),
            "counterparty": other.get("ens_domain_name") or other.get("name") or other.get("hash"),
            "method": tx.get("method"),
            "url": f"https://eth.blockscout.com/tx/{tx['hash']}",
        })
    return {
        "chain": "Ethereum", "symbol": "ETH", "coingecko": "ethereum",
        "balance": round(int(info.get("coin_balance") or 0) / wei, 6),
        "ens name": info.get("ens_domain_name"),  # human readable name, like a domain for wallets
        "contract": info.get("is_contract"),
        "name": info.get("name"),
        "transactions count": int(counters["transactions_count"]) if counters.get("transactions_count") else None,
        "token transfers": int(counters["token_transfers_count"]) if counters.get("token_transfers_count") else None,
        "transactions": transactions,
        "explorer": f"https://eth.blockscout.com/address/{addr}",
    }


@router.get("/crypto")
async def crypto_lookup(address: str = Query(..., max_length=100)):
    addr = address.strip()
    if BTC_RE.fullmatch(addr):
        lookup = bitcoin
    elif ETH_RE.fullmatch(addr):
        lookup = ethereum
    else:
        raise HTTPException(400, "Not a valid Bitcoin (1..., 3..., bc1...) or Ethereum (0x...) address.")

    data, price = await asyncio.gather(lookup(addr), prices())
    rate = price.get(data.pop("coingecko"), {})
    data["value (EUR)"] = round(data["balance"] * rate["eur"], 2) if "eur" in rate else None
    data["value (USD)"] = round(data["balance"] * rate["usd"], 2) if "usd" in rate else None
    history.add("crypto", addr, f"{data['chain']}: {data['balance']} {data['symbol']}, {data['transactions count']} txs")
    return {"address": addr, **data}
