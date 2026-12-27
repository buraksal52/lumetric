"""Python -> reward_gate contract calls on Soroban (CONTRACT-03).

Every failure (simulation error, rejected send, failed or timed-out transaction) raises ``ContractError``.
Nothing here returns a success value for a transaction that did not reach SUCCESS.
The signing secret is passed in by the caller and is never logged or stored by this module.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any, Callable

from stellar_sdk import Keypair, Network, TransactionBuilder, scval, xdr

COST_UNIT = "XLM_STROOPS"


class ContractError(Exception):
    """A contract call did not succeed. ``stage`` is one of: refused, simulate, send, wait, failed."""

    def __init__(self, message: str, stage: str, tx_hash: str | None = None):
        super().__init__(message)
        self.stage = stage
        self.tx_hash = tx_hash


class AttestationRefused(ContractError):
    def __init__(self, message: str):
        super().__init__(message, "refused")


def _unix(iso: str) -> int:
    d = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return int(d.timestamp())


def attestation_from_evidence(evidence: dict[str, Any], campaign_id: int, policy_hash_hex: str, expires_at: int,
                              verify: Callable[[dict[str, Any]], bool]) -> dict[str, Any]:
    """Build the attestation fields from a finished evidence document, or refuse.

    Refuses when: the hash does not match, the analysis or scenario is not ``complete``, there is no estimate, or the
    period/target are missing. Partial or failed data never becomes an attestation.
    """
    if not verify(evidence):
        raise AttestationRefused("evidence hash does not match its content")
    a = evidence.get("analysis") or {}
    if a.get("status") != "complete":
        raise AttestationRefused(f"analysis status is {a.get('status')!r}, not 'complete'")
    sc = evidence.get("scenario") or {}
    if sc.get("status") != "complete":
        raise AttestationRefused(f"scenario status is {sc.get('status')!r}, not 'complete'")
    total = (sc.get("result") or {}).get("estimated_total_stroops")
    if total is None:
        raise AttestationRefused("no estimated total in the evidence")
    inp = evidence.get("input") or {}
    if not all(inp.get(k) for k in ("target", "start", "end")):
        raise AttestationRefused("evidence input lacks target or period")
    return {
        "campaign_id": campaign_id,
        "target": inp["target"],
        "period_start": _unix(inp["start"]),
        "period_end": _unix(inp["end"]),
        "model_version": f"{sc['name']}@{sc['version']}",
        "policy_hash": bytes.fromhex(policy_hash_hex),
        "cost": int(total),
        "unit": COST_UNIT,
        "evidence_hash": bytes.fromhex(evidence["integrity"]["hash"]),
        "expires_at": expires_at,
    }


def _attestation_scval(a: dict[str, Any]) -> xdr.SCVal:
    return scval.to_struct({
        "campaign_id": scval.to_uint64(a["campaign_id"]),
        "target": scval.to_address(a["target"]),
        "period_start": scval.to_uint64(a["period_start"]),
        "period_end": scval.to_uint64(a["period_end"]),
        "model_version": scval.to_string(a["model_version"]),
        "policy_hash": scval.to_bytes(a["policy_hash"]),
        "cost": scval.to_int128(a["cost"]),
        "unit": scval.to_symbol(a["unit"]),
        "evidence_hash": scval.to_bytes(a["evidence_hash"]),
        "expires_at": scval.to_uint64(a["expires_at"]),
    })


class RewardGateClient:
    def __init__(self, server: Any, contract_id: str, passphrase: str = Network.TESTNET_NETWORK_PASSPHRASE,
                 poll_attempts: int = 30, poll_interval: float = 1.5, sleep: Callable[[float], None] = time.sleep):
        self.server, self.contract_id, self.passphrase = server, contract_id, passphrase
        self.poll_attempts, self.poll_interval, self._sleep = poll_attempts, poll_interval, sleep

    def invoke(self, signer: Keypair, function: str, args: list[xdr.SCVal]) -> str:
        """Submit one call and wait for it. Returns the transaction hash only if it ended SUCCESS."""
        try:
            acc = self.server.load_account(signer.public_key)
            tx = (TransactionBuilder(acc, self.passphrase, base_fee=100)
                  .append_invoke_contract_function_op(self.contract_id, function, args).set_timeout(60).build())
        except Exception as e:  # noqa: BLE001 - any source error must surface as a ContractError
            raise ContractError(f"could not build {function}: {e}", "simulate") from e
        try:
            tx = self.server.prepare_transaction(tx)  # simulation; a contract error (e.g. mismatch) fails here
        except Exception as e:  # noqa: BLE001
            detail = getattr(getattr(e, "simulate_transaction_response", None), "error", None) or str(e)
            raise ContractError(f"{function} rejected in simulation: {detail}", "simulate") from e
        tx.sign(signer)
        try:
            sent = self.server.send_transaction(tx)
        except Exception as e:  # noqa: BLE001
            raise ContractError(f"{function} could not be sent: {e}", "send") from e
        status = getattr(sent.status, "name", str(sent.status))
        if status not in ("PENDING", "DUPLICATE"):
            raise ContractError(f"{function} send status {status}", "send", getattr(sent, "hash", None))
        for _ in range(self.poll_attempts):
            r = self.server.get_transaction(sent.hash)
            st = r.status.name
            if st == "SUCCESS":
                return sent.hash
            if st == "FAILED":
                raise ContractError(f"{function} transaction failed on chain", "failed", sent.hash)
            self._sleep(self.poll_interval)
        raise ContractError(f"{function} not confirmed in time; outcome unknown", "wait", sent.hash)

    def attest(self, attestor: Keypair, attestation: dict[str, Any]) -> str:
        return self.invoke(attestor, "attest", [_attestation_scval(attestation)])

    def claim(self, beneficiary: Keypair, campaign_id: int) -> str:
        return self.invoke(beneficiary, "claim", [scval.to_uint64(campaign_id)])

    def refund(self, creator: Keypair, campaign_id: int) -> str:
        return self.invoke(creator, "refund", [scval.to_uint64(campaign_id)])
