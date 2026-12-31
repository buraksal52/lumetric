// Splits the payments the target sent into those that went back to a drawn payer address and the rest. Pure; used by FlowGraph.
export type Sent = { operation_id: string; recipient: string; amount_stroops: number; source_url: string | null };

export function splitSent<T extends Sent>(sent: T[], drawnPayers: Set<string>, allPayers: Set<string>) {
  const back = new Map<string, T[]>();
  const others: T[] = [];
  let hiddenPayerReturns = 0;
  for (const o of sent) {
    if (drawnPayers.has(o.recipient)) back.set(o.recipient, [...(back.get(o.recipient) ?? []), o]);
    else if (allPayers.has(o.recipient)) hiddenPayerReturns += 1;   // paid a payer that is not drawn: counted in a note, not in "other addresses"
    else others.push(o);
  }
  return { back, others, hiddenPayerReturns };
}
