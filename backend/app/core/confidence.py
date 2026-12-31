"""Estimate support (REPORT-06; shown to users as Strong / Moderate / Limited, stored as High / Medium / Low).

A rule-based label for how well the ESTIMATE is supported by the stored result. It is not the probability of fraud, not a
statistical confidence level or interval, not a guarantee of accuracy and not a statement about the observed activity. Pure function of the stored result; the rules and their
thresholds are recorded in the output with ``CONFIDENCE_VERSION``.

Each factor can only LOWER the label (it sets a cap); the label is the lowest cap that applies:
  Low     no scenario or no estimate (missing inputs); data collection failed; 4 or more assumed parameters (all three
          optional cost amounts and a hand-entered conversion rate)
  Medium  data coverage partial; scenario result not complete; feasibility not validated on a network;
          at least one assumed parameter; a hand-entered conversion rate
  High    none of the above
So partial data is never High, and ``feasibility_validated = false`` caps the label at Medium.
"""
from __future__ import annotations

from typing import Any

CONFIDENCE_VERSION = "1.2"
LEVELS = ("Low", "Medium", "High")
SUPPORT = {"High": "Strong", "Medium": "Moderate", "Low": "Limited"}   # display names; the stored codes stay High / Medium / Low
RULES = {"assumed_parameters_for_medium": 1, "assumed_parameters_for_low": 4}
OPTIONAL_PARAMETERS = ("other_nonrecoverable_stroops", "external_service_stroops", "account_acquisition_stroops_per_account")
STATEMENT = ("Estimate support is a rule-based summary of how well the collected data and the stated parameters support the estimate "
             "(Strong, Moderate or Limited). It is not a probability of fraud, not a statistical confidence level or interval, "
             "not a guarantee that the estimate is accurate or that the plan would work, and not a verdict about the observed activity.")


def _lower(level: str, cap: str) -> str:
    return LEVELS[min(LEVELS.index(level), LEVELS.index(cap))]


def derive_confidence(result: dict[str, Any] | None) -> dict[str, Any]:
    res = result or {}
    sc = res.get("scenario")
    quality = res.get("data_quality") or {}
    coverage = quality.get("coverage")
    reasons: list[dict[str, str]] = []
    level = "High"

    def cap(cap_level: str, code: str, text: str) -> None:
        nonlocal level
        level = _lower(level, cap_level)
        reasons.append({"code": code, "caps_at": cap_level, "text": text})

    factors: dict[str, Any] = {"coverage": coverage, "scenario_status": None, "estimate_present": False, "missing_inputs": [],
                               "assumed_parameters": [], "conversion_origin": None, "feasibility_validated": None}
    if sc is None:
        cap("Low", "no_scenario", "There is no scenario result, so there is no estimate to support.")
    else:
        factors["scenario_status"] = sc.get("status")
        factors["estimate_present"] = sc.get("estimated_total_stroops") is not None
        factors["missing_inputs"] = list(sc.get("missing_inputs") or [])
        factors["feasibility_validated"] = sc.get("feasibility_validated")
        if not factors["estimate_present"]:
            cap("Low", "estimate_missing", "No estimate is reported: " + (", ".join(factors["missing_inputs"]) or "required inputs") + " missing.")
        elif sc.get("status") != "complete":
            cap("Medium", "scenario_not_complete", f"The scenario result is {sc.get('status')}, not complete.")
        cp = sc.get("cost_parameters") or {}
        assumed = [k.replace("_stroops_per_account", "").removesuffix("_stroops") for k in OPTIONAL_PARAMETERS if cp.get(k) is None]
        conv = cp.get("conversion")
        if conv:
            factors["conversion_origin"] = conv.get("origin")
            if conv.get("origin") != "market_source":
                assumed.append("conversion_rate")
                cap("Medium", "conversion_by_hand", "The conversion rate was entered by hand, not taken from a market source.")
        factors["assumed_parameters"] = assumed
        if len(assumed) >= RULES["assumed_parameters_for_low"]:
            cap("Low", "many_assumed_parameters", f"{len(assumed)} parameters are assumed or not provided: {', '.join(assumed)}.")
        elif len(assumed) >= RULES["assumed_parameters_for_medium"]:
            cap("Medium", "assumed_parameters", f"{len(assumed)} parameter(s) are assumed or not provided: {', '.join(assumed)}. Zero is a disclosed assumption, not a known cost.")
        if sc.get("feasibility_validated") is not True:
            cap("Medium", "feasibility_not_validated", "The plan's feasibility was not validated on a network for these conditions.")
    if coverage == "failed":
        cap("Low", "data_failed", "The data collection failed.")
    elif coverage is not None and coverage != "complete":
        cap("Medium", "data_partial", f"The data coverage is {coverage}, not complete.")
    elif coverage is None and sc is not None:
        cap("Medium", "no_data_quality", "There is no data-quality record for this analysis.")
    return {"version": CONFIDENCE_VERSION, "label": level, "support": SUPPORT[level], "reasons": reasons, "factors": factors, "rules": RULES, "statement": STATEMENT}
