"""Minimal Horizon HTTP client: one JSON GET per call. Pagination logic lives in the collector."""
from __future__ import annotations

import time

import httpx

HORIZON_URLS = {
    "testnet": "https://horizon-testnet.stellar.org",
    "public": "https://horizon.stellar.org",
}
MAX_PAGE_LIMIT = 200  # verified on Testnet (limit=201 -> HTTP 400), see docs/DISCOVERY.md


class HorizonError(Exception):
    """Source failure (timeout, HTTP error, bad payload). Never swallowed into an empty result."""


RETRY_STATUSES = {429, 500, 502, 503, 504}


class HorizonClient:
    """One JSON GET per call. Transient failures (HTTP 429/5xx, timeouts, connection errors) are retried a few times with
    bounded backoff, honoring a numeric Retry-After; when retries run out the last error is raised as HorizonError, so the
    analysis becomes partial or failed and is never reported complete on missing data."""

    def __init__(self, base_url: str, timeout: float = 30.0, *, max_retries: int = 3, base_delay: float = 0.5,
                 max_delay: float = 10.0, transport: httpx.BaseTransport | None = None, sleep=time.sleep) -> None:
        self.base_url = base_url.rstrip("/")
        self._http = httpx.Client(timeout=timeout, transport=transport, headers={"Accept": "application/json", "User-Agent": "curl/8"})
        self.max_retries, self.base_delay, self.max_delay, self._sleep = max_retries, base_delay, max_delay, sleep
        self.retries_used = 0  # total retries over this client's lifetime (observable, for tests and logs)

    def _delay(self, attempt: int, response: httpx.Response | None) -> float:
        wait = self.base_delay * (2 ** attempt)
        if response is not None:
            try:
                wait = max(wait, float(response.headers["retry-after"]))
            except (KeyError, ValueError):
                pass  # absent or an HTTP-date: use the exponential delay
        return min(wait, self.max_delay)

    def account_payments_url(self, account: str, limit: int = MAX_PAGE_LIMIT) -> str:
        return f"{self.base_url}/accounts/{account}/payments?order=desc&limit={limit}"

    def get_json(self, url: str) -> dict:
        last = "no attempt made"
        for attempt in range(self.max_retries + 1):
            response = None
            try:
                response = self._http.get(url)
                if response.status_code in RETRY_STATUSES:
                    last = f"HTTP {response.status_code}"
                else:
                    response.raise_for_status()
                    return response.json()
            except httpx.TransportError as e:  # timeout, connection reset, DNS
                last = f"{type(e).__name__}: {e}"
            except (httpx.HTTPError, ValueError) as e:  # non-retryable status or bad payload
                raise HorizonError(f"{type(e).__name__}: {e}") from e
            if attempt < self.max_retries:
                self.retries_used += 1
                self._sleep(self._delay(attempt, response))
        raise HorizonError(f"{last} (after {self.max_retries} retries)")

    def close(self) -> None:
        self._http.close()
