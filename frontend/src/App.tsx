import { useEffect, useState } from "react";
import { AnalysisForm, type Prefill } from "./components/AnalysisForm";
import { AnalysisHistory } from "./components/AnalysisHistory";
import { DotMotif } from "./components/DotMotif";
import { ExampleCard } from "./components/ExampleCard";
import { HeroInput } from "./components/HeroInput";
import { reducedMotion, Reveal } from "./components/motion";
import { Report } from "./components/Report";
import { StepCards } from "./components/StepCards";
import { EXAMPLE } from "./example";

function Nav({ landing = false }: { landing?: boolean }) {
  return (
    <nav className="nav">
      <a className="brand" href="#/">
        <svg viewBox="0 0 24 24" aria-hidden="true">{[4, 12, 20].map((y) => <g key={y}><circle cx="6" cy={y} r="2.6" /><circle cx="18" cy={y} r="2.6" /></g>)}<circle cx="12" cy="12" r="2.6" /></svg>
        Cost-to-Fake
      </a>
      <a href="#/history">History</a>
      {!landing && <a className="btn mint" href="#/">New analysis <span aria-hidden>»</span></a>}
    </nav>
  );
}

function Home() {
  const [target, setTarget] = useState("");
  const [prefill, setPrefill] = useState<Prefill>(null);

  function toForm(kind: "address" | "example") {
    if (kind === "example") setTarget(EXAMPLE.target);
    setPrefill((p) => ({ kind, n: (p?.n ?? 0) + 1 }));
    document.getElementById("start")?.scrollIntoView({ behavior: reducedMotion() ? "auto" : "smooth" });
    document.getElementById("run")?.focus({ preventScroll: true });
  }

  return (
    <div className="landing">
      <header className="hero">
        <div className="hero-wrap">
          <Nav landing />
          <div className="hero-grid">
            <div>
              <h1>How much would it cost to fake that volume?</h1>
              <p className="lead">Paste a Stellar address. See its payment volume and what it would cost to fake it.</p>
              <HeroInput value={target} onChange={setTarget} onSubmit={() => toForm("address")} onExample={() => toForm("example")} />
            </div>
            <ExampleCard />
          </div>
          <DotMotif />
          <p className="credit">Built on Stellar Horizon data</p>
        </div>
      </header>
      <main>
        <Reveal id="start" className="page start">
          <div className="section-head stacked"><h2>Start with one address</h2><p>Two short steps. You can leave assumptions empty and still see what happened.</p></div>
          <AnalysisForm target={target} onTarget={setTarget} prefill={prefill} />
        </Reveal>
        <Reveal className="page">
          <div className="section-head"><h2>A number is not<br />a customer</h2><p>Observation, assumption and unknown stay separate from the first screen to the evidence file.</p></div>
          <StepCards />
        </Reveal>
      </main>
    </div>
  );
}

export function App() {
  const [hash, setHash] = useState(location.hash);
  useEffect(() => {
    const on = () => { setHash(location.hash); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  const report = /^#\/analysis\/([\w-]+)/.exec(hash);
  if (report) return <><div className="topbar"><Nav /></div><Report key={report[1]} id={report[1]} /></>;
  if (hash === "#/history") return <><div className="topbar"><Nav /></div><main className="page"><div className="section-head"><h2>Analysis history</h2><p>Each entry is its own snapshot. Nothing is merged or recalculated.</p></div><AnalysisHistory /></main></>;
  return <Home />;
}
