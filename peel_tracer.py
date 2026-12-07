import argparse
import csv
import json
import time
import urllib.request

API_BASE = "https://litecoinspace.org/api"
DEFAULT_TXID = "2a5d095295f09d725a89ac41605b67dd24b0cc4e901ead3502faf562dd7ececf"
DEFAULT_HOPS = 60

def fetch_json(endpoint):
    url = f"{API_BASE}{endpoint}"
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode())
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2)

def trace_peel_chain(txid, max_hops, csv_path=None):
    current_txid = txid
    total_micro_payouts = 0
    total_ltc_distributed = 0.0
    rows = []

    print(f"{'HOP':<4} | {'TXID (SHORT)':<16} | {'PAYOUTS':<8} | {'CHANGE (LTC)':<14} | {'STATUS'}")
    print("-" * 72)

    for hop in range(1, max_hops + 1):
        tx = fetch_json(f"/tx/{current_txid}")
        vouts = tx.get("vout", [])
        vins = len(tx.get("vin", []))

        micro_outs = [v for v in vouts if v["value"] <= 100_000]
        micro_ltc = sum(v["value"] for v in micro_outs) / 1e8
        change_idx = max(range(len(vouts)), key=lambda i: vouts[i]["value"])
        change_ltc = vouts[change_idx]["value"] / 1e8
        fee_lits = tx.get("fee", 0)

        total_micro_payouts += len(micro_outs)
        total_ltc_distributed += micro_ltc

        spend_info = fetch_json(f"/tx/{current_txid}/outspend/{change_idx}")
        spent = spend_info.get("spent", False)
        status = "Spent -> Next Hop" if spent else "Unspent / End of Chain"
        tag = f" [REFILL IN:{vins}]" if vins > 1 else ""

        print(f"{hop:<4} | {current_txid[:14]}.. | {len(micro_outs):<8} | {change_ltc:<14.8f} | {status}{tag}")

        rows.append({
            "hop": hop,
            "txid": current_txid,
            "inputs_count": vins,
            "micro_payouts_count": len(micro_outs),
            "micro_payouts_ltc": f"{micro_ltc:.8f}",
            "change_ltc": f"{change_ltc:.8f}",
            "fee_lits": fee_lits,
            "is_refill": vins > 1,
            "spent": spent
        })

        if not spent:
            break

        current_txid = spend_info["txid"]
        time.sleep(0.4)

    print("-" * 72)
    print(f"Total Micro-Payouts Tracked : {total_micro_payouts}")
    print(f"Total LTC Peeled (Sample)   : {total_ltc_distributed:.8f} LTC")

    if csv_path:
        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        print(f"Exported {len(rows)} rows to     : {csv_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Trace UTXO peel chains via Litecoin Space API.")
    parser.add_argument("--txid", default=DEFAULT_TXID, help="Starting 64-char Transaction ID")
    parser.add_argument("--hops", type=int, default=DEFAULT_HOPS, help="Maximum hops to trace (default: 60)")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Output CSV filename (e.g. peel_data.csv)")
    args = parser.parse_args()

    trace_peel_chain(args.txid, args.hops, args.csv_path)

