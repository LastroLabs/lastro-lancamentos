const PATHS = {
  check: ["M4 12.5l5 5L20 6.5"],
  alert: ["M12 3l10 18H2z", "M12 10v5M12 17.6v.4"],
  info: ["M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0", "M12 11v6M12 7.6v.4"],
  x: ["M6 6l12 12M18 6L6 18"],
  upload: ["M12 16V4M7 9l5-5 5 5M4 20h16"],
  file: ["M6 3h8l4 4v14H6z", "M14 3v4h4"],
  link: ["M9 15l6-6", "M11 6l1.5-1.5a4.2 4.2 0 016 6L17 12M13 18l-1.5 1.5a4.2 4.2 0 01-6-6L7 12"],
  copy: ["M8 8h12v12H8z", "M4 16V4h12"],
  send: ["M3 11l18-8-8 18-2-8z"],
  plus: ["M12 5v14M5 12h14"],
  lock: ["M6 11h12v10H6z", "M8.5 11V7.5a3.5 3.5 0 017 0V11"],
  chevR: ["M9 5l7 7-7 7"],
  chevL: ["M15 5l-7 7 7 7"],
  bank: ["M3 10l9-6 9 6M5 10v8M10 10v8M14 10v8M19 10v8M3 21h18"],
  search: ["M4 10.5a6.5 6.5 0 1 0 13 0a6.5 6.5 0 1 0-13 0M15.5 15.5L21 21"],
  logout: ["M10 4H4v16h6", "M9 12h11M16 8l4 4-4 4"],
  chat: ["M4 5h16v11H10l-6 4z"],
  coin: ["M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0", "M12 7v10M14.5 9.5h-3.7a1.6 1.6 0 000 3.2h2.4a1.6 1.6 0 010 3.2H9.5"],
  cart: ["M3 4h3l2 11h10l2-8H7", "M9.5 20v.1M17 20v.1"],
  user: ["M8 8a4 4 0 1 0 8 0a4 4 0 1 0-8 0", "M4 21c0-4.4 3.6-7 8-7s8 2.6 8 7"],
  swap: ["M9 7L4 12l5 5M4 12h16"],
  help: ["M3 12a9 9 0 1 0 18 0a9 9 0 1 0-18 0", "M9.5 9.5a2.5 2.5 0 114 2c-1 .7-1.5 1.2-1.5 2.4M12 17.3v.3"],
  spin: ["M12 3a9 9 0 109 9"],
} as const;

export type IconName = keyof typeof PATHS;

/** Ícone de linha da família do Lastro: grade 24×24, traço 2,2, pontas retas, cor do texto. */
export function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return (
    <svg
      className={name === "spin" ? "icon spin" : "icon"}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="square"
      strokeLinejoin="miter"
      aria-hidden="true"
      focusable="false"
    >
      {PATHS[name].map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  );
}
