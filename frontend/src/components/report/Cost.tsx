import type { Analysis } from "../../api/client";
import { label, xlm } from "../../copy";
import { assetLabel, units } from "../../format";
import { NetworkParametersPanel } from "../NetworkParametersPanel";
import { NormalizationPanel } from "../NormalizationPanel";
import { PlanComparisonPanel } from "../PlanComparisonPanel";
import { PlayerPanel } from "../PlayerPanel";
import { MonteCarloPanel } from "../MonteCarloPanel";
import { ProfilesPanel } from "../ProfilesPanel";
import { CostBreakdown, SensitivityPanel } from "../SensitivityPanel";
import { Fold, Section } from "./ui";

export function Cost({ rec }: { rec: Analysis }) {
  const req = rec.request, result = rec.result, sc = result?.scenario;
  const unit = assetLabel(req.asset.type === "native" ? "native" : `${req.asset.code}:${req.asset.issuer}`);
  const act = result?.observations?.activity;
  if (rec.status === "failed" || !result || !sc) return <p className="sec">There is no cost result for this analysis.</p>;
  const reserve = result.network_parameters?.base_reserve_stroops;
  return (
    <>
      <Section id="breakdown" title="What it would cost" help="estimated_total">
        <p className="total">{sc.estimated_total_stroops === null ? "No total" : `${units(sc.estimated_total_stroops)} XLM`}</p>
        {act?.payment_count === 0 && <p>No payments were observed, so these figures describe an empty plan.</p>}
        <CostBreakdown scenario={sc} unit={unit} />
      </Section>
      {act && (
        <Section title="Per unit of activity" help="cost_normalization">
          <p>Observed: {units(act.volume_stroops)} {unit} in {act.payment_count} {act.payment_count === 1 ? "payment" : "payments"} from {act.distinct_payers} {act.distinct_payers === 1 ? "address" : "addresses"}.</p>
          <NormalizationPanel id={rec.id} />
        </Section>
      )}
      <Section id="what-if" title="What if an assumption were different?" help="sensitivity_delta">
        {sc.missing_inputs.length > 0 && <p className="note warn">No total without: {sc.missing_inputs.map(label).join(", ")}. Enter values to see what they would imply.</p>}
        <SensitivityPanel id={rec.id} scenario={sc} unitsNote={`All amounts are XLM. Fee per operation: ${sc.cost_parameters.base_fee_stroops_per_operation === null ? "not provided" : xlm(sc.cost_parameters.base_fee_stroops_per_operation)} (${result.network_parameters?.base_fee_stroops_per_operation?.origin === "fetched" ? "read from the network" : "entered by the user"}).${(sc.cost_parameters as Record<string, unknown>).conversion ? " An asset conversion rate was supplied by the user." : " No asset conversion rate is used."}`} />
      </Section>
      <Section id="profiles" title="Example profiles" help="example_profiles"><ProfilesPanel id={rec.id} /></Section>
      <section className="sec folds">
        <Fold id="range" summary={<h2>Advanced: sampled cost range</h2>}><MonteCarloPanel id={rec.id} /></Fold>
        {act && (
          <Fold id="plans" summary={<h2>Compare other plans</h2>}>
            <PlanComparisonPanel id={rec.id} fetchedReserve={reserve?.origin === "fetched" ? reserve.value : null} />
          </Fold>
        )}
        <Fold id="player" summary={<h2>Step through the plan</h2>}>
          <PlayerPanel id={rec.id} />
          {sc.plan.steps.length > 0 && <ol className="list">{sc.plan.steps.map((s) => <li key={s.kind}>{s.description} ({s.operation_count} {s.operation_count === 1 ? "operation" : "operations"}{s.amount_stroops !== null && `, ${units(s.amount_stroops)} ${unit}`}; assumed)</li>)}</ol>}
        </Fold>
        <Fold id="sources" summary={<h2>Where the fee and reserve came from</h2>}>
          {result.network_parameters ? <NetworkParametersPanel p={result.network_parameters} /> : <p>No source was recorded. The fee entered was {sc.cost_parameters.base_fee_stroops_per_operation === null ? "not provided" : xlm(sc.cost_parameters.base_fee_stroops_per_operation)} per operation.</p>}
        </Fold>
      </section>
      <p className="hint">Scenario: {label(sc.scenario)}, version {sc.scenario_version}.</p>
    </>
  );
}
