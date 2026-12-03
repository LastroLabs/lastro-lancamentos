import { useEffect, useState } from "react";
import { copy } from "../copy";

type Theme = "light" | "dark";

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(() => {
    try {
      return localStorage.getItem("lastro-tema") === "dark" ? "dark" : "light";
    } catch {
      return "light";
    }
  });

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("lastro-tema", theme);
    } catch {
      // The selected theme still works for this page when storage is unavailable.
    }
  }, [theme]);

  return (
    <button
      className="theme-toggle"
      type="button"
      aria-label={theme === "light" ? copy.general.darkTheme : copy.general.lightTheme}
      onClick={() => setTheme((current) => (current === "light" ? "dark" : "light"))}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path
          d="M20 15.5A8.5 8.5 0 0 1 8.5 4 8.5 8.5 0 1 0 20 15.5Z"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        />
      </svg>
    </button>
  );
}
