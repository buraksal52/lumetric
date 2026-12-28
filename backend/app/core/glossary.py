"""Metric glossary (REPORT-03).

One versioned, static document. For every metric the report shows: what it measures, how it is calculated, how to read
it, and what it does NOT mean. It is embedded in the evidence JSON (so the evidence hash changes with the version or
any wording) and served at ``GET /glossary`` for the dashboard's "?" panels.

Wording rule: ``measures``, ``calculated`` and ``read`` describe the metric; every limit and every disclaimer lives in
``not_mean``. No entry claims fraud, a real user count, a proven minimum, or a safety guarantee. Bump
``GLOSSARY_VERSION`` whenever any text changes.
"""
from __future__ import annotations

from typing import Any

GLOSSARY_VERSION = "1.5"

FIELDS = ("label", "measures", "calculated", "read", "not_mean")


def _e(label: str, measures: str, calculated: str, read: str, not_mean: str) -> dict[str, str]:
    return {"label": label, "measures": measures, "calculated": calculated, "read": read, "not_mean": not_mean}


ENTRIES: dict[str, dict[str, str]] = {
    "volume": _e(
        "Volume",
        "The sum of classic payment amounts received by the target address in the selected asset and period.",
        "Sum of the amounts of the counted payment operations, in stroops (1 XLM = 10,000,000 stroops), shown in the asset's unit.",
        "A larger number means more value was received through counted payments in that period.",
        "It does not include other operation types, contract activity or other assets, and a partial collection can understate it. "
        "It is not revenue, not a count of customers, and not evidence that the volume is organic or artificial.",
    ),
    "payment_count": _e(
        "Payments",
        "The number of counted payment operations received by the target in the period.",
        "Count of payment operations after exclusions and removal of duplicate records.",
        "Compare it with the volume to see whether activity is many small payments or a few large ones.",
        "One operation is not one purchase or one person. Operations outside the supported types are not counted, and a "
        "partial collection can understate it.",
    ),
    "unique_payers": _e(
        "Payer addresses",
        "The number of distinct source addresses among the counted payments.",
        "Count of distinct payer addresses over the whole period (not the sum of the daily counts).",
        "A higher number means the payments came from more separate addresses.",
        "It is a count of addresses, not of people or independent parties: one person can control many addresses and "
        "one address can be shared. It does not show who controls an address.",
    ),
    "self_payments": _e(
        "Self-payments",
        "The number of counted payments whose payer is the target address itself.",
        "Count of counted payments where the source address equals the target.",
        "It shows how much of the counted activity starts at the target itself.",
        "It is a descriptive count only. A self-payment can have ordinary operational reasons, and the count says "
        "nothing about payments routed through other addresses.",
    ),
    "daily_series": _e(
        "Day-by-day series",
        "Payments, volume and distinct payers per UTC day within the period.",
        "The counted payments grouped by the UTC calendar day of their creation time.",
        "It shows how activity is spread over time, for example whether it is steady or concentrated in a few days.",
        "Daily payer counts cannot be added up to the period total, because the same address can pay on several days. "
        "Days outside the collected window are missing, not zero.",
    ),
    "top_payer_share": _e(
        "Top-payer share",
        "The share of the observed volume that came from the single largest payer address.",
        "Volume from the largest payer address divided by the total observed volume.",
        "A high share means the volume depends on one address; a low share means it is spread across addresses.",
        "It says nothing about whether the payer is related to the target, and it covers only the collected payments. "
        "The threshold for calling a share high is a policy choice, not a scientific limit.",
    ),
    "funder": _e(
        "Account creator (funder)",
        "The address that created a payer account, where the source could show it.",
        "Looked up per payer account from its creation record; accounts whose creator could not be established are marked unknown.",
        "Several payer accounts created by the same address is an observed link between those accounts.",
        "Unknown means not established, not absent. A shared creator is a fact about account creation only; it does not show "
        "common ownership or intent.",
    ),
    "fee_payer": _e(
        "Fee payer",
        "The account that paid the network fee of a transaction that contains a counted payment, including fee-bump transactions.",
        "Taken from the transaction record of each looked-up transaction; fee-bump transactions are counted separately.",
        "It shows who covered the transaction fees of the observed payments.",
        "Transactions that were not looked up have an unknown fee payer. A fee payer different from the payer is a "
        "fact about who paid fees, not proof of any arrangement.",
    ),
    "transaction_fees": _e(
        "Transaction fees (estimate component)",
        "The modeled network fees of the hypothetical plan.",
        "Total operations of the plan multiplied by the base fee per operation you stated (inclusion fee only).",
        "It is the fee part of the estimated total for one defined plan.",
        "It does not model surge pricing, Soroban resource fees or failed attempts. It is a model result, not the fees "
        "observed on the target's real transactions.",
    ),
    "capital_opportunity_cost": _e(
        "Capital opportunity cost (estimate component)",
        "The modeled cost of locking recoverable principal for the stated number of days.",
        "Locked capital multiplied by the annual rate you stated and the lock days, divided by 365; converted with your "
        "stated rate if the asset is not XLM.",
        "A larger number reflects more capital locked, a higher assumed rate, or a longer lock.",
        "The principal itself is not counted as an expense. The rate is an assumption, not market data, and a manually "
        "entered conversion rate is not a verified price.",
    ),
    "other_nonrecoverable": _e(
        "Other non-recoverable cost (estimate component)",
        "Any other money that would be spent and not returned, as stated by you.",
        "The amount you entered; if you left it empty, zero is used and disclosed as an assumption.",
        "It lets you add costs the model does not know about.",
        "Zero here means not provided, not that the real cost is zero.",
    ),
    "external_service": _e(
        "External services and account acquisition (estimate component)",
        "Money that would be paid to outside services, as stated by you: a lump sum plus the price of obtaining the payer accounts.",
        "The lump sum you entered, plus the number of payer accounts the plan must control multiplied by the price per account "
        "you entered. A part you left empty counts as zero and is disclosed as an assumption.",
        "It lets you include what the model cannot observe, for example what an account costs.",
        "Zero here means not provided, not that such services or accounts are free. The values are your own figures, not market data.",
    ),
    "estimated_total": _e(
        "Estimated total",
        "The modeled non-recoverable cost of reproducing the selected metrics with one defined plan under stated assumptions.",
        "The sum of the cost components of the plan. If a required input is missing, no total is reported.",
        "It is the cost of that plan under your parameters; changing a parameter changes the number.",
        "It is not a proven minimum, not the cheapest possible method, not a price anyone would charge, and not a verdict "
        "about the observed activity. A total built on partial data is marked as such.",
    ),
    "grant_ratio": _e(
        "Estimate-to-reward ratio",
        "The estimated total divided by the grant or incentive amount you enter.",
        "Estimated total in XLM divided by the reward in XLM; a reward in another unit needs the rate you enter.",
        "A ratio below 100% means the estimate is smaller than the reward under these assumptions; above 100% it is larger.",
        "It is not a probability of fraud, not a certain profit, and not a safety score. A manually entered rate is "
        "not a verified market price.",
    ),
    "decision_band": _e(
        "Policy band",
        "Where the estimate-to-reward ratio falls against the example thresholds you can edit.",
        "Within policy when the ratio is at or above the acceptable ratio, caution when it is between the caution and "
        "acceptable ratios, outside policy when it is below the caution ratio. No band is shown when the inputs do not allow a decision.",
        "It is a quick reading of the ratio under a policy you can see and change.",
        "The thresholds are an example policy, not a scientific limit. The band is decision support, not a fraud verdict, "
        "and \"cannot decide\" means the inputs were missing, partial or unverified, not that the result is fine.",
    ),
    "net_margin": _e(
        "Net margin under assumptions",
        "The reward minus the estimated total, in the same unit.",
        "Reward in XLM minus the estimated total in XLM; positive when the reward is larger than the estimate.",
        "It shows, for this one plan and these assumptions, how the reward compares with the modeled cost.",
        "It is not a certain profit or loss: it uses one plan, your assumptions, and no costs the model does not know about.",
    ),
    "reward_ceiling": _e(
        "Supported reward ceiling",
        "The highest reward for which the ratio stays at or above the policy's acceptable ratio.",
        "The estimated total divided by the acceptable ratio of the example policy.",
        "A reward at or below this number keeps the ratio within the example policy for this estimate.",
        "It is not a recommended or safe reward, and it moves with the estimate and with the policy you choose.",
    ),
    "confidence_level": _e(
        "Confidence level",
        "A High, Medium or Low label for how well the estimate is supported by the collected data and the stated parameters.",
        "Starts at High and is lowered by each factor that applies: partial or failed data collection, an incomplete scenario "
        "result, a missing estimate, assumed or not-provided parameters, a hand-entered conversion rate, or a plan whose "
        "feasibility was not validated.",
        "Medium or Low lists the reasons that lowered it; read those reasons rather than the label alone.",
        "It is not the probability of fraud and not a verdict about the observed activity. High does not mean the estimate "
        "is a minimum or that the plan would succeed.",
    ),
    "network_parameters": _e(
        "Network parameters (base fee and reserve)",
        "The network's base fee per operation and base reserve, and where each number used in the estimate came from.",
        "Read from the latest closed ledger on Horizon with the exact URL, ledger and time recorded when you ask for it; "
        "a value you enter yourself is marked as entered by you and takes priority.",
        "A fetched value is the network setting at that moment; the label says whether each number was fetched or entered.",
        "The base fee is not the price you would pay during a fee surge, and a fetched value is not a forecast. If the fetch failed, "
        "nothing was substituted and the parameter counts as not provided.",
    ),
    "testnet_validation": _e(
        "Testnet validation",
        "Whether this plan's transaction structure lies inside the conditions that were actually executed on Stellar Testnet, with the transaction references.",
        "Checked against one recorded Testnet run: controlled_target, native asset, 100 stroops per operation, complete result.",
        "Validated means the fees and operation counts the model expected were what the network recorded for those conditions.",
        "It is one run on Testnet. It is not a minimum cost, does not cover other plans or issued assets, and says nothing about Mainnet fee surges.",
    ),
    "result_status": _e(
        "Result status",
        "Whether the scenario result is complete, based on partial data, or missing inputs.",
        "Derived from the data coverage and from which required inputs were provided.",
        "Complete means the stated inputs and the collected data were all present for this plan.",
        "Complete describes inputs and coverage of the supported payments only. It does not mean the estimate is "
        "correct, minimal, or that the activity is genuine or not.",
    ),
    "sensitivity_delta": _e(
        "Change from the original estimate",
        "How much the estimated total changes when you change one or more parameters.",
        "The new estimated total minus the original estimated total, with the changed parameters listed.",
        "It shows how strongly the estimate depends on the parameters you changed.",
        "It is the result of a what-if on the same observations. It is not a forecast and not a range of likely outcomes.",
    ),
    "data_quality": _e(
        "Data quality and coverage",
        "How much of the requested period and of the supported payment records the collection reached.",
        "Reported by the collector from the pages fetched, the records seen, the stop reason and any limits or errors.",
        "Complete means the collection reached the stated limits of the period for the supported payments.",
        "Complete is defined only for classic payments to the target from the named source. It does not cover other "
        "operation types, other sources, or records the source did not return.",
    ),
    "evidence_hash": _e(
        "Evidence hash",
        "A SHA-256 fingerprint of the evidence document.",
        "SHA-256 over the canonical JSON of the evidence without its integrity block.",
        "If the file is changed after download, recomputing the hash gives a different value.",
        "It detects changes to the file only. It does not show that the data are true or complete, and replay needs "
        "the raw source records.",
    ),
}


def build_glossary() -> dict[str, Any]:
    return {"version": GLOSSARY_VERSION, "entries": {k: dict(v) for k, v in ENTRIES.items()}}
