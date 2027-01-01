import type { Decision } from "../../api/client";
import { Section } from "./ui";

const LEAD: Record<Decision["band"], string> = {
  within_policy: "Under your policy the stated reward is within what the plan estimate would support. That is one model under stated assumptions, so it is a reason to look further, not a reason to stop looking.",
  caution: "Under your policy this is a borderline case. The estimate neither clearly supports nor clearly argues against the stated reward.",
  outside_policy: "Under your policy the stated reward is above what the plan estimate would support. That can have ordinary explanations, and the model can be wrong about this address.",
  cannot_decide: "The card cannot decide with the information available. Nothing here points either way.",
};

/** What the reader can do after the decision card. Options only; none is recommended and none is a verdict. */
export function NextSteps({ id, band }: { id: string; band: Decision["band"] | null }) {
  return (
    <Section id="next" title="What you can do next">
      <p>{band ? LEAD[band] : "State a reward above to see how it compares with the estimate."}</p>
      <ul className="plainlist next">
        <li><b>Ask for more information.</b> The questions at the end of the Overview are built from what was observed; the answers are what this tool cannot see.</li>
        <li><b>Check the sources.</b> <a href={`#/analysis/${id}/findings`}>Each finding in Payments</a> opens the payments it is based on, with links to the network records.</li>
        <li><b>Try other assumptions.</b> <a href={`#/analysis/${id}/what-if`}>Change an input in the Cost tab</a> and see which ones move the estimate and which do not.</li>
        <li><b>Hand it to a person.</b> <a href={`#/share/${id}`}>The shareable report</a> and the evidence file in the Evidence tab are made for a manual review.</li>
      </ul>
      <p className="hint">A false positive is possible in either direction: an unusual pattern can be ordinary activity, and an ordinary-looking one can be something else. This tool supports a decision; it makes none.</p>
    </Section>
  );
}
