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
  cost_parameters: Record<string, unknown> & { base_fee_stroops_per_operation: number | null; annual_opportunity_rate: string | null; other_nonrecoverable_stroops: number | null; external_service_stroops: number | null };
  costs: { components: Component[] };
  assumptions: { name: string; statement: string; basis: string }[];
  warnings: string[]; statement: string;
};
export type Result = {
  source?: { base_url: string; collected_at: string };
  observations?: { activity: Activity; excluded: Record<string, number>; duplicates_dropped: number; operations: Operation[] };
  data_quality?: { coverage: "complete" | "partial" | "failed"; pages_fetched: number; records_seen: number; partial_reasons: string[]; unknown_fields: string[]; unsupported: string[] };
  relationships?: Relationships;
  scenario?: Scenario;
  incomplete_reasons?: string[];
};
export type RequestBody = {
  network: "testnet" | "public"; target: string; start: string; end: string; asset: AssetRef;
  scenario: Record<string, unknown>; costs: Record<string, unknown>;
};
export type Analysis = { id: string; created_at: string; status: Status; error: string | null; request: RequestBody; result: Result | null };
export type Summary = {
  id: string; created_at: string; status: Status; network: string; target: string; start: string; end: string;
  asset: string; scenario_status: string | null; estimated_total_stroops: number | null; error: string | null;
};
export type Question = { id: string; kind: string; observation: string; question: string; evidence: string[] };
export type Sensitivity = {
  original_total_stroops: number | null; delta_stroops: number | null; notes: string[];
  changed: { name: string; before: string; after: string }[];
  new: Scenario;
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

export const api = {
  create: (body: RequestBody, key: string) => post<Analysis>("/analyses", body, { "Idempotency-Key": key }),
  get: (id: string) => request<Analysis>(`/analyses/${encodeURIComponent(id)}`),
  list: () => request<Summary[]>("/analyses?limit=200"),
  questions: (id: string) => request<{ questions: Question[] }>(`/analyses/${encodeURIComponent(id)}/questions`),
  evidence: (id: string) => request<unknown>(`/analyses/${encodeURIComponent(id)}/evidence`),
  sensitivity: (id: string, changes: Record<string, unknown>) => post<Sensitivity>(`/analyses/${encodeURIComponent(id)}/sensitivity`, { changes }),
  compare: (left_id: string, right_id: string) => post<Comparison>("/analyses/compare", { left_id, right_id }),
};
