/** Estimate support: a rule-based label (stored as High / Medium / Low). Dots are a count of how many support rules held, not a score. */
export function SupportDots({ level, name }: { level: "High" | "Medium" | "Low"; name: string }) {
  const n = level === "High" ? 3 : level === "Medium" ? 2 : 1;
  return (
    <span className="cdots">
      <svg width="34" height="10" viewBox="0 0 34 10" aria-hidden="true">{[0, 1, 2].map((i) => <circle key={i} cx={5 + i * 12} cy="5" r="4" className={i < n ? "full" : ""} />)}</svg>
      Estimate support: {name}
    </span>
  );
}
