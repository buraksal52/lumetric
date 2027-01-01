import { useEffect, useRef, type MutableRefObject } from "react";
import { createStage, type Scene, type Stage as Engine } from "./engine.ts";
import { reducedMotion } from "../components/motion";

/** The disc canvas. It is mounted once and stays through the whole journey. */
export function Stage({ scene, leaving, label, caption, engine }: {
  scene: Scene; leaving: boolean; label: string; caption: string; engine: MutableRefObject<Engine | null>;
}) {
  const canvas = useRef<HTMLCanvasElement>(null), tip = useRef<HTMLDivElement>(null);
  useEffect(() => {
    engine.current = createStage(canvas.current!, tip.current!, reducedMotion);
    return () => { engine.current?.destroy(); engine.current = null; };
  }, [engine]);
  // the scene is rebuilt on every render; only a changed one is handed to the engine
  const key = JSON.stringify(scene);
  useEffect(() => { if (leaving) engine.current?.leave(); else engine.current?.set(scene); }, [key, leaving, engine]);
  return (
    <div className="stage">
      {caption && <p className="cap">{caption}</p>}
      <canvas ref={canvas} role="img" aria-label={label} />
      <div ref={tip} className="disc-tip" hidden />
    </div>
  );
}
