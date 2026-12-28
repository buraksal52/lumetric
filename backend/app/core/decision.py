"""Decision summary card (REPORT-04).

Pure function: stored scenario result + a reward the user states + an editable EXAMPLE policy -> a card. Decision
support, not a fraud verdict. The thresholds are an example policy, not a scientific limit; the policy and the inputs
are returned in the card so they are recorded in the evidence. No floats: money is integer stroops, ratios are strings.

Terms (ratio = estimated total / reward, both in XLM stroops):
  within_policy   ratio >= acceptable_ratio
  caution         caution_ratio <= ratio < acceptable_ratio
  outside_policy  ratio < caution_ratio
  cannot_decide   the estimate is missing or partial, the data collection was not complete, the reward is not
                  usable, or a conversion that the result depends on is not from a market source. No band, no colour.
Net margin = reward - estimate (same unit, signed). "Supported reward ceiling" = estimate / acceptable_ratio, the
highest reward for which the ratio stays at or above the policy's acceptable ratio.
"""
from __future__ import annotations

from decimal import ROUND_FLOOR, ROUND_HALF_UP, Decimal
from typing import Any

DECISION_VERSION = "1.0"
STROOPS = Decimal(10_000_000)
DEFAULT_POLICY = {"acceptable_ratio": "1", "caution_ratio": "0.5"}
POLICY_NOTE = ("Example policy: the thresholds are editable defaults chosen for illustration, not a scientific limit, "
               "and not advice on what reward is safe.")
LIMITS = [
    "This card is decision support, not a fraud verdict.",
    "The estimate is the modeled cost of one defined plan under stated assumptions; it is not a proven minimum.",
    "Net margin is under stated assumptions only; it is not a certain profit or loss.",
    "On Stellar the transaction fees are small, so the estimate is mostly fees plus capital cost. It is the reward size, "
    "not the fee level, that drives the ratio.",
]
BANDS = ("within_policy", "caution", "outside_policy", "cannot_decide")


class DecisionError(ValueError):
    pass


def normalize_policy(policy: dict[str, Any] | None) -> dict[str, str]:
    p = {**DEFAULT_POLICY, **{k: str(v) for k, v in (policy or {}).items() if v is not None}}
    try:
        acc, cau = Decimal(p["acceptable_ratio"]), Decimal(p["caution_ratio"])
    except Exception as e:
        raise DecisionError("thresholds must be decimal numbers") from e
    if not (Decimal(0) < cau <= acc <= Decimal(1000)):
        raise DecisionError("thresholds must satisfy 0 < caution_ratio <= acceptable_ratio <= 1000")
    return {"acceptable_ratio": format(acc.normalize(), "f"), "caution_ratio": format(cau.normalize(), "f")}


def _stroops(amount: Decimal) -> int | None:
    scaled = amount * STROOPS
    return int(scaled) if scaled == scaled.to_integral_value() else None


def _pct(ratio: Decimal) -> str:
    return f"{(ratio * 100).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)}%"


def build_decision(result: dict[str, Any] | None, reward_amount: str | Decimal, reward_unit: str = "XLM",
                   xlm_per_unit: str | Decimal | None = None, policy: dict[str, Any] | None = None) -> dict[str, Any]:
    pol = normalize_policy(policy)
    acc, cau = Decimal(pol["acceptable_ratio"]), Decimal(pol["caution_ratio"])
    res = result or {}
    sc = res.get("scenario")
    quality = res.get("data_quality") or {}
    unit = (reward_unit or "").strip() or "XLM"
    amount = Decimal(str(reward_amount))
    rate = None if xlm_per_unit in (None, "") else Decimal(str(xlm_per_unit))
    is_xlm = unit.upper() == "XLM"

    reasons: list[str] = []
    estimate = None if sc is None else sc.get("estimated_total_stroops")
    if sc is None:
        reasons.append("There is no scenario result, so there is no estimate.")
    elif estimate is None:
        reasons.append("The estimate is missing: " + (", ".join(sc.get("missing_inputs") or []) or "required inputs") + ".")
    elif sc.get("status") != "complete":
        reasons.append(f"The scenario result is {sc.get('status')}, not complete.")
    if quality.get("coverage") not in (None, "complete"):
        reasons.append(f"The data collection is {quality.get('coverage')}, not complete.")
    elif sc is not None and not quality:
        reasons.append("There is no data-quality record for this analysis.")
    conv = ((sc or {}).get("cost_parameters") or {}).get("conversion")
    if conv and conv.get("origin") != "market_source":
        reasons.append("The scenario's conversion rate is entered by hand (origin: " + str(conv.get("origin")) + "), not from a market source.")

    reward_stroops = None
    unit_note = None
    if amount <= 0:
        reasons.append("The reward must be greater than zero.")
    else:
        base = _stroops(amount)
        if base is None:
            reasons.append("The reward has more than 7 decimals.")
        elif is_xlm:
            reward_stroops = base
        elif rate is None or rate <= 0:
            reasons.append(f"No XLM-per-1-{unit} rate was given; units are never mixed without a rate.")
        else:
            # A rate the user typed is never a verified price, so a reward in another unit gets no band.
            reasons.append(f"The reward unit {unit} is converted with a rate you entered ({rate} XLM per 1 {unit}); "
                           "it is not a verified market price.")
            unit_note = f"{rate} XLM per 1 {unit} (entered by hand)"
    card: dict[str, Any] = {
        "version": DECISION_VERSION,
        "policy": {**pol, "kind": "example_policy", "editable": True, "note": POLICY_NOTE},
        "inputs": {"reward_amount": format(amount, "f"), "reward_unit": unit, "xlm_per_unit": None if rate is None else format(rate, "f"),
                   "rate_origin": None if is_xlm or rate is None else "manual", "rate_note": unit_note},
        "estimate_stroops": estimate, "reward_xlm_stroops": None, "ratio": None, "ratio_percent": None,
        "net_margin_stroops": None, "supported_reward_ceiling_stroops": None,
        "band": "cannot_decide", "reasons": reasons, "limits": LIMITS,
    }
    if reasons or estimate is None or reward_stroops is None:
        card["summary"] = "Cannot decide: " + (reasons[0] if reasons else "the inputs are incomplete") + " No band is shown."
        return card

    ratio = (Decimal(estimate) / Decimal(reward_stroops))
    band = "within_policy" if ratio >= acc else "caution" if ratio >= cau else "outside_policy"
    margin = reward_stroops - estimate
    ceiling = int((Decimal(estimate) / acc).to_integral_value(rounding=ROUND_FLOOR))
    phrase = {"within_policy": f"at or above the policy's acceptable ratio of {_pct(acc)}",
              "caution": f"below the acceptable ratio of {_pct(acc)} but at or above the caution ratio of {_pct(cau)}",
              "outside_policy": f"below the caution ratio of {_pct(cau)}"}[band]
    card.update({
        "reward_xlm_stroops": reward_stroops, "ratio": format(ratio.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP), "f"),
        "ratio_percent": _pct(ratio), "net_margin_stroops": margin, "supported_reward_ceiling_stroops": ceiling, "band": band,
        "summary": (f"Under the stated assumptions the estimated cost of this one plan is {_pct(ratio)} of the reward, {phrase}. "
                    "This is decision support, not a fraud verdict."),
        "net_margin_statement": ("Under stated assumptions the reward is " + ("larger" if margin > 0 else "smaller" if margin < 0 else "equal to")
                                 + " than the estimated cost of this plan" + (f" by {abs(margin)} stroops" if margin else "") + "; this is not a certain profit."
                                 ).replace("equal to than", "equal to"),
    })
    return card
