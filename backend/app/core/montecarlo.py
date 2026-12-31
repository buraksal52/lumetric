"""Monte Carlo cost ranges (MODEL-10).

Draws parameter values from stated uniform distributions with a recorded seed and re-evaluates the stored scenario
through the same sensitivity mechanism as every other variation. The same seed, sample count and distributions always
give the same result: the generator is a private ``random.Random(seed)`` and every draw is an integer on a fixed grid
(no floating point enters a cost).

The output is a range of model estimates under the stated distributions. The distributions are example ranges, not
market data, and a percentile is not a probability that an attack costs that much. It is not a proven minimum.
"""
from __future__ import annotations

import random
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.core.profiles import PRESETS
from app.core.scenarios.result import ScenarioResult
from app.core.sensitivity import run_sensitivity

MC_VERSION = "1.0"
DEFAULT_SAMPLES = 1000
MAX_SAMPLES = 5000
RATE_GRID = 10_000     # annual rate drawn on a 0.0001 grid
PERCENTILES = (5, 25, 50, 75, 95)
STATEMENT = ("A range of model estimates when the listed parameters vary uniformly between the stated bounds. The bounds "
             "are example assumptions, not market data; a percentile is not a probability and the range is not a proven "
             "minimum or maximum cost.")
INT_PARAMS = ("base_fee_stroops_per_operation", "account_acquisition_stroops_per_account", "other_nonrecoverable_stroops",
              "external_service_stroops")
RATE_PARAMS = ("annual_opportunity_rate",)


def default_distributions() -> dict[str, dict[str, str]]:
    """Bounds spanned by the low and high attacker-profile presets (MODEL-08), so the range matches the profile table."""
    lo, hi = PRESETS[0]["changes"], PRESETS[-1]["changes"]
    out: dict[str, dict[str, str]] = {}
    for name in ("annual_opportunity_rate", "account_acquisition_stroops_per_account"):
        out[name] = {"kind": "uniform", "low": str(lo[name]), "high": str(hi[name])}
    out["base_fee_stroops_per_operation"] = {"kind": "uniform", "low": "100", "high": str(hi["base_fee_stroops_per_operation"])}
    return out


def _bounds(name: str, spec: dict[str, Any]) -> tuple[Decimal, Decimal]:
    if spec.get("kind", "uniform") != "uniform":
        raise ValueError(f"{name}: only the 'uniform' distribution is supported")
    try:
        low, high = Decimal(str(spec["low"])), Decimal(str(spec["high"]))
    except Exception as e:
        raise ValueError(f"{name}: 'low' and 'high' must be numbers") from e
    if not (low.is_finite() and high.is_finite()) or low < 0 or high < low:
        raise ValueError(f"{name}: need 0 <= low <= high")
    if name in INT_PARAMS and (low != low.to_integral_value() or high != high.to_integral_value()):
        raise ValueError(f"{name}: bounds must be whole numbers")
    return low, high


def _draw(rng: random.Random, name: str, low: Decimal, high: Decimal) -> Any:
    if name in INT_PARAMS:
        return rng.randint(int(low), int(high))
    step = rng.randint(0, RATE_GRID)
    return (low + (high - low) * Decimal(step) / Decimal(RATE_GRID)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def _percentile(sorted_values: list[int], p: int) -> int:
    """Nearest-rank percentile on integers (deterministic, no interpolation)."""
    n = len(sorted_values)
    rank = max(1, -(-p * n // 100))
    return sorted_values[rank - 1]


def run_monte_carlo(original: ScenarioResult, distributions: dict[str, dict[str, Any]] | None = None,
                    seed: int = 0, samples: int = DEFAULT_SAMPLES) -> dict[str, Any]:
    if not 1 <= samples <= MAX_SAMPLES:
        raise ValueError(f"samples must be between 1 and {MAX_SAMPLES}")
    dists = distributions if distributions else default_distributions()
    if not dists:
        raise ValueError("at least one distribution is required")
    allowed = (*INT_PARAMS, *RATE_PARAMS)
    bounds: dict[str, tuple[Decimal, Decimal]] = {}
    for name, spec in dists.items():
        if name not in allowed:
            raise ValueError(f"{name}: not a parameter that can be sampled (allowed: {', '.join(allowed)})")
        bounds[name] = _bounds(name, spec)

    rng = random.Random(seed)
    names = sorted(bounds)           # fixed draw order so the seed means the same thing every time
    totals: list[int] = []
    unavailable = 0
    for _ in range(samples):
        changes = {n: _draw(rng, n, *bounds[n]) for n in names}
        total = run_sensitivity(original, changes).new.estimated_total_stroops
        if total is None:
            unavailable += 1
        else:
            totals.append(total)
    totals.sort()
    recorded = {n: {"kind": "uniform", "low": str(bounds[n][0]), "high": str(bounds[n][1])} for n in names}
    out: dict[str, Any] = {
        "version": MC_VERSION, "scenario": original.scenario, "scenario_version": original.scenario_version,
        "seed": seed, "samples": samples, "samples_with_estimate": len(totals), "samples_without_estimate": unavailable,
        "distributions": recorded, "draw_order": names, "random_source": "python random.Random(seed), integer draws only",
        "unit": original.unit, "original_total_stroops": original.estimated_total_stroops,
        "data_coverage": original.data_coverage.value, "statement": STATEMENT,
        "notes": ["Parameters not listed keep the stored scenario's values.",
                  "Same seed, sample count and distributions give the same result."],
    }
    if totals:
        out.update({"min_stroops": totals[0], "max_stroops": totals[-1],
                    "mean_stroops": int((Decimal(sum(totals)) / Decimal(len(totals))).quantize(Decimal(1), rounding=ROUND_HALF_UP)),
                    "percentiles": {f"p{p}": _percentile(totals, p) for p in PERCENTILES}})
    else:
        out.update({"min_stroops": None, "max_stroops": None, "mean_stroops": None, "percentiles": None})
        out["notes"].append("No sample produced an estimate (missing inputs that the distributions do not cover).")
    return out
