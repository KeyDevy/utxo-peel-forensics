UTXO Peel-Chain & Passive OSINT Lab: Auditing Automated Micro-Payout Infrastructure

A first-principles cybersecurity and blockchain forensics case study analyzing the network topology and on-chain liquidity mechanics behind a simulated Litecoin cloud-mining storefront (`ltcminer.com`).

> **Disclaimer:** All research in this repository was conducted strictly using **passive Open-Source Intelligence (OSINT)** (public WHOIS/DNS/TLS records) and **public ledger queries** via the Litecoin Space Esplora REST API. No active scanning, penetration testing, or unauthorized interaction was performed against third-party infrastructure.

---

## Executive Summary

Simulated cloud-mining platforms rely on a specific social engineering funnel: displaying a client-side mining counter (up to `27 LTC`), issuing a real ~\$0.01 (`0.0001 LTC`) micro-payout to establish false trust, and locking the remaining simulated balance behind a paid "upgrade" tier.

By pairing standard Linux network reconnaissance with a lightweight, zero-dependency Python UTXO graph walker, this project reverse-engineered the operational state machine powering the payout backend:
* **248 individual micro-payouts** (`0.11210000 LTC` total) distributed across **60 consecutive transaction hops**.
* **Automated Low-Water Liquidity Loop (`~0.010 LTC`):** Whenever the active change UTXO dipped to `~0.010 LTC`, the backend daemon automatically merged a secondary feeder UTXO (`IN:2` or `IN:3`) to replenish the operational float back to `~0.017–0.019 LTC`.
* **Protocol-Compliant Obfuscation:** Every hop utilized valid SegWit (`ltc1q...`) signatures, batch output splitting, and fresh Hierarchical Deterministic (HD) change address rotation to minimize miner fees (`~10 lit/vB`) and stay below exchange AML/dust thresholds.

---

## Architecture & Methodology

### Phase 1: Passive Infrastructure Reconnaissance
Using standard CLI utilities (`whois`, `dig`, `curl`, `openssl`), the storefront's edge architecture was mapped without touching the origin host:
* **Domain Aging:** Registered June 28, 2015 via *Wild West Domains, LLC*—leveraging domain longevity to bypass Newly Registered Domain (NRD) spam filters.
* **Reverse-Proxy Masking:** Authoritative nameservers (`https://cloudflare.com`, `https://cloudflare.com`) route traffic through Cloudflare Anycast edge nodes (`172.67.179.174`, `104.21.93.173`) with Google Trust Services (`WE1`) TLS termination, masking the origin server's IP and hosting provider.

### Phase 2: On-Chain UTXO Peel-Chain Analysis
Because Litecoin uses an unspent transaction output (UTXO) model on a public ledger, the \$0.01 test payout exposed the operator's hot distribution chain:
1. **Batching Signature:** Single transactions split 1 input into 1–10 micro-outputs (`<= 0.001 LTC`) plus 1 larger change output routed to a fresh `ltc1q...` address.
2. **Exchange Dust Consolidation:** Incoming `0.0001 LTC` deposits to custodial exchange addresses (e.g., Coinbase P2SH `M...` endpoints) are immediately swept into multi-input omnibus consolidation transactions (`99+` inputs at `3.0 lit/vB`).
3. **Automated Graph Walking:** Using `peel_tracer.py`, the largest output (`change`) at each hop was programmatically followed via `/api/tx/{txid}` and `/api/tx/{txid}/outspend/{vout}`.

---

## Telemetry Results (60-Hop Trace)

Starting from anchor transaction `2a5d095295f09d725a89ac41605b67dd24b0cc4e901ead3502faf562dd7ececf` (`0.08840300 LTC` initial change), the script tracked **60 sequential hops**:

| Metric | Observed Value |
| :--- | :--- |
| **Total Hops Walked** | `60` consecutive transactions |
| **Total Micro-Payouts (`<= 0.001 LTC`)** | `248` individual outputs |
| **Total LTC Peeled (Micro-Outputs)** | `0.11210000 LTC` |
| **Average Batch Size** | `~4.13` micro-payouts per transaction |
| **Low-Water Refill Trigger** | `~0.0100 LTC` (`Hops 29, 35, 39, 42, 47, 51, 57`) |
| **Post-Refill Operational Float** | `~0.0170 – 0.0191 LTC` |

### Sample Terminal Output (Hops 28–44)
```text
HOP  | TXID (SHORT)     | PAYOUTS  | CHANGE (LTC)   | STATUS
------------------------------------------------------------------------
28   | 90c1a556339fbc.. | 1        | 0.01368257     | Spent -> Next Hop
29   | b3c4a65c992c14.. | 9        | 0.01004327     | Spent -> Next Hop
30   | b809b5290621ed.. | 2        | 0.01290687     | Spent -> Next Hop [REFILL IN:2]
...
35   | ce4401b1c0c825.. | 3        | 0.00881017     | Spent -> Next Hop
36   | 8a1e3554241827.. | 5        | 0.01696547     | Spent -> Next Hop [REFILL IN:2]
...
39   | fe5e7e3c62d399.. | 1        | 0.01019177     | Spent -> Next Hop
40   | 366baf09b3fc2e.. | 6        | 0.01670587     | Spent -> Next Hop [REFILL IN:2]
...
42   | 2f21922d2ff1af.. | 7        | 0.01004587     | Spent -> Next Hop
43   | 04c9da72f1c676.. | 3        | 0.01878337     | Spent -> Next Hop [REFILL IN:2]
------------------------------------------------------------------------
Total Micro-Payouts Tracked : 248
Total LTC Peeled (Sample)   : 0.11210000 LTC
```

---

## Quickstart & Usage

### Prerequisites
* **Python 3.8+** (uses standard library modules only: `urllib.request`, `json`, `time`)
* Internet access to query `https://litecoinspace.org`

### Running the Peel-Chain Tracer
1. Clone the repository and navigate into the lab directory:
   ```bash
   git clone https://github.com<your-username>/utxo-peel-chain-osint.git
   cd utxo-peel-chain-osint
   ```
2. Configure `START_TXID` and `MAX_HOPS` inside `peel_tracer.py`.
3. Execute the script:
   ```bash
   python3 peel_tracer.py
   ```

---

## Key Takeaways
1. **Layer-1 Consensus vs. Application Intent:** Blockchain consensus protocols validate cryptographic signatures and UTXO arithmetic—they are agnostic to off-chain social engineering.
2. **Liquidity Hygiene Signatures:** Automated payout systems often expose deterministic threshold logic (`~0.010 LTC` top-up triggers) when audited across multi-hop UTXO graphs rather than single-transaction lookups.
3. **Operational Security (OpSec):** Always isolate research wallets from primary exchange accounts and restrict infrastructure analysis to passive DNS/WHOIS/API queries.
