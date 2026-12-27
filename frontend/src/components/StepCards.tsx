const dots = (d: string, color: string, extra = "") => <path d={d} stroke={color} className={`trail ${extra}`} />;

export function StepCards() {
  return (
    <div className="cards">
      <article className="card mint">
        <svg viewBox="0 0 320 250" aria-hidden="true">
          {[40, 120, 200, 280].map((x) => [-12, 0, 12].map((o) => (
            <g key={`${x}${o}`}>{dots(`M${x + o} 14 C ${x + o * 4} 130, 160 150, 160 232`, "#33634f")}</g>
          )))}
          <circle cx="160" cy="232" r="15" fill="#33634f" className="pulse" />
        </svg>
        <h3>Pick an address</h3>
        <p>Choose a target, a UTC period and an asset. Payments are read from Horizon; nothing is signed or written on chain.</p>
      </article>
      <article className="card forest">
        <svg viewBox="0 0 320 250" aria-hidden="true">
          {[30, 56, 82, 160, 186, 212].map((y) => <g key={y}>{dots(`M0 ${y} C 100 ${y - 8}, 220 ${y + 8}, 320 ${y}`, "#7fae97", "slow")}</g>)}
          {dots("M0 122 C 120 118, 210 100, 320 228", "#ff7a5c")}
        </svg>
        <h3>See what was observed</h3>
        <p>Volume, payments, payer addresses, daily shape, funders and fee payers. What could not be established says so.</p>
      </article>
      <article className="card dark">
        <svg viewBox="0 0 320 250" aria-hidden="true">
          {[30, 56, 82, 160, 186, 212].map((y) => <g key={y}>{dots(`M0 ${y} C 100 ${y + 8}, 220 ${y - 8}, 320 ${y}`, "#6d625d", "slow")}</g>)}
          {dots("M0 225 C 80 190, 130 112, 200 108", "#ff7a5c")}
          {dots("M200 108 C 240 106, 280 112, 320 118", "#b5f0c0")}
        </svg>
        <h3>Price the imitation</h3>
        <p>One defined plan, its cost and every assumption behind it. You decide what to ask next.</p>
      </article>
    </div>
  );
}
