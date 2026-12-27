// UI render check (COV-UI, TRACE-UI, PLAY-UI, PLANCMP-UI): renders the panels' view components with REAL API data and checks the text.
// Not interactive (no clicks) and not a browser. Usage, with the backend on :8000 and an analysis id:
//   cd frontend && npx esbuild ../demo/scripts/ui_render_check.tsx --bundle --platform=node --format=esm --jsx=automatic \
//     --outfile=.render.tmp.mjs --external:react --external:react-dom --banner:js="import{createRequire}from'module';const require=createRequire(import.meta.url);" \
//     && node .render.tmp.mjs ANALYSIS_ID; rm .render.tmp.mjs
import { renderToStaticMarkup } from "react-dom/server";
import { CoveragePanel } from "../../frontend/src/components/CoveragePanel";
import { TraceView } from "../../frontend/src/components/TracePanel";
import { PlayerView } from "../../frontend/src/components/PlayerPanel";
import { ComparisonView } from "../../frontend/src/components/PlanComparisonPanel";

const base = "http://127.0.0.1:8000";
const j = async (u: string, init?: RequestInit) => (await fetch(base + u, init)).json();
const id = process.argv[2];
const text = (h: string) => h.replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
const must = (name: string, html: string, ...needles: string[]) => {
  const t = text(html);
  const miss = needles.filter((n) => !t.includes(n));
  console.log(miss.length ? `FAIL ${name}: missing ${JSON.stringify(miss)}` : `ok   ${name}`);
  if (miss.length) { console.log(t.slice(0, 600)); process.exitCode = 1; }
};
const rec = await j(`/analyses/${id}`);
must("coverage", renderToStaticMarkup(<CoveragePanel report={rec.result.coverage_report} />),
  "Requested:", "stopped: feed exhausted", "Ledger range: 6477592 – 6477596", "Period ended when collected: yes", "Funders: 2 observed", "3 of 3 transactions known");
must("coverage-missing", renderToStaticMarkup(<CoveragePanel report={undefined} />), "No coverage report was stored");
const ev = await j(`/analyses/${id}/evidence`);
must("trace", renderToStaticMarkup(<TraceView t={ev.calculation_trace} />), "All steps are hypothetical", "components add up to the reported total", "transaction fees", "Unknown inputs", "other nonrecoverable: not provided; zero assumed", "300 stroops over 3 of 3 transactions", "1000 stroops for 10 operations", "different operations");
const plan = await j(`/analyses/${id}/plan`);
let last = -1;
const first = renderToStaticMarkup(<PlayerView p={plan} i={0} setI={(n) => (last = n)} />);
must("player step 1", first, "Step 1 of 4", "hypothetical", "Fees so far: 200 stroops", "not calculated");
must("player last", renderToStaticMarkup(<PlayerView p={plan} i={99} setI={() => {}} />), "Step 4 of 4", "Operations so far: 10 of 10", "Fees so far: 1000 stroops");
const noFee = JSON.parse(JSON.stringify(plan)); noFee.steps.forEach((s: any) => (s.cumulative_fee_stroops = null));
must("player unknown fee", renderToStaticMarkup(<PlayerView p={noFee} i={0} setI={() => {}} />), "Fees so far: unknown");
const cmp = await j(`/analyses/${id}/plan-comparison`, { method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ sponsored: { sponsor_access: null }, new_account: { lock_days: "1" }, third_party: {} }) });
must("comparison", renderToStaticMarkup(<ComparisonView out={cmp} />), "controlled_target", "no cost reported", "third_party_target", "not compared", "not the lowest possible");
