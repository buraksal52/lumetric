"""Optional Soroban attestation endpoint (CONTRACT-04). Authorized integration only.

Configuration is read from the environment at request time and never logged or returned:
  ATTEST_API_TOKEN          bearer token the caller must present (endpoint disabled if unset)
  ATTESTOR_SECRET_KEY       the campaign attestor's secret key (endpoint disabled if unset)
  REWARD_GATE_CONTRACT_ID   deployed reward-gate contract
  SOROBAN_RPC_URL           defaults to the Testnet RPC
Nothing is submitted unless the stored evidence verifies and the analysis and scenario are complete.
Contract failures are returned as errors (502), never as success.
"""
from __future__ import annotations

import hmac
import os
import re

from fastapi import APIRouter, Header, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from stellar_sdk import Keypair

from app.core.evidence import EvidenceError, build_evidence, verify_evidence
from app.stellar.contract_client import AttestationRefused, ContractError, RewardGateClient, attestation_from_evidence

router = APIRouter(prefix="/campaigns", tags=["campaigns"])
DEFAULT_RPC = "https://soroban-testnet.stellar.org"


class AttestBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    analysis_id: str
    policy_hash: str = Field(description="64 hex characters; must equal the campaign's policy hash")
    expires_at: int = Field(gt=0, description="unix seconds; the attestation is rejected by the contract at or after this time")


def _config():
    token, secret, cid = os.environ.get("ATTEST_API_TOKEN"), os.environ.get("ATTESTOR_SECRET_KEY"), os.environ.get("REWARD_GATE_CONTRACT_ID")
    if not (token and secret and cid):
        raise HTTPException(status_code=503, detail="attestation is not configured on this server")
    return token, secret, cid


@router.post("/{campaign_id}/attest")
def attest(campaign_id: int, body: AttestBody, request: Request, authorization: str | None = Header(default=None)):
    token, secret, cid = _config()
    presented = (authorization or "").removeprefix("Bearer ").strip()
    if not presented or not hmac.compare_digest(presented.encode(), token.encode()):
        raise HTTPException(status_code=401, detail="missing or invalid bearer token")
    if campaign_id < 0 or not re.fullmatch(r"[0-9a-fA-F]{64}", body.policy_hash):
        raise HTTPException(status_code=422, detail="campaign id must be a non-negative integer and policy_hash 64 hex characters")
    rec = request.app.state.repo.get(body.analysis_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="analysis not found")
    if (rec.request or {}).get("network") != "testnet":
        raise HTTPException(status_code=422, detail="attestation refused: the contract flow is Testnet-only; this analysis was run on the public network (read-only)")
    try:
        evidence = build_evidence(rec)
        attestation = attestation_from_evidence(evidence, campaign_id, body.policy_hash, body.expires_at, verify_evidence)
    except EvidenceError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except AttestationRefused as e:
        raise HTTPException(status_code=422, detail=f"attestation refused: {e}") from e
    try:
        signer = Keypair.from_secret(secret)
    except Exception:  # noqa: BLE001 - never echo the key or the parser message
        raise HTTPException(status_code=503, detail="attestor key is not valid") from None
    server = request.app.state.soroban_factory(os.environ.get("SOROBAN_RPC_URL", DEFAULT_RPC))
    try:
        tx_hash = RewardGateClient(server, cid).attest(signer, attestation)
    except ContractError as e:
        raise HTTPException(status_code=502, detail={"error": str(e), "stage": e.stage, "tx_hash": e.tx_hash}) from e
    return {"campaign_id": campaign_id, "analysis_id": rec.id, "tx_hash": tx_hash, "cost_stroops": attestation["cost"],
            "unit": attestation["unit"], "evidence_hash": evidence["integrity"]["hash"],
            "note": "The contract trusts this attestor and does not verify history or the calculation."}
