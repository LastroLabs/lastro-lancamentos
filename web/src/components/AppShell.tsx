import type { ReactNode } from "react";
import { copy } from "../copy";
import { Brand } from "./Brand";
import { ThemeToggle } from "./ThemeToggle";

export interface AppShellProps {
  children: ReactNode;
  onSignOut?: () => void;
  signingOut?: boolean;
}

export function AppShell({ children, onSignOut, signingOut = false }: AppShellProps) {
  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <Brand />
          <div className="topbar-actions">
            <ThemeToggle />
            {onSignOut && (
              <button className="button button-small" type="button" onClick={onSignOut} disabled={signingOut}>
                {copy.general.signOut}
              </button>
            )}
          </div>
        </div>
      </header>
      <main className="page">{children}</main>
    </>
  );
}
