import type { GlossaryEntry, GlossaryGroup } from "./api/client";

export const GROUP_ORDER: GlossaryGroup[] = ["observed", "assumed", "decision"];

/** Entries whose label, short, why or detail text contain every word of the query (case-insensitive); an empty query keeps all. */
export function filterEntries(entries: Record<string, GlossaryEntry>, query: string): [string, GlossaryEntry][] {
  const words = query.toLowerCase().split(/\s+/).filter(Boolean);
  return Object.entries(entries).filter(([, e]) => {
    const text = `${e.label} ${e.short} ${e.why} ${e.measures} ${e.calculated} ${e.read} ${e.not_mean}`.toLowerCase();
    return words.every((w) => text.includes(w));
  });
}

/** Group the entries as Observed / Assumed / Decision, in that order, keeping the glossary order inside each group; empty groups are omitted. */
export function groupEntries(rows: [string, GlossaryEntry][]): { group: GlossaryGroup; rows: [string, GlossaryEntry][] }[] {
  return GROUP_ORDER.map((group) => ({ group, rows: rows.filter(([, e]) => e.group === group) })).filter((g) => g.rows.length > 0);
}
