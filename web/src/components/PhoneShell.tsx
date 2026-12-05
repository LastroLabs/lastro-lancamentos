import type { ReactNode } from "react";
import { copy } from "../copy";
import { Brand } from "./Brand";
import { ThemeToggle } from "./ThemeToggle";

function initials(name: string): string {
  const letters = name
    .split(/\s+/)
    .filter((word) => word.length > 2)
    .slice(0, 2)
    .map((word) => word[0]?.toUpperCase() ?? "")
    .join("");
  return letters || copy.general.brand[0] || "L";
}

export interface PhoneShellProps {
  name?: string;
  sub?: string;
  children: ReactNode;
}

/** Tela do cliente: moldura de 360 px no computador, largura total no celular (DESIGN.md, "Layout"). */
export function PhoneShell({ name, sub, children }: PhoneShellProps) {
  return (
    <div className="phone-wrap">
      <div className="phone">
        <header className="phone-head">
          <span className="monogram" aria-hidden="true">
            {initials(name ?? copy.general.brand)}
          </span>
          <div className="phone-head-text">
            <b>{name ?? copy.general.brand}</b>
            {sub && <span>{sub}</span>}
          </div>
          <ThemeToggle />
        </header>
        <main className="phone-main">{children}</main>
        <footer className="phone-foot">
          <span>{copy.general.madeWith}</span>
          <Brand variant="light" height={16} />
        </footer>
      </div>
    </div>
  );
}
