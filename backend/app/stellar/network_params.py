"""Live network parameters from Horizon (DATA-06): base fee and base reserve of the latest closed ledger.

One read-only GET of ``/ledgers?order=desc&limit=1``. The value, the exact URL, the fetch time and the ledger it came from
are recorded so the parameter is never an unsourced number. A fetched value is a network setting at one moment; it is not a
forecast, and surge pricing is not covered by the base fee.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Callable


class NetworkParametersError(Exception):
    pass


def fetch_network_parameters(fetch: Callable[[str], dict], base_url: str, now: datetime) -> dict[str, Any]:
    url = f"{base_url}/ledgers?order=desc&limit=1"
    try:
        records = fetch(url)["_embedded"]["records"]
        rec = records[0]
        return {"base_fee_stroops": int(rec["base_fee_in_stroops"]), "base_reserve_stroops": int(rec["base_reserve_in_stroops"]),
                "source_url": url, "fetched_at": now.isoformat(), "ledger_sequence": int(rec["sequence"]),
                "ledger_closed_at": rec.get("closed_at")}
    except Exception as e:  # noqa: BLE001 - a source failure or a malformed payload; the caller records it
        raise NetworkParametersError(f"{type(e).__name__}: {e}") from e
