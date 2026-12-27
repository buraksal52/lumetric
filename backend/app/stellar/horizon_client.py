"""Minimal Horizon HTTP client: one JSON GET per call. Pagination logic lives in the collector."""
from __future__ import annotations

import httpx

HORIZON_URLS = {
    "testnet": "https://horizon-testnet.stellar.org",
    "public": "https://horizon.stellar.org",
}
MAX_PAGE_LIMIT = 200  # verified on Testnet (limit=201 -> HTTP 400), see docs/DISCOVERY.md


class HorizonError(Exception):
    """Source failure (timeout, HTTP error, bad payload). Never swallowed into an empty result."""


class HorizonClient:
    def __init__(self, base_url: str, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self._http = httpx.Client(timeout=timeout, headers={"Accept": "application/json", "User-Agent": "curl/8"})

    def account_payments_url(self, account: str, limit: int = MAX_PAGE_LIMIT) -> str:
        return f"{self.base_url}/accounts/{account}/payments?order=desc&limit={limit}"

    def get_json(self, url: str) -> dict:
        try:
            r = self._http.get(url)
            r.raise_for_status()
            return r.json()
        except (httpx.HTTPError, ValueError) as e:
            raise HorizonError(f"{type(e).__name__}: {e}") from e

    def close(self) -> None:
        self._http.close()
