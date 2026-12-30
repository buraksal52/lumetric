import { markBits } from "../scale";

/** A dot pattern generated from the address, in the style of the logo. For recognising it at a glance only. */
export function AddressMark({ address, size = 24 }: { address: string; size?: number }) {
  return (
    <svg className="mark" width={size} height={size} viewBox="0 0 30 30" aria-hidden="true" focusable="false">
      {markBits(address).map((on, i) => <circle key={i} cx={3 + (i % 5) * 6} cy={3 + Math.floor(i / 5) * 6} r={on ? 2.6 : 0.9} opacity={on ? 1 : 0.35} />)}
    </svg>
  );
}
