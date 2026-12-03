import { Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import type { components } from "../api/schema";
import { AppShell } from "../components/AppShell";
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

  useEffect(() => {
    let active = true;
    apiClient
      .GET("/api/v1/clients")
      .then(({ data, error: problem, response }) => {
        if (!active) return;
        if (response.status === 401) {
          void navigate({ to: "/entrar", search: { motivo: problemMessage(problem, response) } });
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
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      <section className="card">
        <h2>{texts.portfolio}</h2>
        {clients?.length === 0 && <p className="muted">{texts.emptyPortfolio}</p>}
        {clients && clients.length > 0 && (
          <ul className="portfolio-list">
            {clients.map((client) => (
              <li key={client.id}>
                <Link to="/contador/clientes/$clientId" params={{ clientId: client.id }}>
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
