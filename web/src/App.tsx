import { lazy, Suspense, useEffect, useState } from "react";
import { Link, NavLink, Route, Routes, useLocation } from "react-router-dom";
import Home from "./pages/Home";
import HowItWorks from "./pages/HowItWorks";
import Concepts from "./pages/Concepts";
import StaticGraphPage from "./pages/StaticGraphPage";
import Results from "./pages/Results";
import CaseStudy from "./pages/CaseStudy";
import Sources from "./pages/Sources";
import Roadmap from "./pages/Roadmap";
import About from "./pages/About";
import { setTheme, useTheme } from "./theme";
import { LIVE_MODE } from "./config";

const GraphPage = LIVE_MODE ? lazy(() => import("./pages/GraphPage")) : StaticGraphPage;

const LINKS = [
  { to: "/", label: "Ask", end: true },
  { to: "/architecture", label: "Architecture" },
  { to: "/graph", label: "Graph" },
  { to: "/concepts", label: "Concepts" },
  { to: "/results", label: "Results" },
  { to: "/case-study", label: "Case study" },
  { to: "/sources", label: "Sources" },
  { to: "/roadmap", label: "Roadmap" },
  { to: "/about", label: "About" },
];

function ThemeIcon({ dark }: { dark: boolean }) {
  return dark ? (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
    </svg>
  ) : (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
      <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />
    </svg>
  );
}

export default function App() {
  const [open, setOpen] = useState(false);
  const { pathname, hash } = useLocation();
  const theme = useTheme();

  useEffect(() => {
    setOpen(false);
    if (hash) {
      requestAnimationFrame(() => document.getElementById(decodeURIComponent(hash.slice(1)))?.scrollIntoView());
    } else window.scrollTo(0, 0);
  }, [pathname, hash]);

  return (
    <>
      <header className="nav">
        <div className="container nav-inner">
          <Link to="/" className="brand">
            <span className="brand-mark">MG</span>
            MythosGraph
          </Link>
          <nav className={`nav-links ${open ? "open" : ""}`} aria-label="Main">
            {LINKS.map((l) => (
              <NavLink key={l.to} to={l.to} end={l.end}>
                {l.label}
              </NavLink>
            ))}
          </nav>
          <div className="nav-actions">
            <button
              type="button"
              className="icon-btn"
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
              onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
            >
              <ThemeIcon dark={theme === "dark"} />
            </button>
            <button type="button" className="icon-btn nav-toggle" aria-label="Menu" aria-expanded={open} onClick={() => setOpen((v) => !v)}>
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
                <path d="M4 7h16M4 12h16M4 17h16" />
              </svg>
            </button>
          </div>
        </div>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/architecture" element={<HowItWorks />} />
          <Route path="/how-it-works" element={<HowItWorks />} />
          <Route path="/graph" element={<Suspense fallback={<div className="container">Loading graph…</div>}><GraphPage /></Suspense>} />
          <Route path="/concepts" element={<Concepts />} />
          <Route path="/results" element={<Results />} />
          <Route path="/case-study" element={<CaseStudy />} />
          <Route path="/sources" element={<Sources />} />
          <Route path="/roadmap" element={<Roadmap />} />
          <Route path="/about" element={<About />} />
          <Route path="*" element={<Home />} />
        </Routes>
      </main>
      <footer>
        <div className="container">
          <span>MythosGraph · evidence-grounded question answering over Greek mythology</span>
          <span>Texts: Perseus Digital Library (CC BY-SA 4.0), Project Gutenberg</span>
        </div>
      </footer>
    </>
  );
}
