import { Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import type { components } from "../api/schema";
import { useSessionIdentity } from "../api/session";
import { AppShell } from "../components/AppShell";
import { ManagerTabs } from "../components/ManagerTabs";
import { copy } from "../copy";

type Client = components["schemas"]["ClientListItem"];
type Role = "manager" | "accountant";

export interface PortfolioPageProps {
  apiClient: ApiClient;
  audience: Role;
}

export function PortfolioPage({ apiClient, audience }: PortfolioPageProps) {
  const navigate = useNavigate();
  const [clients, setClients] = useState<Client[] | null>(null);
  const [error, setError] = useState("");
  const [signingOut, setSigningOut] = useState(false);
  const texts = audience === "manager" ? copy.manager : copy.accountant;
  // In the accountant area the API lists every client to a manager, so the manager's own
  // clients are filtered here by responsible; an accountant already gets only its own.
  const identity = useSessionIdentity(apiClient, audience === "accountant");
  const managerOwn = audience === "accountant" && identity?.role === "manager";
  const settled = audience === "manager" || identity !== undefined;
  const shown =
    clients && settled
      ? clients.filter((client) => !managerOwn || client.responsible?.username === identity?.username)
      : null;
  const emptyText = managerOwn ? copy.manager.ownEmpty : texts.emptyPortfolio;
  const area = audience === "manager" ? "/chefe" : "/contador";

  useEffect(() => {
    let active = true;
    apiClient
      .GET("/api/v1/clients")
      .then(({ data, error: problem, response }) => {
        if (!active) return;
        if (response.status === 401) {
          void navigate({ to: "/entrar", state: { motivo: problemMessage(problem, response) } });
        } else if (data) {
          setClients(data);
        } else {
          setError(problemMessage(problem, response));
        }
      })
      .catch(() => {
        if (active) setError(copy.general.networkError);
      });
    return () => {
      active = false;
    };
  }, [apiClient, navigate]);

  async function handleSignOut() {
    setSigningOut(true);
    try {
      const { error: problem, response } = await apiClient.DELETE("/api/v1/session");
      if (response.status === 204 || response.status === 401) {
        await navigate({ to: "/entrar" });
      } else {
        setError(problemMessage(problem, response));
      }
    } catch {
      setError(copy.general.networkError);
    } finally {
      setSigningOut(false);
    }
  }

  return (
    <AppShell onSignOut={handleSignOut} signingOut={signingOut}>
      <div className="page-head">
        <div>
          <h1>{texts.title}</h1>
          <p className="page-lede">{texts.portfolioDescription}</p>
        </div>
      </div>
      {(audience === "manager" || managerOwn) && <ManagerTabs />}
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      <section className="card">
        <h2>{texts.portfolio}</h2>
        {shown?.length === 0 && <p className="muted">{emptyText}</p>}
        {shown && shown.length > 0 && (
          <ul className="portfolio-list">
            {shown.map((client) => (
              <li key={client.id}>
                <Link to="/contador/clientes/$clientId" params={{ clientId: client.id }} state={{ voltar: area }}>
                  {client.name}
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>
    </AppShell>
  );
}
