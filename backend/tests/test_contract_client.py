from types import SimpleNamespace as NS

import pytest
from stellar_sdk import Account, Keypair

from app.core.evidence import verify_evidence
from app.stellar.contract_client import (AttestationRefused, ContractError, RewardGateClient,
                                          attestation_from_evidence, _attestation_scval)

KP = Keypair.random()


class FakeTx:
    def sign(self, kp):
        self.signed = True


class FakeServer:
    def __init__(self, simulate_err=None, send_status="PENDING", results=("SUCCESS",), send_err=None):
        self.simulate_err, self.send_status, self.results, self.send_err = simulate_err, send_status, list(results), send_err

    def load_account(self, pk):
        return Account(pk, 1)

    def prepare_transaction(self, tx):
        if self.simulate_err:
            raise RuntimeError(self.simulate_err)
        return FakeTx()

    def send_transaction(self, tx):
        if self.send_err:
            raise RuntimeError(self.send_err)
        return NS(status=NS(name=self.send_status), hash="h" * 64)

    def get_transaction(self, h):
        return NS(status=NS(name=self.results.pop(0) if len(self.results) > 1 else self.results[0]))


CID = "CCWT6TJKA6OWTYKIFL6TCKFGAFQZPGFG2M5434RZ67ZYFFK4EEK64HXB"


def client(**kw):
    return RewardGateClient(FakeServer(**kw), CID, poll_attempts=3, sleep=lambda s: None)


def test_success_returns_hash():
    assert client().claim(KP, 1) == "h" * 64


def test_simulation_error_is_not_success():
    with pytest.raises(ContractError) as e:
        client(simulate_err="HostError: Error(Contract, #4)").attest(KP, ATT)
    assert e.value.stage == "simulate" and "#4" in str(e.value)


def test_send_error_and_rejected_status_are_errors():
    with pytest.raises(ContractError) as e:
        client(send_err="boom").claim(KP, 1)
    assert e.value.stage == "send"
    with pytest.raises(ContractError) as e:
        client(send_status="ERROR").claim(KP, 1)
    assert e.value.stage == "send"


def test_failed_transaction_is_error_with_hash():
    with pytest.raises(ContractError) as e:
        client(results=("NOT_FOUND", "FAILED")).refund(KP, 1)
    assert e.value.stage == "failed" and e.value.tx_hash == "h" * 64


def test_timeout_is_error_not_success():
    with pytest.raises(ContractError) as e:
        client(results=("NOT_FOUND",)).claim(KP, 1)
    assert e.value.stage == "wait"


ATT = {"campaign_id": 1, "target": Keypair.random().public_key, "period_start": 10, "period_end": 20,
       "model_version": "controlled_target@0.1.0", "policy_hash": b"\x07" * 32, "cost": 5000,
       "unit": "XLM_STROOPS", "evidence_hash": b"\x09" * 32, "expires_at": 99}


def test_attestation_scval_builds():
    assert _attestation_scval(ATT) is not None


def _evidence(**over):
    from app.core.evidence import compute_hash
    doc = {"analysis": {"status": "complete"}, "input": {"target": ATT["target"], "start": "2026-12-01T00:00:00Z", "end": "2026-12-02T00:00:00Z"},
           "scenario": {"status": "complete", "name": "controlled_target", "version": "0.1.0",
                        "result": {"estimated_total_stroops": 73918}}}
    for k, v in over.items():
        doc[k] = v
    doc["integrity"] = {"algorithm": "sha256", "canonicalization": "x", "hash": compute_hash(doc)}
    return doc


def test_attestation_from_complete_evidence():
    a = attestation_from_evidence(_evidence(), 7, "07" * 32, 123, verify_evidence)
    assert a["cost"] == 73918 and a["model_version"] == "controlled_target@0.1.0"
    assert a["period_end"] - a["period_start"] == 86400 and a["unit"] == "XLM_STROOPS"


def test_attestation_refused_for_partial_failed_tampered_or_missing_estimate():
    for bad in (_evidence(analysis={"status": "partial"}),
                _evidence(analysis={"status": "failed"}),
                _evidence(scenario={"status": "missing_inputs", "name": "x", "version": "1", "result": {"estimated_total_stroops": None}}),
                _evidence(scenario={"status": "complete", "name": "x", "version": "1", "result": {"estimated_total_stroops": None}})):
        with pytest.raises(AttestationRefused):
            attestation_from_evidence(bad, 1, "07" * 32, 1, verify_evidence)
    tampered = _evidence()
    tampered["scenario"]["result"]["estimated_total_stroops"] = 1
    with pytest.raises(AttestationRefused):
        attestation_from_evidence(tampered, 1, "07" * 32, 1, verify_evidence)
