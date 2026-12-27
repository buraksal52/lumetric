"""Normalized data models (DATA-01).

Conventions:
- Period is UTC ``[start, end)``: start inclusive, end exclusive. Naive datetimes are rejected.
- Money is stored as integer stroops (1 unit = 10**7 stroops); no floats anywhere.
- An address is an on-chain account identifier, not a person.
- Fields the source did not provide are recorded in ``unknown_fields``, never filled in.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from stellar_sdk import StrKey

STROOPS_PER_UNIT = 10**7


class Network(str, Enum):
    TESTNET = "testnet"
    PUBLIC = "public"


class AssetType(str, Enum):
    NATIVE = "native"
    ALPHANUM4 = "credit_alphanum4"
    ALPHANUM12 = "credit_alphanum12"


def _check_account(v: str) -> str:
    if not StrKey.is_valid_ed25519_public_key(v):
        raise ValueError("not a valid Stellar G... account address")
    return v


def parse_amount_stroops(value: str) -> int:
    """Parse a Horizon decimal string exactly into integer stroops (max 7 decimals, non-negative)."""
    try:
        d = Decimal(value)
    except (InvalidOperation, TypeError) as e:
        raise ValueError(f"invalid amount: {value!r}") from e
    if not d.is_finite() or d < 0:
        raise ValueError(f"amount must be finite and non-negative: {value!r}")
    scaled = d * STROOPS_PER_UNIT
    if scaled != scaled.to_integral_value():
        raise ValueError(f"amount has more than 7 decimal places: {value!r}")
    return int(scaled)


def format_stroops(stroops: int) -> str:
    """Exact 7-decimal string for integer stroops."""
    whole, frac = divmod(stroops, STROOPS_PER_UNIT)
    return f"{whole}.{frac:07d}"


class Asset(BaseModel):
    """Native asset, or an issued asset identified by code + issuer."""

    model_config = ConfigDict(frozen=True)

    type: AssetType
    code: str | None = None
    issuer: str | None = None

    @model_validator(mode="after")
    def _consistent(self) -> "Asset":
        if self.type is AssetType.NATIVE:
            if self.code is not None or self.issuer is not None:
                raise ValueError("native asset must not have code or issuer")
            return self
        if not self.code or not self.code.isalnum() or not self.code.isascii():
            raise ValueError("issued asset code must be 1-12 ASCII alphanumeric characters")
        n = len(self.code)
        if self.type is AssetType.ALPHANUM4 and not 1 <= n <= 4:
            raise ValueError("credit_alphanum4 code must be 1-4 characters")
        if self.type is AssetType.ALPHANUM12 and not 5 <= n <= 12:
            raise ValueError("credit_alphanum12 code must be 5-12 characters")
        if self.issuer is None:
            raise ValueError("issued asset requires an issuer")
        _check_account(self.issuer)
        return self

    @property
    def key(self) -> str:
        """Stable identity: 'native' or 'CODE:ISSUER'. Same code with another issuer is a different asset."""
        return "native" if self.type is AssetType.NATIVE else f"{self.code}:{self.issuer}"

    @classmethod
    def native(cls) -> "Asset":
        return cls(type=AssetType.NATIVE)

    @classmethod
    def issued(cls, code: str, issuer: str) -> "Asset":
        t = AssetType.ALPHANUM4 if len(code) <= 4 else AssetType.ALPHANUM12
        return cls(type=t, code=code, issuer=issuer)


def _require_utc(v: datetime) -> datetime:
    if v.tzinfo is None or v.utcoffset() is None:
        raise ValueError("datetime must be timezone-aware (UTC)")
    return v.astimezone(timezone.utc)


class Period(BaseModel):
    """UTC half-open interval [start, end)."""

    model_config = ConfigDict(frozen=True)

    start: datetime
    end: datetime

    _utc = field_validator("start", "end")(_require_utc)

    @model_validator(mode="after")
    def _ordered(self) -> "Period":
        if self.start >= self.end:
            raise ValueError("period start must be before end")
        return self

    def contains(self, t: datetime) -> bool:
        t = _require_utc(t)
        return self.start <= t < self.end


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    network: Network
    target: str
    period: Period
    asset: Asset

    _target = field_validator("target")(_check_account)


class PaymentOperation(BaseModel):
    """One classic ``payment`` operation as observed from the source.

    Fee fields come from the parent transaction (not the payment record) and are optional;
    when not fetched they are listed in ``unknown_fields`` rather than defaulted.
    """

    model_config = ConfigDict(frozen=True)

    operation_id: str
    transaction_hash: str
    transaction_successful: bool
    created_at: datetime
    payer: str = Field(description="'from' account address (an account, not a person)")
    recipient: str
    asset: Asset
    amount_stroops: int = Field(ge=0)
    source_url: str | None = None
    fee_account: str | None = None
    fee_charged_stroops: int | None = Field(default=None, ge=0)
    unknown_fields: tuple[str, ...] = ()

    _utc = field_validator("created_at")(_require_utc)
    _payer = field_validator("payer", "recipient")(_check_account)

    @property
    def amount(self) -> str:
        return format_stroops(self.amount_stroops)

    @classmethod
    def from_horizon(cls, rec: dict) -> "PaymentOperation":
        """Normalize a Horizon ``payment`` record. Raises ValueError for other operation types."""
        if rec.get("type") != "payment":
            raise ValueError(f"unsupported operation type: {rec.get('type')!r}")
        at = rec["asset_type"]
        asset = Asset.native() if at == "native" else Asset(
            type=AssetType(at), code=rec.get("asset_code"), issuer=rec.get("asset_issuer"))
        created = datetime.fromisoformat(rec["created_at"].replace("Z", "+00:00"))
        unknown = ("fee_account", "fee_charged_stroops")
        return cls(
            operation_id=rec["id"], transaction_hash=rec["transaction_hash"],
            transaction_successful=rec["transaction_successful"], created_at=created,
            payer=rec["from"], recipient=rec["to"], asset=asset,
            amount_stroops=parse_amount_stroops(rec["amount"]),
            source_url=rec.get("_links", {}).get("self", {}).get("href"),
            unknown_fields=unknown,
        )


class Coverage(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    FAILED = "failed"


class CoverageDetail(BaseModel):
    """Structured collection facts (COV-01). Observed data only; no scenario assumptions."""

    model_config = ConfigDict(frozen=True)

    requested_start: datetime
    requested_end: datetime
    stop_reason: str = Field(description="reached_period_start | feed_exhausted | page_cap | source_error | not_started")
    newest_record_at: datetime | None = Field(default=None, description="newest created_at among all feed records seen (any type)")
    oldest_record_at: datetime | None = Field(default=None, description="oldest created_at among all feed records seen (any type)")
    page_limit: int
    max_pages: int
    errors: tuple[str, ...] = ()


class DataQuality(BaseModel):
    """What was actually collected, and what is missing or unsupported."""

    source: str
    coverage: Coverage
    pages_fetched: int = Field(ge=0)
    records_seen: int = Field(ge=0)
    partial_reasons: tuple[str, ...] = ()
    unknown_fields: tuple[str, ...] = ()
    unsupported: tuple[str, ...] = ()
    detail: CoverageDetail | None = None

    @model_validator(mode="after")
    def _reasons(self) -> "DataQuality":
        if self.coverage is not Coverage.COMPLETE and not self.partial_reasons:
            raise ValueError("partial or failed coverage requires at least one reason")
        return self
