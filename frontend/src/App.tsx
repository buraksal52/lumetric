import { useEffect, useState } from "react";
import { AnalysisHistory } from "./components/AnalysisHistory";
import { GlossaryPage } from "./components/GlossaryPage";
import { Nav } from "./components/Nav";
import { ShareView } from "./components/ShareView";
import { SideBySideView } from "./components/SideBySideView";
import { Journey } from "./journey/Journey";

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
  const sbs = /^#\/side-by-side\/([\w-]+)\/([\w-]+)/.exec(hash);
  if (sbs) return <><Nav /><main className="page"><SideBySideView key={sbs[1] + sbs[2]} left={sbs[1]} right={sbs[2]} /></main></>;
  const gloss = /^#\/glossary(?:\/([\w-]+))?$/.exec(hash);
  if (gloss) return <><Nav /><main className="page"><GlossaryPage key={gloss[1] ?? ""} focus={gloss[1]} /></main></>;
  if (hash === "#/history") return <><Nav /><main className="page"><div className="section-head"><h2>Analysis history</h2><p>Each entry is its own snapshot. Nothing is merged or recalculated.</p></div><AnalysisHistory /></main></>;
  // home and one analysis are the same component in the same place, so the stage is never remounted
  const report = /^#\/analysis\/([\w-]+)(?:\/([\w-]+))?/.exec(hash);
  return <Journey id={report?.[1]} part={report?.[2]} />;
}
