import { useEffect, useState } from "react";
import { AnalysisForm } from "./components/AnalysisForm";
import { AnalysisHistory } from "./components/AnalysisHistory";
import { HeroStreams } from "./components/HeroStreams";
import { Reveal } from "./components/motion";
import { Report } from "./components/Report";
import { StepCards } from "./components/StepCards";

const scrollTo = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth" });

function Nav() {
  return (
    <nav className="nav">
      <a className="brand" href="#/">
        <svg viewBox="0 0 24 24" aria-hidden="true">{[4, 12, 20].map((y) => <g key={y}><circle cx="6" cy={y} r="2.6" /><circle cx="18" cy={y} r="2.6" /></g>)}<circle cx="12" cy="12" r="2.6" /></svg>
        Cost-to-Fake
      </a>
      <a href="#/history">History</a>
      <a className="btn dark" href="#/">New analysis <span aria-hidden>»</span></a>
    </nav>
  );
}

function Home() {
  return (
    <>
      <header className="hero">
        <div className="hero-copy">
          <Nav />
          <div>
            <h1>How much would it cost to fake that volume?</h1>
            <p>Payment counts and volume do not prove real demand. Cost-to-Fake reads a Stellar address and prices one clearly stated way of imitating its numbers, so you know what to ask before you pay out.</p>
            <div className="chips">
              <button className="btn mint" onClick={() => scrollTo("start")}>Analyze an address <span aria-hidden>»</span></button>
              <a className="btn ghost" href="#/history">See past analyses</a>
            </div>
          </div>
          <p className="hint">Built on Stellar Horizon data · verified on Testnet only</p>
        </div>
        <div className="hero-art">
          <HeroStreams />
          <span className="art-tag t1">observed payments</span>
          <span className="art-tag t2">assumed return</span>
          <span className="art-tag t3">illustration, not data</span>
        </div>
      </header>
      <main>
        <Reveal id="start" className="page">
          <div className="section-head"><h2>Start with<br />one address</h2><p>Two short steps. You can leave assumptions empty and still see what happened.</p></div>
          <AnalysisForm />
        </Reveal>
        <Reveal className="page">
          <div className="section-head"><h2>A number is not<br />a customer</h2><p>Observation, assumption and unknown stay separate from the first screen to the evidence file.</p></div>
          <StepCards />
        </Reveal>
      </main>
    </>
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
