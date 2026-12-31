export type Status = "queued" | "collecting" | "analyzing" | "complete" | "partial" | "failed";
export const isTerminal = (s: Status) => s === "complete" || s === "partial" || s === "failed";

export type AssetRef = { type: string; code?: string | null; issuer?: string | null };
export type Daily = { day: string; payment_count: number; volume_stroops: number; distinct_payers: number };
export type Activity = { payment_count: number; volume_stroops: number; distinct_payers: number; self_payments: number; daily: Daily[] };
export type Operation = { operation_id: string; transaction_hash: string; created_at: string; payer: string; amount_stroops: number; source_url: string | null };
export type Edge = { source: string; target: string; payment_count: number; volume_stroops: number; operation_ids: string[]; source_urls: string[]; refs_truncated: boolean };
export type Funder = { account: string; status: "observed" | "unknown"; funder: string | null; source_url: string | null; reason: string | null };
export type FeePayer = { fee_account: string; transaction_count: number; fee_charged_stroops: number; fee_bump_transactions: number };
export type Relationships = {
  edges: Edge[]; edges_total: number; edges_truncated: boolean; funders: Funder[]; funder_lookups_skipped: number;
  funder_groups: Record<string, number>; fee_payers: FeePayer[]; transactions_total: number;
  transactions_fee_unknown: string[]; transactions_not_looked_up: number; notes: string[];
};
export type Component = { name: string; amount_stroops: number | null; formula: string; basis: string; missing: string[]; note: string | null };
export type Scenario = {
  scenario: string; scenario_version: string; status: "complete" | "partial_data" | "missing_inputs";
  estimated_total_stroops: number | null; missing_inputs: string[];
  plan: {
    steps: { kind: string; description: string; operation_count: number; amount_stroops: number | null; basis: string }[];
    total_operations: number; locked_capital_stroops: number; limitations: string[];
    feasibility: { item: string; status: string; note: string }[];
  };
  cost_parameters: Record<string, unknown> & { base_fee_stroops_per_operation: number | null; annual_opportunity_rate: string | null; other_nonrecoverable_stroops: number | null; external_service_stroops: number | null; account_acquisition_stroops_per_account?: number | null };
  costs: { components: Component[] };
  assumptions: { name: string; statement: string; basis: string }[];
  warnings: string[]; statement: string;
};
export type CoverageReport = {
  status: string; reasons: string[]; complete_means: string; period_ended_at_collection: boolean | null;
  source: { name: string; base_url?: string; collected_at?: string };
  requested_period: { start: string; end_exclusive: string } | null;
  examined_window: { newest_record_at: string | null; oldest_record_at: string | null; stop_reason: string; note: string } | null;
  pagination: { pages_fetched: number; records_seen: number; page_limit: number | null; max_pages: number | null };
  limits: { relationships: Record<string, number> }; errors: string[];
  ledger_range: { status: string; min: number | null; max: number | null; note: string };
  funders: { looked_up: number; observed: number; unknown: number; not_looked_up: number } | null;
  fee_payers: { transactions_total: number; fee_known: number; fee_unknown: number; not_looked_up: number } | null;
  unknown_fields: string[]; unsupported: string[];
};
export type PlayerStep = {
  index: number; kind: string; description: string; operation_count: number; amount_stroops: number | null; amount_asset: string | null;
  basis: string; hypothetical: boolean; cumulative_operations: number; cumulative_fee_stroops: number | null; cumulative_fee_note: string;
};
export type Player = {
  status: string; step_count: number; steps: PlayerStep[]; notice: string; observed_transactions_included: boolean;
  totals: { operations: number; fee_stroops: number | null; estimated_total_stroops: number | null; unit: string };
};
export type Trace = {
  status: string; unit: string;
  steps: { index: number; kind: string; operation_count: number; fee_stroops: number | null; fee_note: string }[];
  components: { name: string; amount: number | null; status: string; formula: string; inputs: Record<string, string>; intermediate: Record<string, string>;
    missing_inputs: string[]; uses_step_indexes: number[]; uses_assumptions: string[]; note: string | null }[];
  unknown_inputs: { input: string; state: string; effect: string }[];
  fee_comparison: { observed: { fee_charged_stroops: number; transactions_with_known_fee: number; transactions_total: number; complete: boolean } | null;
    scenario_estimated: { fee_stroops: number | null; total_operations: number } | null; like_for_like: boolean; note: string };
  reconciliation: { components_sum: number | null; reported_total: number | null; components_sum_equals_total: boolean | null };
};
export type PlanRow = {
  plan: string; version: string; status: string; cost_stroops: number | null; cost_meaning: string; unit: string; data_coverage: string;
  assumptions: string[]; missing_inputs: string[]; validation: string; extra: Record<string, unknown>;
};
export type PlanComparison = {
  rows: PlanRow[]; comparable_plans: string[]; not_comparable: { plan: string; reason: string }[]; not_evaluated: string[];
  lowest_among_compared: { plan: string; cost_stroops: number; among: string[]; statement: string } | null;
  note_if_no_lowest: string | null; statement: string; observation_source: string;
};
export type Outgoing = {
  version: string; scope: string; limits: string[]; status: "complete" | "partial"; reason: string | null;
  payments_counted: number; excluded: Record<string, number>;
  operations: { operation_id: string; transaction_hash: string; created_at: string; recipient: string; amount_stroops: number; source_url: string | null }[];
  incoming_volume_stroops: number; outgoing_total_stroops: number | null; returned_to_payers_stroops: number | null; other_outgoing_stroops: number | null;
  payers_with_return: number | null; returned_share: string | null; net_remaining_stroops: number | null; net_note: string | null;
};
export type ContractTransfers = {
  version: string; scope: string; limits: string[]; counted_as_payments: false; status: "complete" | "partial"; reason: string | null;
  transfers_to_target: number; transfers_from_target: number; to_target_total_stroops: number; from_target_total_stroops: number;
  not_interpreted_operations: number;
  transfers: { transfer_id: string; operation_id: string; transaction_hash: string; created_at: string; sender: string; recipient: string; amount_stroops: number; source_url: string | null }[];
};
export type MonteCarlo = {
  version: string; seed: number; samples: number; samples_with_estimate: number; samples_without_estimate: number; unit: string;
  distributions: Record<string, { kind: string; low: string; high: string }>; original_total_stroops: number | null;
  min_stroops: number | null; max_stroops: number | null; mean_stroops: number | null; percentiles: Record<string, number> | null;
  statement: string; notes: string[]; random_source: string;
};
export type MonteCarloDefaults = { seed: number; samples: number; max_samples: number; distributions: Record<string, { kind: string; low: string; high: string }> };
export type BatchEntry = {
  analysis_id: string; target: string; label: string | null; start: string; end: string; estimate_stroops: number; reward_xlm_stroops: number;
  reward_to_estimate: string; decision_band: string; rank: number;
};
export type Batch = {
  version: string; ranked_by: string; note: string; limits: string[];
  groups: { basis: Record<string, unknown>; ranking: BatchEntry[] }[];
  not_ranked: { analysis_id: string; target: string; reason: string }[];
};
export type Result = {
  source?: { base_url: string; collected_at: string };
  observations?: { activity: Activity; excluded: Record<string, number>; duplicates_dropped: number; operations: Operation[] };
  data_quality?: { coverage: "complete" | "partial" | "failed"; pages_fetched: number; records_seen: number; partial_reasons: string[]; unknown_fields: string[]; unsupported: string[] };
  relationships?: Relationships;
  outgoing?: Outgoing;
  contract_transfers?: ContractTransfers;
  scenario?: Scenario;
  incomplete_reasons?: string[];
  decision?: Decision;
  network_parameters?: NetworkParameters;
  coverage_report?: CoverageReport;
};
export type RequestBody = {
  network: "testnet" | "public"; target: string; start: string; end: string; asset: AssetRef;
  scenario: Record<string, unknown>; costs: Record<string, unknown>; use_network_parameters?: boolean; label?: string | null;
};
export type ParamSource = { value: number | null; origin: "fetched" | "manual" | "not_provided" | "not_fetched"; note?: string };
export type NetworkParameters = {
  requested: boolean; error: string | null;
  fetched: { base_fee_stroops: number; base_reserve_stroops: number; source_url: string; fetched_at: string; ledger_sequence: number; ledger_closed_at: string | null } | null;
  base_fee_stroops_per_operation: ParamSource; base_reserve_stroops: ParamSource;
};
export type Analysis = { id: string; created_at: string; status: Status; error: string | null; request: RequestBody; result: Result | null };
export type Summary = {
  id: string; created_at: string; status: Status; network: string; target: string; start: string; end: string;
  asset: string; scenario_status: string | null; estimated_total_stroops: number | null; error: string | null;
};
export type GlossaryGroup = "observed" | "assumed" | "decision";
export type GlossaryEntry = { label: string; group: GlossaryGroup; short: string; why: string; measures: string; calculated: string; read: string; not_mean: string };
export type Glossary = { version: string; groups: Record<GlossaryGroup, string>; entries: Record<string, GlossaryEntry> };
export type Decision = {
  version: string; band: "within_policy" | "caution" | "outside_policy" | "cannot_decide"; summary: string; reasons: string[]; limits: string[];
  policy: { acceptable_ratio: string; caution_ratio: string; kind: string; note: string };
  inputs: { reward_amount: string; reward_unit: string; xlm_per_unit: string | null; rate_origin: string | null; rate_note: string | null };
  estimate_stroops: number | null; reward_xlm_stroops: number | null; ratio: string | null; ratio_percent: string | null;
  net_margin_stroops: number | null; net_margin_statement?: string; supported_reward_ceiling_stroops: number | null;
};
export type SourceRefs = {
  basis: "direct" | "all_inputs" | "none"; what: string | null; total: number; shown: number; note: string | null;
  items: { kind: "operation" | "creation_record"; id: string; url: string | null; transaction_hash: string | null }[];
};
export type Finding = { id: string; glossary: string; flagged: boolean; category: string; visible_by_default: boolean; text: string; values: Record<string, string | number>; evidence: string[]; refs?: SourceRefs };
export type Findings = {
  version: string; coverage: string | null; coverage_note: string | null; categories: string[]; default_limit: number; findings: Finding[]; limits: string[];
  thresholds: Record<string, string>;
};
export type Signal = {
  id: string; glossary: string | null; title: string; status: "ok" | "too_few_payments" | "not_determinable"; pattern_present: boolean;
  text: string; values: Record<string, unknown>; evidence: string[]; refs?: SourceRefs;
};
export type Signals = {
  version: string; coverage: string | null; coverage_note: string | null; signals: Signal[]; limits: string[]; thresholds: Record<string, string>;
};
export type NormalizationItem = { id: string; label: string; unit: string; value: string | null; status: "ok" | "not_determinable"; reason: string | null };
export type Normalization = { version: string; estimate_stroops: number | null; scenario_note: string | null; items: NormalizationItem[]; limits: string[] };
export type Confidence = {
  version: string; label: "High" | "Medium" | "Low"; support?: "Strong" | "Moderate" | "Limited"; statement: string;
  reasons: { code: string; caps_at: string; text: string }[];
};
export type Profiles = {
  version: string; scenario: string; scenario_version: string; original_total_stroops: number | null; note: string; statement: string;
  profiles: { name: string; label: string; description: string; changes: Record<string, string | number>; status: string;
    estimated_total_stroops: number | null; delta_stroops: number | null; missing_inputs: string[] }[];
};
export type DecisionBody = { reward_amount: string; reward_unit: string; xlm_per_unit?: string; policy?: { acceptable_ratio: string; caution_ratio: string } };
export type Question = { id: string; kind: string; observation: string; question: string; evidence: string[] };
export type Sensitivity = {
  original_total_stroops: number | null; delta_stroops: number | null; notes: string[]; no_effect?: string[];
  changed: { name: string; before: string; after: string }[];
  new: Scenario;
};
export type RecordedInfo = {
  analysis_id?: string; is_recorded: boolean; source_file?: string; loaded_at?: string; hashes_equal?: boolean; why_different?: string[]; statement?: string;
  original?: { analysis_id: string; created_at: string | null; evidence_version: string | null; hash: string; verified_now: boolean; note: string };
  derived?: { analysis_id: string; evidence_version: string | null; hash: string | null; note: string };
};
export type SideSummary = {
  id: string; status: Status; network: string; target: string; asset: string; label: string | null; start: string; end: string; period_seconds: number;
  coverage: string | null; outgoing_collected: string | null; scenario: string | null; scenario_status: string | null;
  payment_count: number | null; distinct_payers: number | null; volume_stroops: number | null; estimated_total_stroops: number | null;
};
export type SideBySide = {
  version: string; left: SideSummary; right: SideSummary; observations_comparable: boolean; estimates_comparable: boolean;
  issues: { code: string; severity: "blocking" | "blocking_estimates" | "warning"; message: string }[];
  parameter_differences: { name: string; left: string | null; right: string | null }[];
  metrics: { key: string; title: string; kind: string; left: number | null; right: number | null; comparable: boolean; delta: number | null;
    direction: "equal" | "left_higher" | "right_higher" | null; why_not: string | null }[];
  rules: { code: string; effect: string; text: string }[]; limits: string[]; note: string;
};
export type Comparison = {
  left: { id: string; status: Status; start: string; end: string };
  right: { id: string; status: Status; start: string; end: string };
  observations_comparable: boolean; estimates_comparable: boolean;
  issues: { code: string; severity: string; message: string }[];
  parameter_differences: { name: string; left: string | null; right: string | null }[];
  metrics: Record<string, { left: number | null; right: number | null; delta: number | null }>;
  note: string;
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, init);
  } catch {
    throw new Error("Cannot reach the analysis API. Is the backend running?");
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const d = body?.detail;
    const msg = Array.isArray(d)
      ? d.map((e: { loc?: string[]; msg: string }) => `${e.loc?.slice(1).join(".")}: ${e.msg}`).join("; ")
      : d;
    // The dev proxy answers 500/502 with an empty body when the backend is down.
    throw new Error(msg ?? `The analysis API did not answer (HTTP ${res.status}). Is the backend running?`);
  }
  return res.json() as Promise<T>;
}

const post = <T,>(path: string, body: unknown, headers: Record<string, string> = {}) =>
  request<T>(path, { method: "POST", headers: { "Content-Type": "application/json", ...headers }, body: JSON.stringify(body) });

export type TestnetValidation = {
  analysis_id: string; feasibility_validated: boolean; not_validated_because: string[]; tested_conditions: string[]; not_covered: string[]; statement: string;
  run: { network: string; horizon: string; executed_at: string; plan_transactions: { seq: number; kind: string; hash: string; ledger: number; fee_charged: number }[];
         expected: { total_operations: number; fee_stroops: number }; observed: { fee_stroops: number; operations: number };
         probes: { batching: { hash: string; fee_charged: number; operation_count: number } } };
};

export const api = {
  create: (body: RequestBody, key: string) => post<Analysis>("/analyses", body, { "Idempotency-Key": key }),
  get: (id: string) => request<Analysis>(`/analyses/${encodeURIComponent(id)}`),
  list: () => request<Summary[]>("/analyses?limit=200"),
  questions: (id: string) => request<{ questions: Question[] }>(`/analyses/${encodeURIComponent(id)}/questions`),
  evidence: (id: string) => request<unknown>(`/analyses/${encodeURIComponent(id)}/evidence`),
  sensitivity: (id: string, changes: Record<string, unknown>) => post<Sensitivity>(`/analyses/${encodeURIComponent(id)}/sensitivity`, { changes }),
  plan: (id: string) => request<Player>(`/analyses/${encodeURIComponent(id)}/plan`),
  trace: async (id: string) => ((await request<{ calculation_trace: Trace | null }>(`/analyses/${encodeURIComponent(id)}/evidence`)).calculation_trace),
  planComparison: (id: string, body: unknown) => post<PlanComparison>(`/analyses/${encodeURIComponent(id)}/plan-comparison`, body),
  decision: (id: string, body: DecisionBody) => post<Decision>(`/analyses/${encodeURIComponent(id)}/decision`, body),
  findings: (id: string) => request<Findings>(`/analyses/${encodeURIComponent(id)}/findings`),
  signals: (id: string) => request<Signals>(`/analyses/${encodeURIComponent(id)}/signals`),
  normalization: (id: string) => request<Normalization>(`/analyses/${encodeURIComponent(id)}/normalization`),
  validation: (id: string) => request<TestnetValidation>(`/analyses/${encodeURIComponent(id)}/validation`),
  confidence: (id: string) => request<Confidence>(`/analyses/${encodeURIComponent(id)}/confidence`),
  monteCarloDefaults: (id: string) => request<MonteCarloDefaults>(`/analyses/${encodeURIComponent(id)}/monte-carlo/defaults`),
  monteCarlo: (id: string, body: unknown) => post<MonteCarlo>(`/analyses/${encodeURIComponent(id)}/monte-carlo`, body),
  batch: (analysis_ids: string[]) => post<Batch>("/analyses/batch-comparison", { analysis_ids }),
  profiles: (id: string) => request<Profiles>(`/analyses/${encodeURIComponent(id)}/profiles`),
  glossary: () => request<Glossary>("/glossary"),
  recorded: (id: string) => request<RecordedInfo>(`/analyses/${encodeURIComponent(id)}/recorded`),
  sideBySide: (left_id: string, right_id: string) => post<SideBySide>("/analyses/side-by-side", { left_id, right_id }),
  compare: (left_id: string, right_id: string) => post<Comparison>("/analyses/compare", { left_id, right_id }),
};
