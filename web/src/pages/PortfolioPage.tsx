import { Link, useNavigate } from "@tanstack/react-router";
import { useCallback, useEffect, useRef, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import type { components } from "../api/schema";
import { useSessionIdentity } from "../api/session";
import { AppShell } from "../components/AppShell";
import { ManagerTabs } from "../components/ManagerTabs";
import { OfficeClients } from "../components/OfficeClients";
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
  const [listError, setListError] = useState("");
  const [signOutError, setSignOutError] = useState("");
  const [signingOut, setSigningOut] = useState(false);
  const latestLoad = useRef(0);
  const texts = audience === "manager" ? copy.manager : copy.accountant;
  const error = signOutError || listError;
  // In the accountant area the API lists every client to a manager, so the manager's own
  // clients are filtered here by responsible; an accountant already gets only its own.
  // The manager area uses the role to show its actions and to mark the signed-in person.
  const identity = useSessionIdentity(apiClient);
  const managerOwn = audience === "accountant" && identity?.role === "manager";
  const settled = audience === "manager" || identity !== undefined;
  const shown =
    clients && settled
      ? clients.filter((client) => !managerOwn || client.responsible?.username === identity?.username)
      : null;
  const emptyText = managerOwn ? copy.manager.ownEmpty : texts.emptyPortfolio;
  const area = audience === "manager" ? "/chefe" : "/contador";

  // Also reloads after a change; the list on screen stays until the new answer arrives.
  const loadClients = useCallback(() => {
    latestLoad.current += 1;
    const load = latestLoad.current;
    apiClient
      .GET("/api/v1/clients")
      .then(({ data, error: problem, response }) => {
        if (load !== latestLoad.current) return;
        if (response.status === 401) {
          void navigate({ to: "/entrar", state: { motivo: problemMessage(problem, response) } });
        } else if (data) {
          setClients(data);
          setListError("");
        } else {
          setListError(problemMessage(problem, response));
        }
      })
      .catch(() => {
        if (load === latestLoad.current) setListError(copy.general.networkError);
      });
  }, [apiClient, navigate]);

  useEffect(() => {
    loadClients();
    return () => {
      // Any answer still on the way is ignored.
      latestLoad.current += 1;
    };
  }, [loadClients]);

  async function handleSignOut() {
    setSigningOut(true);
    try {
      const { error: problem, response } = await apiClient.DELETE("/api/v1/session");
      if (response.status === 204 || response.status === 401) {
        await navigate({ to: "/entrar" });
      } else {
        setSignOutError(problemMessage(problem, response));
      }
    } catch {
      setSignOutError(copy.general.networkError);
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
      {audience === "manager" ? (
        <OfficeClients
          apiClient={apiClient}
          clients={shown}
          loadFailed={listError !== ""}
          identity={identity}
          onReload={loadClients}
        />
      ) : (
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
      )}
    </AppShell>
  );
}
