import { Link, useNavigate } from "@tanstack/react-router";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import type { components } from "../api/schema";
import { useSessionIdentity } from "../api/session";
import { AppShell } from "../components/AppShell";
import { Banner } from "../components/Banner";
import { EmptyState } from "../components/EmptyState";
import { ListSkeleton } from "../components/ListSkeleton";
import { ManagerTabs } from "../components/ManagerTabs";
import { OfficeClients } from "../components/OfficeClients";
import { copy } from "../copy";
import { previousPeriod } from "../format/formatDate";
import { type MonthSituation, SituationColumn } from "./accountant/SituationColumn";

type Client = components["schemas"]["ClientListItem"];
type Role = "manager" | "accountant";

export interface PortfolioPageProps {
  apiClient: ApiClient;
  audience: Role;
  now?: Date;
}

export function PortfolioPage({ apiClient, audience, now }: PortfolioPageProps) {
  const navigate = useNavigate();
  const [clients, setClients] = useState<Client[] | null>(null);
  const [situations, setSituations] = useState<Map<string, MonthSituation>>(() => new Map());
  const [listError, setListError] = useState("");
  const [signOutError, setSignOutError] = useState("");
  const [signingOut, setSigningOut] = useState(false);
  const latestLoad = useRef(0);
  const latestSituationLoad = useRef(0);
  const [query, setQuery] = useState("");
  const period = useMemo(() => previousPeriod(now ?? new Date()), [now]);
  const situationHeader = copy.accountant.columnSituation.replace("{period}", period);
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
  const found = shown?.filter((client) => client.name.toLowerCase().includes(query.trim().toLowerCase())) ?? null;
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

  const loadSituations = useCallback(() => {
    latestSituationLoad.current += 1;
    const load = latestSituationLoad.current;
    apiClient
      .GET("/api/v1/portfolio/situation", { params: { query: { period } } })
      .then(({ data }) => {
        if (load !== latestSituationLoad.current) return;
        if (data) {
          setSituations(new Map(data.map((item) => [item.client_id, item])));
        }
      })
      .catch(() => {
        // Auxiliary request: failures stay silent so the client list remains usable.
      });
  }, [apiClient, period]);

  const handleReload = useCallback(() => {
    loadClients();
    loadSituations();
  }, [loadClients, loadSituations]);

  useEffect(() => {
    loadClients();
    return () => {
      // Any answer still on the way is ignored.
      latestLoad.current += 1;
    };
  }, [loadClients]);

  useEffect(() => {
    loadSituations();
    return () => {
      latestSituationLoad.current += 1;
    };
  }, [loadSituations]);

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
    <AppShell
      onSignOut={handleSignOut}
      signingOut={signingOut}
      identity={identity}
      nav={audience === "manager" || managerOwn ? <ManagerTabs /> : undefined}
    >
      <div className="ph">
        <div>
          <h1>{texts.title}</h1>
          <p className="page-lede">{texts.portfolioDescription}</p>
        </div>
      </div>
      {error && <Banner role="alert">{error}</Banner>}
      {audience === "manager" ? (
        <OfficeClients
          apiClient={apiClient}
          clients={shown}
          loadFailed={listError !== ""}
          identity={identity}
          onReload={handleReload}
          situationHeader={situationHeader}
          situations={situations}
        />
      ) : (
        <>
          {!shown && !error && <ListSkeleton />}
          {shown?.length === 0 && (
            <div className="card">
              <EmptyState>{emptyText}</EmptyState>
            </div>
          )}
          {shown && shown.length > 0 && (
            <section className="stack" aria-label={texts.portfolio}>
              <div className="section-head">
                <h2>{texts.portfolio}</h2>
                <span className="muted sm">{`${shown.length} ${copy.accountant.clientsCount}`}</span>
              </div>
              <div className="field search-field">
                <label htmlFor="portfolio-search">{copy.accountant.searchClient}</label>
                <input
                  id="portfolio-search"
                  type="search"
                  value={query}
                  onChange={(event) => setQuery(event.target.value)}
                  placeholder={copy.accountant.searchPlaceholder}
                  autoComplete="off"
                />
              </div>
              <div className="card t">
                <table className="data-table" aria-label={texts.portfolio}>
                  <thead>
                    <tr>
                      <th scope="col">{copy.accountant.columnClient}</th>
                      <th scope="col">{situationHeader}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {found?.map((client) => (
                      <tr className="row-link" key={client.id}>
                        <td className="cell-wrap" data-l={copy.accountant.columnClient}>
                          <Link
                            className="row-link-target client-name-link"
                            to="/contador/clientes/$clientId"
                            params={{ clientId: client.id }}
                            state={{ voltar: area }}
                          >
                            {client.name}
                          </Link>
                        </td>
                        <td className="cell-wrap" data-l={situationHeader}>
                          <SituationColumn situation={situations.get(client.id)} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                {found?.length === 0 && <p className="muted list-empty">{copy.accountant.noSearchResult}</p>}
              </div>
            </section>
          )}
        </>
      )}
    </AppShell>
  );
}
