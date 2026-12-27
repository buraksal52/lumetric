"""DISC-02 discovery: probe Horizon Testnet /accounts/{id}/payments. Read-only, stdlib only.

Usage: python3 demo/scripts/disc02_payments.py [TARGET_ACCOUNT]
Without an argument, a target is picked from the most recent classic payments.
"""
import json, sys, urllib.request
from collections import Counter

H = "https://horizon-testnet.stellar.org"


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"}), timeout=30) as r:
        return json.load(r), dict(r.headers)


def pick_target():
    d, _ = get(f"{H}/payments?order=desc&limit=200")
    c = Counter(r["to"] for r in d["_embedded"]["records"] if r["type"] == "payment")
    return c.most_common(1)[0][0]


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else pick_target()
    print("target:", target)
    url = f"{H}/accounts/{target}/payments?order=desc&limit=50&include_failed=true"
    types, keys, assets, failed, pages, ids, rec = Counter(), Counter(), Counter(), 0, 0, [], []
    while url and pages < 4:
        d, hdr = get(url)
        recs = d["_embedded"]["records"]
        pages += 1
        print(f"page {pages}: {len(recs)} records; rate-limit headers:",
              {k: v for k, v in hdr.items() if k.lower().startswith("x-ratelimit")})
        if not recs:
            break
        for r in recs:
            types[r["type"]] += 1
            keys.update(r.keys())
            if r["type"] == "payment":
                a = "native" if r["asset_type"] == "native" else f'{r["asset_type"]}:{r.get("asset_code")}:{r.get("asset_issuer")}'
                assets[a] += 1
            if not r["transaction_successful"]:
                failed += 1
            ids.append(r["id"]); rec.append(r)
        url = d["_links"]["next"]["href"]
    print("types:", dict(types))
    print("assets (payment ops):", dict(assets))
    print("failed ops:", failed, "| unique ids:", len(set(ids)), "of", len(ids))
    print("created_at range:", rec[-1]["created_at"], "->", rec[0]["created_at"])
    print("field names seen:", sorted(keys))
    p = next((r for r in rec if r["type"] == "payment"), None)
    if p:
        print("example payment:", json.dumps({k: v for k, v in p.items() if k != "_links"}, indent=1))
        print("example ref:", p["_links"]["self"]["href"], p["_links"]["transaction"]["href"])
    # is a server-side time filter honored? (a far-future start_time should return nothing if so)
    far, _ = get(f"{H}/accounts/{target}/payments?order=desc&limit=1&start_time=2099-01-01T00:00:00Z")
    print("start_time=2099 returned", len(far["_embedded"]["records"]), "record(s) ->",
          "IGNORED (filter client-side)" if far["_embedded"]["records"] else "honored")
    # cursor-based period start: walk with order=asc from cursor
    d, _ = get(f"{H}/accounts/{target}/payments?order=asc&limit=1")
    first = d["_embedded"]["records"]
    print("earliest payment-related op:", first[0]["created_at"] if first else None)
    # fee data via transaction
    t, _ = get(p["_links"]["transaction"]["href"]) if p else ({}, None)
    print("tx fields (fee/fee-bump):", {k: t.get(k) for k in ("fee_charged", "max_fee", "fee_account", "source_account", "operation_count", "fee_account_muxed", "fee_bump_transaction", "inner_transaction")})
    # asset support: issued-asset filter via /payments? not available -> check params probe
    print("limits: Horizon max page limit is 200 (documented); history retention checked via earliest above")


main()
