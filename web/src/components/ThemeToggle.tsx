import { useEffect, useId, useState } from "react";
import { flushSync } from "react-dom";
import { copy } from "../copy";

type Theme = "light" | "dark";

type TransitionDocument = Document & {
  startViewTransition?: (update: () => void) => { ready: Promise<void> };
};

function readTheme(): Theme {
  try {
    const stored = localStorage.getItem("lastro-tema");
    if (stored === "dark" || stored === "light") return stored;
  } catch {
    // Sem armazenamento, segue a preferência do sistema.
  }
  return typeof matchMedia === "function" && matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function readDom(): Theme {
  return document.documentElement.dataset.theme === "dark" ? "dark" : "light";
}

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(readTheme);
  const maskId = useId();

  useEffect(() => {
    const sync = () =>
      setTheme((current) => (document.documentElement.dataset.theme === current ? current : readDom()));
    window.addEventListener("lastro-theme", sync);
    return () => window.removeEventListener("lastro-theme", sync);
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.dispatchEvent(new Event("lastro-theme"));
    try {
      localStorage.setItem("lastro-tema", theme);
    } catch {
      // O tema escolhido continua valendo nesta página.
    }
  }, [theme]);

  function toggle(event: React.MouseEvent<HTMLButtonElement>) {
    const next: Theme = theme === "light" ? "dark" : "light";
    const doc = document as TransitionDocument;
    const reduced = typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced || !doc.startViewTransition) {
      setTheme(next);
      return;
    }
    const box = event.currentTarget.getBoundingClientRect();
    const x = box.left + box.width / 2;
    const y = box.top + box.height / 2;
    const radius = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
    const transition = doc.startViewTransition(() => {
      flushSync(() => setTheme(next));
      document.documentElement.dataset.theme = next;
    });
    transition.ready
      .then(() => {
        document.documentElement.animate(
          { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${radius}px at ${x}px ${y}px)`] },
          { duration: 700, easing: "cubic-bezier(.65,0,.35,1)", pseudoElement: "::view-transition-new(root)" },
        );
      })
      .catch(() => undefined);
  }

  return (
    <button
      className="theme-toggle"
      type="button"
      aria-label={theme === "light" ? copy.general.darkTheme : copy.general.lightTheme}
      onClick={toggle}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <mask id={maskId}>
          <rect x="0" y="0" width="24" height="24" fill="#fff" />
          <circle className="moon-mask" cx="24" cy="0" r="7" fill="#000" />
        </mask>
        <circle className="sun-core" cx="12" cy="12" r="5" fill="currentColor" mask={`url(#${maskId})`} />
        <g className="sun-rays" stroke="currentColor" strokeWidth="2" strokeLinecap="round" fill="none">
          <path d="M12 1.5v2.5M12 20v2.5M1.5 12h2.5M20 12h2.5M4.6 4.6l1.8 1.8M17.6 17.6l1.8 1.8M4.6 19.4l1.8-1.8M17.6 6.4l1.8-1.8" />
        </g>
      </svg>
    </button>
  );
}
