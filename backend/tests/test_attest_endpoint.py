from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient
from stellar_sdk import Account, Keypair

from app.main import create_app
from app.storage.repository import InMemoryRepository
from tests.test_api import BASE, BODY, make_fetch

KP = Keypair.random()
CID = "CBJ7DIPD43F6EBEDR7BGD5VSFZUBUQB5FZKXHFDPTRJIPDAR2WZAIB3G"
TOKEN = "test-token-123"
POLICY = "07" * 32


class FakeTx:
    def sign(self, kp):
        self.signed_by = kp.public_key


class FakeSoroban:
    def __init__(self, sim_error=None, final="SUCCESS"):
        self.sim_error, self.final, self.sent = sim_error, final, []

    def load_account(self, pk):
        return Account(pk, 1)

    def prepare_transaction(self, tx):
        if self.sim_error:
            raise RuntimeError(self.sim_error)
        return FakeTx()

    def send_transaction(self, tx):
        self.sent.append(tx)
        return NS(status=NS(name="PENDING"), hash="a" * 64)

    def get_transaction(self, h):
        return NS(status=NS(name=self.final))


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("ATTEST_API_TOKEN", TOKEN)
    monkeypatch.setenv("ATTESTOR_SECRET_KEY", KP.secret)
    monkeypatch.setenv("REWARD_GATE_CONTRACT_ID", CID)


def make(fetch=None, soroban=None):
    soroban = soroban or FakeSoroban()
    app = create_app(repo=InMemoryRepository(), fetch_factory=lambda n: ((fetch or make_fetch()), BASE), soroban_factory=lambda url: soroban)
    c = TestClient(app)
    return c, c.post("/analyses", json=BODY).json()["id"], soroban


def post(c, aid, token=TOKEN, camp=1, **over):
    h = {"Authorization": f"Bearer {token}"} if token else {}
    body = {"analysis_id": aid, "policy_hash": POLICY, "expires_at": 4_000_000_000, **over}
    return c.post(f"/campaigns/{camp}/attest", json=body, headers=h)


def test_valid_attestation_is_submitted_and_reports_tx(env):
    c, aid, sor = make()
    r = post(c, aid)
    assert r.status_code == 200
    j = r.json()
    assert j["tx_hash"] == "a" * 64 and j["unit"] == "XLM_STROOPS" and j["cost_stroops"] > 0 and len(sor.sent) == 1
    assert KP.secret not in r.text


def test_disabled_without_configuration(monkeypatch):
    for k in ("ATTEST_API_TOKEN", "ATTESTOR_SECRET_KEY", "REWARD_GATE_CONTRACT_ID"):
        monkeypatch.delenv(k, raising=False)
    c, aid, _ = make()
    assert post(c, aid).status_code == 503


def test_unauthorized_calls_rejected_and_nothing_sent(env):
    c, aid, sor = make()
    assert post(c, aid, token=None).status_code == 401
    assert post(c, aid, token="wrong").status_code == 401
    assert sor.sent == []


def test_partial_and_failed_and_unknown_analyses_never_submit(env):
    c, aid, sor = make(fetch=make_fetch(fail_after_first=True))     # partial
    r = post(c, aid)
    assert r.status_code == 422 and "refused" in r.json()["detail"]
    c2, aid2, sor2 = make(fetch=make_fetch(fail_payments="Horizon 404"))   # failed
    assert post(c2, aid2).status_code in (409, 422)
    assert post(c, "nope").status_code == 404
    assert sor.sent == [] and sor2.sent == []


def test_missing_inputs_scenario_is_refused(env):
    app = create_app(repo=InMemoryRepository(), fetch_factory=lambda n: (make_fetch(), BASE), soroban_factory=lambda u: FakeSoroban())
    c = TestClient(app)
    aid = c.post("/analyses", json=dict(BODY, costs={})).json()["id"]
    assert post(c, aid).status_code == 422


def test_tampered_stored_result_is_not_attested(env):
    c, aid, sor = make()
    rec = c.app.state.repo.get(aid)
    # attestation is built from a fresh evidence of the stored record, so tampering must break verification only if hash is wrong;
    # here we check the guard directly: a doc whose content differs from its hash is refused
    from app.core.evidence import build_evidence
    from app.stellar.contract_client import AttestationRefused, attestation_from_evidence
    from app.core.evidence import verify_evidence
    ev = build_evidence(rec)
    ev["scenario"]["result"]["estimated_total_stroops"] = 1
    with pytest.raises(AttestationRefused):
        attestation_from_evidence(ev, 1, POLICY, 4_000_000_000, verify_evidence)


def test_contract_errors_are_errors_not_success(env):
    c, aid, _ = make(soroban=FakeSoroban(sim_error="HostError: Error(Contract, #4)"))
    r = post(c, aid)
    assert r.status_code == 502 and r.json()["detail"]["stage"] == "simulate" and "#4" in r.json()["detail"]["error"]
    c2, aid2, _ = make(soroban=FakeSoroban(final="FAILED"))
    r2 = post(c2, aid2)
    assert r2.status_code == 502 and r2.json()["detail"]["stage"] == "failed" and r2.json()["detail"]["tx_hash"] == "a" * 64


def test_bad_inputs_and_bad_key(env, monkeypatch):
    c, aid, _ = make()
    assert post(c, aid, policy_hash="zz").status_code == 422
    assert post(c, aid, expires_at=0).status_code == 422
    monkeypatch.setenv("ATTESTOR_SECRET_KEY", "not-a-key")
    r = post(c, aid)
    assert r.status_code == 503 and "not-a-key" not in r.text
