import type { ReactNode } from "react";
import type { SessionIdentity } from "../api/session";
import { copy } from "../copy";
import { Brand } from "./Brand";
import { Icon } from "./Icon";
import { ThemeToggle } from "./ThemeToggle";

export interface AppShellProps {
  children: ReactNode;
  onSignOut?: () => void;
  signingOut?: boolean;
  identity?: SessionIdentity | null;
  /** Menu do centro da barra (DESIGN.md: "menu no centro"); hoje só o do chefe. */
  nav?: ReactNode;
}

/** Barra superior de 56 px em azul-marinho: logotipo, quem entrou, tema e Sair (DESIGN.md, "Layout"). */
export function AppShell({ children, onSignOut, signingOut = false, identity, nav }: AppShellProps) {
  return (
    <>
      <header className="topbar">
        <div className="topbar-inner">
          <Brand variant="dark" height={30} />
          {nav}
          <div className="topbar-actions">
            {identity && (
              <>
                <div className="who">
                  <b>{identity.name}</b>
                  {` · ${identity.role === "manager" ? copy.general.roleManager : copy.general.roleAccountant}`}
                  <br />
                  <span>{identity.firm_name}</span>
                </div>
                <span
                  className="avatar"
                  role="img"
                  aria-label={`${identity.name}, ${identity.role === "manager" ? copy.general.roleManager : copy.general.roleAccountant}, ${identity.firm_name}`}
                  title={`${identity.name} · ${identity.firm_name}`}
                >
                  {(identity.name ?? "").trim().charAt(0).toUpperCase()}
                </span>
              </>
            )}
            <ThemeToggle />
            {onSignOut && (
              <button
                className="button button-small button-ghost-light"
                type="button"
                onClick={onSignOut}
                disabled={signingOut}
              >
                <Icon name="logout" size={16} />
                <span className="signout-label">{copy.general.signOut}</span>
              </button>
            )}
          </div>
        </div>
      </header>
      <main className="page">{children}</main>
    </>
  );
}
