"""Metric glossary (REPORT-03).

One versioned, static document. For every metric the report shows: what it measures, how it is calculated, how to read
it, and what it does NOT mean. It is embedded in the evidence JSON (so the evidence hash changes with the version or
any wording) and served at ``GET /glossary`` for the dashboard's "?" panels.

Each entry also has a ``group`` (observed / assumed / decision), a ``short`` (one plain sentence) and a ``why`` (why it
matters to a grant or cashback decision-maker); the four detail fields below them are shown as "Details".

Wording rule: ``measures``, ``calculated`` and ``read`` describe the metric; every limit and every disclaimer lives in
``not_mean``. No entry claims fraud, a real user count, a proven minimum, or a safety guarantee. Bump
``GLOSSARY_VERSION`` whenever any text changes.
"""
from __future__ import annotations

from typing import Any

GLOSSARY_VERSION = "2.4"

FIELDS = ("label", "group", "short", "why", "measures", "calculated", "read", "not_mean")
DETAIL_FIELDS = ("measures", "calculated", "read", "not_mean")
GROUPS = {"observed": "Observed", "assumed": "Assumed", "decision": "Decision"}


def _e(label: str, measures: str, calculated: str, read: str, not_mean: str) -> dict[str, str]:
    return {"label": label, "measures": measures, "calculated": calculated, "read": read, "not_mean": not_mean}


_DETAILS: dict[str, dict[str, str]] = {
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
    "account_age": _e(
        "Payer account age at first payment",
        "How long before its first counted payment a payer account had been created, where the creation record could be read.",
        "Time of the payer's first counted payment minus the created_at of its create_account operation; unknown when the creation record was not found.",
        "A short gap means the account was created shortly before it paid; a long gap means it existed for some time before.",
        "It describes timing only. It does not show who created the account or why, and an unknown age is not a short or a long one.",
    ),
    "opening_balance": _e(
        "Opening balance",
        "The amount an account received when it was created, set beside what it later paid the target.",
        "The starting_balance of the create_account operation, in stroops, and the payer's counted volume to the target (native asset only).",
        "It shows how the amount paid compares with the amount the account started with.",
        "It is the value at account creation, not the current balance. The account may have received other funds since; "
        "it says nothing about intent or ownership.",
    ),
    "memo_use": _e(
        "Memo use",
        "Whether the transactions behind the counted payments carry a memo, and whether the memos repeat.",
        "Taken from the transaction records already looked up for fees: none, always the same, unique per transaction, or mixed. The memo text is not stored.",
        "It is one more descriptive fact about how the payments were submitted.",
        "A memo is normal, for example on exchange deposits. It does not show intent, and it covers only the transactions that were looked up.",
    ),
    "outgoing_payments": _e(
        "Payments sent by the target",
        "Classic payments that the target address sent to other accounts in the period, in the requested asset.",
        "Taken from the same payment feed as the incoming payments; failed transactions and other assets are excluded and counted.",
        "It shows how much money left the target by plain payments in the period.",
        "Path payments, claimable balances, account merges and contract transfers are not counted. A partial collection may miss some, "
        "so no total is stated then. It does not show why money was sent.",
    ),
    "returned_share": _e(
        "Returned share",
        "The part of the counted incoming volume that the target sent back to the addresses that paid it, within the same period.",
        "Payments sent by the target to observed payer addresses divided by the counted incoming volume, rounded half-up to four decimals; shown only when the collection is complete and the incoming volume is above zero.",
        "A share of 0 means no return was observed in the period; a share near 1 means most of the incoming volume went back.",
        "Money moving back has ordinary explanations such as refunds or cashback. Payments returned after the period are not included. It says nothing about intent.",
    ),
    "net_remaining_volume": _e(
        "Net remaining volume",
        "The counted incoming volume minus what was sent back to the paying addresses in the same period.",
        "Incoming volume in stroops minus the returned amount in stroops; shown only when the collection is complete.",
        "It is the part of the counted volume that was not sent back to the same addresses in the period.",
        "It can be negative if more was returned than received in the period. It is not a balance and not a profit or loss.",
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
        "Estimate support",
        "A Strong, Moderate or Limited label (stored as High, Medium or Low) for how well the estimate is supported by the collected data and the stated parameters.",
        "A fixed set of rules: it starts at Strong and is lowered by each condition that applies: partial or failed data collection, an incomplete "
        "scenario result, a missing estimate, assumed or not-provided parameters, a hand-entered conversion rate, or a plan whose feasibility was "
        "not validated. The label is the lowest level any applicable rule allows.",
        "Moderate or Limited lists the reasons that lowered it; read those reasons rather than the label alone.",
        "It is not a probability of fraud, not a statistical confidence level or interval, not a guarantee that the estimate is accurate, and not a "
        "verdict about the observed activity. Strong does not mean the estimate is a minimum or that the plan would succeed.",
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


_DETAILS.update({
    "stroop": _e(
        "Stroop",
        "A unit of the Stellar native asset XLM.",
        "1 XLM = 10,000,000 stroops; amounts are held as whole numbers of stroops.",
        "Divide a stroop figure by 10,000,000 to get XLM.",
        "It is a unit, not a price: it says nothing about what XLM is worth in any currency.",
    ),
    "amount_roundness": _e(
        "Round payment amounts",
        "The share of counted payments whose amount is a whole number of units of the asset.",
        "Payments whose amount in stroops is divisible by 10,000,000, divided by the counted payments; described only from 5 payments.",
        "A high share means most payments were round numbers.",
        "Round amounts have many ordinary explanations (fixed prices, rewards, tests). It is not a verdict and says nothing about who paid.",
    ),
    "horizon": _e(
        "Horizon",
        "The Stellar network's public API server that the observed data come from.",
        "The report reads payment, account and transaction records from it and links each counted record.",
        "A link in the evidence opens the same record on that server.",
        "It is one source. It does not cover everything on the network, and the test network and the public network hold different records.",
    ),
    "base_reserve": _e(
        "Base reserve",
        "The network setting for the XLM an account must keep locked: (2 + extra entries) x base reserve.",
        "Read from the latest closed ledger when you ask for it, or entered by you; recorded with its origin.",
        "A higher reserve means more money tied up for each new account.",
        "The network can change it. It is not a fee: it is locked money that is recovered only if the account is closed.",
    ),
    "lock_days": _e(
        "Lock days",
        "The number of days the plan's recoverable money stays locked.",
        "An input you enter; it multiplies the annual rate in the capital opportunity cost, divided by 365.",
        "Compare estimates with a shorter and a longer lock to see how sensitive the result is.",
        "It is an assumption, not something observed. A real actor could lock money for less or more time.",
    ),
    "annual_rate": _e(
        "Annual rate",
        "The yearly opportunity-cost rate applied to the money the plan locks.",
        "An input you enter as a decimal, for example 0.05 for 5%; applied as locked capital x rate x lock days / 365.",
        "A higher rate gives a higher capital cost.",
        "It is your assumption, not a market rate the report observed, and the report never picks a default for you.",
    ),
    "scenario_controlled_target": _e(
        "Scenario: controlled target",
        "A defined imitation plan: fund the paying accounts, make the same number of payments for the same volume, then return the funds.",
        "Operations and costs follow the plan steps listed in the report, with every assumption shown.",
        "The estimate is the cost of this one plan.",
        "It is one plan, not the cheapest possible one and not a statement that anyone did this. It reproduces counts and volume only, not timing or identities.",
    ),
    "scenario_sponsored_fee": _e(
        "Scenario: sponsored fee",
        "The controlled-target plan where another account (a sponsor) pays the network fees, for example through fee-bump transactions.",
        "Reports the cost borne by the actor, the fees borne by the sponsor, and the cost the actor would bear without a sponsor.",
        "Compare the actor's cost with and without the sponsor.",
        "Whether a sponsor exists or agrees is your input, not a finding; no sponsor was contacted and nothing sponsored was run.",
    ),
    "scenario_new_account": _e(
        "Scenario: new account",
        "A plan that first creates each paying account and so locks the base reserve in each.",
        "Locked reserve per account = (2 + extra entries) x base reserve; it is recovered only if the accounts are merged back at the end.",
        "The reserve is reported as a recoverable part and a non-recoverable part.",
        "It assumes the target already exists and includes no price for obtaining accounts unless you enter one.",
    ),
    "scenario_third_party_target": _e(
        "Scenario: third-party target",
        "A plan that funds the paying accounts and pays a target the actor does not control.",
        "Unrecovered transfers = volume x (1 - the share you assume the target gives back); there are no return steps.",
        "A larger share given back lowers the cost.",
        "The share given back is your assumption, zero if left empty. It does not model refunds, resale or any arrangement with the target's owner.",
    ),
    "coverage": _e(
        "Coverage (complete or partial)",
        "Whether the collection reached the start of the period without a source error or page limit, and whether the period had ended.",
        "Set by the collector from the pages read, the stop reason and any errors.",
        "Complete: the supported payments were all read. Partial: something stopped the collection and the reason is listed.",
        "Complete applies only to ordinary payments to the target. Other operation types, other assets and contract activity are not covered.",
    ),
    "fee_bump_sponsorship": _e(
        "Fee-bump and sponsorship",
        "Transactions whose fee was paid by a different account than the sender (fee-bump), counted separately.",
        "Read from each looked-up transaction's fee account and fee-bump data.",
        "Many payer addresses with one fee payer is reported as an observation.",
        "It does not show that the accounts are controlled together, and reserve sponsorship is not covered.",
    ),
    "profiles": _e(
        "Low, base and high example profiles",
        "Three named parameter sets applied to the same observations and plan.",
        "Low: 2% rate and free accounts. Base: 5% and 1 XLM per account. High: 15%, 10 XLM per account and double the fee. Each is an ordinary what-if run.",
        "Compare the three estimates to see how wide the spread is.",
        "They are examples, not data on real costs, and the true cost can lie outside them. The base profile is not the most likely case.",
    ),
    "example_policy": _e(
        "Example policy",
        "The acceptable and caution ratios used to give the ratio a band.",
        "Defaults are 1 and 0.5 unless you edit them; they are recorded in the evidence.",
        "At or above the acceptable ratio: within policy. Between the two: caution. Below the caution ratio: outside policy.",
        "The thresholds are an illustration, not a scientific limit and not advice on what reward is safe.",
    ),
    "amount_repeat": _e(
        "One exact amount repeated",
        "The share of counted payments that had exactly the same amount as the most common amount.",
        "Count of the most common exact amount in stroops, divided by the counted payments; described from 5 payments, and present at 3 or more payments making up at least half.",
        "A high share means most payments were for one identical amount.",
        "Fixed prices, standard rewards and test payments produce identical amounts. It is not a verdict and says nothing about who paid.",
    ),
    "payments_per_transaction": _e(
        "Payments sharing a transaction",
        "How many counted payments were made together with another counted payment in one transaction.",
        "Counted payments grouped by transaction hash; the payments in groups of two or more, divided by the counted payments.",
        "A high share means payments were sent in batches rather than one at a time.",
        "Batching is an ordinary way to save fees and effort. It does not show common control of the paying accounts.",
    ),
    "same_ledger": _e(
        "Payments in the same ledger",
        "How many counted payments were recorded at the same ledger close time.",
        "An operation's time is the close time of its ledger; payments with identical times were recorded in one ledger. The most common close time, divided by the counted payments.",
        "A high share means payments were bunched into one ledger, which closes about every five seconds.",
        "It shows timing only. The ledger number itself is not stored; it says nothing about why the payments were close together.",
    ),
    "payment_regularity": _e(
        "Regularity of the time between payments",
        "How even the gaps between consecutive counted payments are.",
        "Gaps in whole seconds between sorted ledger close times; present when the spread of the gaps is at most 25% of their mean (variation of 0.25 or less); described from 5 payments.",
        "Evenly spaced payments are described as close to even; uneven spacing as varied.",
        "Schedules, batch jobs and ordinary users all create regular gaps. It is not a verdict and says nothing about who paid.",
    ),
    "payer_turnover": _e(
        "New and returning payers",
        "How many payer addresses paid once and how the number of different payers grew day by day.",
        "Per payer, the counted payments in the period; per UTC day, payers seen for the first time in the collected period and payers seen before.",
        "A high share of one-time payers means most addresses appeared once; the daily series shows how quickly new addresses arrived.",
        "New means new to the collected period only; earlier history is unknown and no history before the period is used. An address is not a person.",
    ),
    "payer_concentration": _e(
        "Payer concentration",
        "How much of the volume rests on a few payer addresses.",
        "Each payer's share of the volume; the top-3 share; and the concentration index HHI = 10,000 x the sum of squared shares (0-10,000), from the complete list of payers only.",
        "A higher index means the volume depends on fewer payer addresses; 10,000 means one payer.",
        "It is a descriptive index, not a limit. The 2,500 line used here is a policy choice. It does not show whether the payers are related.",
    ),
    "fee_paid_by_target": _e(
        "Fees paid by the target itself",
        "How many looked-up transactions had their network fee paid by the target address.",
        "Looked-up transactions whose fee account equals the target, divided by all looked-up transactions; described from 3 looked-up transactions.",
        "A high share means the target itself covered the fees of the payments it received.",
        "Paying fees for incoming transactions can have ordinary reasons. Only transactions that were looked up are counted, and fee-bump accounts are read as recorded.",
    ),
    "cost_normalization": _e(
        "Estimated cost per unit of volume and per payer account",
        "The modeled cost of the plan divided by the observed volume, and divided by the number of payer addresses.",
        "Per 1 XLM of volume: estimated total in stroops x 10,000,000 / volume in stroops, shown only for XLM volume. Per payer account: estimated total / payer addresses, rounded to whole stroops.",
        "Use it to compare targets of different size: a higher value means the plan costs more for each unit of volume or each payer account.",
        "It rests on the same assumptions as the estimated total and is not a proven minimum. It is not shown when the estimate, the volume or the payer count is missing or the volume is not in XLM.",
    ),
    "data_kinds": _e(
        "Observed, assumed and unknown",
        "The three kinds of statements in the report.",
        "Observed values come from linked network records; assumed values are your inputs or modeled steps; anything neither read nor entered is shown as unknown.",
        "Check the linked records for observed values and the inputs for assumed ones.",
        "An unknown value is never filled in, estimated or treated as zero, and an assumption is never evidence that something happened.",
    ),
})

# (group, short, why) for every entry. Plain wording for a grant or cashback decision-maker.
_PLAIN: dict[str, tuple[str, str, str]] = {
    "amount_repeat": ("observed", "How many payments had exactly the same amount.",
                      "One identical amount can come from a fixed price or a standard reward; it is one more descriptive fact, not a conclusion."),
    "payments_per_transaction": ("observed", "How many payments were sent together with another payment in one transaction.",
                                 "Batched payments and one-at-a-time payments cost different amounts to imitate; batching is also an ordinary way to save fees."),
    "same_ledger": ("observed", "How many payments were recorded at the very same ledger close time.",
                    "Payments bunched into one ledger arrive at once, which a timeline by day does not show."),
    "payment_regularity": ("observed", "Whether the time between payments is close to even or varies widely.",
                           "Evenly spaced payments can come from a schedule or program; it is described, not judged."),
    "payer_turnover": ("observed", "How many payer addresses paid only once, and how fast new payer addresses appeared.",
                       "It shows whether the activity came from returning payers or from a stream of new addresses."),
    "payer_concentration": ("observed", "How much of the volume rests on the top few payer addresses, shown as a share and an index.",
                            "It shows at a glance whether the activity depends on a few addresses or is widely spread."),
    "fee_paid_by_target": ("observed", "How many transactions had their network fee paid by the target address itself.",
                           "Who pays the fees is useful context for how the payments were made; it is a normal Stellar feature."),
    "cost_normalization": ("assumed", "The estimated cost for each unit of volume and for each payer account.",
                           "It lets you compare activity of different sizes on the same footing, under the same stated assumptions."),
    "data_kinds": ("decision", "Observed means read from the network, assumed means a value you or the model chose, and unknown means the report could not find out and does not guess.",
                   "It tells you which numbers are facts and which depend on choices; mixing them up is the main way to misread the report."),
    "volume": ("observed", "The total amount of the chosen asset that arrived at the address as ordinary payments in the period.",
               "It is the size of the activity you are asked to reward; the estimate is the cost of reproducing this amount."),
    "payment_count": ("observed", "How many separate payments arrived at the address in the period.",
                      "Many small payments and a few large ones can add up to the same volume but cost different amounts to imitate."),
    "unique_payers": ("observed", "How many different sending addresses paid the address.",
                      "More separate addresses means more accounts a plan would need, which raises the estimate. An address is not a person."),
    "self_payments": ("observed", "How many of the payments were sent by the address itself.",
                      "These payments involve no outside sender, so you may want to read them apart from the rest."),
    "daily_series": ("observed", "The same figures split by day (UTC).",
                     "It shows whether activity was steady or came in a few days, which a single total hides."),
    "top_payer_share": ("observed", "The part of the volume that came from the single biggest sending address.",
                        "A high share means the activity depends on one sender; a low share means it is spread out."),
    "amount_roundness": ("observed", "How many payments are a whole number of units, such as exactly 5 XLM.",
                         "Round amounts are one more descriptive fact about the payments; they are not a conclusion about anyone."),
    "funder": ("observed", "The account that created a paying account, when the network records show it.",
               "Several paying accounts created by one account is worth a look, but it does not show they are controlled together."),
    "account_age": ("observed", "How long a paying account existed before its first counted payment.",
                    "It shows whether payers were long-standing accounts or created shortly before paying; on its own it is context, not a conclusion."),
    "opening_balance": ("observed", "What a paying account started with when it was created, beside what it paid the target.",
                        "It helps compare the amount paid with the account's starting amount; it is not the current balance."),
    "memo_use": ("observed", "Whether the transactions carry a memo and whether the memos repeat.",
                 "Memos are ordinary, for example on exchange deposits; the pattern is one more fact about how the payments were sent."),
    "outgoing_payments": ("observed", "Plain payments the target sent out in the period.",
                          "Together with the incoming payments it shows whether money stayed or moved on; it is one more observed fact."),
    "returned_share": ("observed", "The part of the incoming volume that went back to the paying addresses in the same period.",
                       "It helps tell activity that stayed with the target from activity that came back; returns have ordinary explanations."),
    "net_remaining_volume": ("observed", "The incoming volume left after subtracting what was sent back to the payers.",
                             "It shows how much of the counted volume was not returned in the period; it is not a balance."),
    "fee_payer": ("observed", "The account that paid the network fee of a transaction.",
                  "One account paying the fees for many senders is useful context; paying someone else's fee is a normal Stellar feature."),
    "fee_bump_sponsorship": ("observed", "A way for one account to pay the network fee of another account's transaction.",
                             "It is normal and common, so a different fee payer is context, not a warning sign."),
    "coverage": ("observed", "Whether the report read all the supported payments of the period.",
                 "Complete means the numbers can be read as the supported total; partial means they may be too low."),
    "data_quality": ("observed", "How much of the period and of the payments the collection managed to read.",
                     "If the collection is partial, the numbers above may be too low, so read this before them."),
    "stroop": ("observed", "The smallest unit of XLM: 10,000,000 stroops make 1 XLM.",
               "The report keeps money as whole stroops so nothing is rounded away; this tells you how to read the raw numbers."),
    "horizon": ("observed", "The public Stellar data service the report reads its payments from.",
                "Every observed number comes from it, so you can open the linked records and check them yourself."),
    "transaction_fees": ("assumed", "The network fees the imitation plan would pay, at the fee per operation you entered.",
                         "On Stellar fees are tiny, so this part rarely decides whether a reward is large compared with the cost."),
    "capital_opportunity_cost": ("assumed", "What it would cost to tie up the plan's money for the lock days, at the yearly rate you entered.",
                                 "It is often the biggest cost part for small plans, so the rate and the lock days you choose matter."),
    "other_nonrecoverable": ("assumed", "Any other money the plan would spend and not get back, as you enter it.",
                             "It lets you add costs the report cannot know; left empty it counts as zero and the report says so."),
    "external_service": ("assumed", "Money paid to outside services and the price of getting the paying accounts, as you enter it.",
                        "Account prices can make the estimate much larger; the report does not know real prices, so this is your assumption."),
    "estimated_total": ("assumed", "The modeled cost of reproducing this activity with one defined plan.",
                        "It is the number to compare with the reward; it is a cost under assumptions you can see, not the lowest possible cost."),
    "network_parameters": ("assumed", "The network's fee and reserve numbers used in the estimate, with where each came from.",
                           "Costs depend on them, and the report shows whether each was read from the network or typed in."),
    "base_reserve": ("assumed", "The amount of XLM an account must keep locked on Stellar.",
                     "Creating payer accounts locks this amount, which adds to the cost of a plan that must open new accounts."),
    "lock_days": ("assumed", "How many days the plan keeps its money tied up.",
                  "The longer the lock, the higher the capital cost, so this input moves the estimate a lot."),
    "annual_rate": ("assumed", "The yearly return you assume the plan's money could earn elsewhere.",
                    "It turns locked money into a cost; a different rate gives a different estimate, so it is a choice to review."),
    "scenario_controlled_target": ("assumed", "A plan where one actor owns the paying accounts and the target address, so the money can be moved back.",
                                   "It is the base case for the estimate, and its cost is mostly fees and the cost of tying up money."),
    "scenario_sponsored_fee": ("assumed", "The same plan, but another account pays the network fees.",
                               "It shows how much of the cost could be shifted to a sponsor, so a low cost to the actor is not mistaken for a low cost overall."),
    "scenario_new_account": ("assumed", "The same plan, but the actor first has to create every paying account.",
                             "Opening accounts locks money, so this case shows the cost when the accounts do not exist yet."),
    "scenario_third_party_target": ("assumed", "A plan where the actor does not own the target address, so the money sent there is not returned.",
                                    "It is the harder case for an imitator: the amount sent becomes a cost."),
    "profiles": ("assumed", "Three example sets of assumptions (low, base, high) that show how far the estimate can move.",
                 "They give a range instead of a single guess; they are examples, not market prices."),
    "sensitivity_delta": ("assumed", "How much the estimate moves when you change an input.",
                          "It shows which assumptions matter most before you rely on the estimate."),
    "testnet_validation": ("assumed", "Whether the plan looks like one that was actually run on the Stellar test network.",
                           "A plan that was never run is only a calculation on paper; this tells you which case you have."),
    "grant_ratio": ("decision", "The estimated cost divided by the reward you enter.",
                    "It shows at a glance whether the reward is small or large next to the cost of imitating the activity."),
    "example_policy": ("decision", "Editable example thresholds that turn the ratio into a band.",
                       "They show how the card works; set them to the level your program accepts."),
    "decision_band": ("decision", "A label (within policy, caution, outside policy) from comparing the ratio with example thresholds you can edit.",
                      "It gives a quick reading of the ratio, but the thresholds are an example, so adjust them to your program."),
    "net_margin": ("decision", "The reward minus the estimated cost, under the stated assumptions.",
                   "A positive number means the reward is larger than the modeled cost of imitating the activity; it does not mean anyone gained anything."),
    "reward_ceiling": ("decision", "The largest reward for which the ratio still meets the acceptable ratio of the policy.",
                       "It gives a reward size to compare with the amount you plan to pay out."),
    "confidence_level": ("decision", "A rule-based Strong, Moderate or Limited label for how well the data and inputs support the estimate.",
                         "It shows how well the estimate is backed by data and stated inputs; it is a rule-based label, not a likelihood of misuse and not a statistical confidence level."),
    "result_status": ("decision", "Whether the estimate is complete, rests on partial data, or lacks inputs.",
                      "A partial or missing result should not be used to decide on a reward."),
    "evidence_hash": ("decision", "A fingerprint of the saved report file.",
                      "It lets someone check that the file they received is the one you reviewed; it does not show the data are true."),
}
assert set(_PLAIN) == set(_DETAILS), sorted(set(_PLAIN) ^ set(_DETAILS))
ENTRIES: dict[str, dict[str, str]] = {
    k: {"label": d["label"], "group": _PLAIN[k][0], "short": _PLAIN[k][1], "why": _PLAIN[k][2], **{f: d[f] for f in DETAIL_FIELDS}}
    for k, d in _DETAILS.items()
}


def build_glossary() -> dict[str, Any]:
    return {"version": GLOSSARY_VERSION, "groups": dict(GROUPS), "entries": {k: dict(v) for k, v in ENTRIES.items()}}
