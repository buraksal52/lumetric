import { EXAMPLE } from "../example";
import { short, units } from "../format";
import { AddressMark } from "./AddressMark";

export function ExampleCard() {
  return (
    <aside className="example" aria-labelledby="example-title">
      <div className="label-row">
        <h2 id="example-title" className="pill">Example</h2>
        <span className="addr-cell"><AddressMark address={EXAMPLE.target} size={18} /><span><span className="mono">{short(EXAMPLE.target)}</span> · our own test account</span></span>
      </div>
      <p className="estimate-label">Estimated cost to fake it</p>
      <p className="estimate">{units(EXAMPLE.estimateStroops)} <span>XLM</span></p>
      <dl>
        <div><dt>Observed volume</dt><dd>{units(EXAMPLE.volumeStroops)} XLM</dd></div>
        <div><dt>Payments</dt><dd>{EXAMPLE.payments}, from {EXAMPLE.payerAddresses} addresses</dd></div>
      </dl>
      <p className="caveat">
        An estimate for one stated method: controlled accounts paying and getting the money back, funds locked {EXAMPLE.lockDays} days
        at {EXAMPLE.ratePct}% a year. It does not show that this volume is fake.
      </p>
    </aside>
  );
}
