import React from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/newsreader";
import "@fontsource-variable/instrument-sans";
import { App } from "./App";
import "./styles.css";
import "./report.css";

createRoot(document.getElementById("root")!).render(<React.StrictMode><App /></React.StrictMode>);
