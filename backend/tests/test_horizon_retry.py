"""HARD-03: bounded retry for transient Horizon failures, never turning missing data into a result."""
import httpx
import pytest

from app.stellar.horizon_client import HorizonClient, HorizonError


def client(responses, sleeps, **kw):
    calls = {"n": 0}

    def handler(request):
        r = responses[min(calls["n"], len(responses) - 1)]
        calls["n"] += 1
        if isinstance(r, Exception):
            raise r
        return r

    c = HorizonClient("http://h", transport=httpx.MockTransport(handler), sleep=sleeps.append, **kw)
    return c, calls


def test_429_then_success_honors_retry_after():
    sleeps = []
    c, calls = client([httpx.Response(429, headers={"Retry-After": "2"}), httpx.Response(200, json={"ok": 1})], sleeps)
    assert c.get_json("http://h/x") == {"ok": 1}
    assert calls["n"] == 2 and sleeps == [2.0] and c.retries_used == 1


def test_5xx_and_timeouts_are_retried_with_growing_delay():
    sleeps = []
    c, calls = client([httpx.Response(503), httpx.ConnectTimeout("slow"), httpx.Response(200, json={"a": 1})], sleeps)
    assert c.get_json("http://h/x") == {"a": 1}
    assert calls["n"] == 3 and sleeps == [0.5, 1.0]


def test_retries_are_bounded_and_end_in_an_error():
    sleeps = []
    c, calls = client([httpx.Response(429)], sleeps, max_retries=2)
    with pytest.raises(HorizonError, match="HTTP 429.*after 2 retries"):
        c.get_json("http://h/x")
    assert calls["n"] == 3 and len(sleeps) == 2


def test_wait_is_capped():
    sleeps = []
    c, _ = client([httpx.Response(429, headers={"Retry-After": "3600"}), httpx.Response(200, json={})], sleeps)
    c.get_json("http://h/x")
    assert sleeps == [10.0]


@pytest.mark.parametrize("status", [400, 404])
def test_client_errors_are_not_retried(status):
    sleeps = []
    c, calls = client([httpx.Response(status)], sleeps)
    with pytest.raises(HorizonError):
        c.get_json("http://h/x")
    assert calls["n"] == 1 and sleeps == []


def test_bad_json_is_not_retried():
    sleeps = []
    c, calls = client([httpx.Response(200, content=b"not json")], sleeps)
    with pytest.raises(HorizonError):
        c.get_json("http://h/x")
    assert calls["n"] == 1


def test_http_date_retry_after_falls_back_to_backoff():
    sleeps = []
    c, _ = client([httpx.Response(429, headers={"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}), httpx.Response(200, json={})], sleeps)
    c.get_json("http://h/x")
    assert sleeps == [0.5]
