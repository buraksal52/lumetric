import { useEffect, useState } from "react";
import { AnalysisForm } from "./components/AnalysisForm";
import { AnalysisHistory } from "./components/AnalysisHistory";
import { DotMotif } from "./components/DotMotif";
import { ExampleCard } from "./components/ExampleCard";
import { HeroInput } from "./components/HeroInput";
import { ShareView } from "./components/ShareView";
import { GlossaryPage } from "./components/GlossaryPage";
import { SideBySideView } from "./components/SideBySideView";
import { Report } from "./components/Report";
import { StepCards } from "./components/StepCards";
import { useAnalysisForm } from "./components/useAnalysisForm";

function Nav({ landing = false }: { landing?: boolean }) {
  return (
    <nav className="nav">
      <a className="brand" href="#/">
        <svg viewBox="0 0 24 24" aria-hidden="true">{[4, 12, 20].map((y) => <g key={y}><circle cx="6" cy={y} r="2.6" /><circle cx="18" cy={y} r="2.6" /></g>)}<circle cx="12" cy="12" r="2.6" /></svg>
        Lumetric
      </a>
      <span className="links">
        <a href="#/history">History</a>
        <a href="#/glossary">Glossary</a>
        {!landing && <a className="btn primary" href="#/">New analysis</a>}
      </span>
    </nav>
  );
}

function Home() {
  const form = useAnalysisForm();
  return (
    <>
      <header className="shell hero">
        <Nav landing />
        <div className="hero-grid">
          <div>
            <h1>How much would it cost to fake that volume?</h1>
            <p className="lead">Paste a Stellar address. See its payment volume and what it would cost to fake it.</p>
            <HeroInput form={form} />
          </div>
          <ExampleCard />
        </div>
        <DotMotif />
      </header>
      <main className="shell">
        <section className="block" aria-labelledby="adjust">
          <div className="section-head"><h2 id="adjust">Adjust the analysis</h2><p>Change the asset, the dates or the assumptions. The last 7 days are selected to start with.</p></div>
          <AnalysisForm form={form} />
        </section>
        <section className="block" aria-labelledby="customer">
          <div className="section-head"><h2 id="customer">A number is not a customer</h2><p>Observation, assumption and unknown stay separate from the first screen to the evidence file.</p></div>
          <StepCards />
        </section>
      </main>
      <footer className="shell">Built on Stellar Horizon data</footer>
    </>
  );
}

export function App() {
  const [hash, setHash] = useState(location.hash);
  useEffect(() => {
    // Switching a tab inside one report keeps the scroll position; a new page starts at the top.
    const page = (h: string) => /^#\/analysis\/[\w-]+/.exec(h)?.[0] ?? h;
    let last = location.hash;
    const on = () => { setHash(location.hash); if (page(last) !== page(location.hash)) window.scrollTo(0, 0); last = location.hash; };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  const share = /^#\/share\/([\w-]+)/.exec(hash);
  if (share) return <ShareView key={share[1]} id={share[1]} />;
  const report = /^#\/analysis\/([\w-]+)(?:\/([\w-]+))?/.exec(hash);
  if (report) return <><div className="topbar"><Nav /></div><Report key={report[1]} id={report[1]} part={report[2]} /></>;
  const sbs = /^#\/side-by-side\/([\w-]+)\/([\w-]+)/.exec(hash);
  if (sbs) return <><div className="topbar"><Nav /></div><main className="page"><SideBySideView key={sbs[1] + sbs[2]} left={sbs[1]} right={sbs[2]} /></main></>;
  const gloss = /^#\/glossary(?:\/([\w-]+))?$/.exec(hash);
  if (gloss) return <><div className="topbar"><Nav /></div><main className="page"><GlossaryPage key={gloss[1] ?? ""} focus={gloss[1]} /></main></>;
  if (hash === "#/history") return <><div className="topbar"><Nav /></div><main className="page"><div className="section-head"><h2>Analysis history</h2><p>Each entry is its own snapshot. Nothing is merged or recalculated.</p></div><AnalysisHistory /></main></>;
  return <Home />;
}
