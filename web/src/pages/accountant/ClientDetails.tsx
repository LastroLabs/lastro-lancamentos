import { useNavigate, useRouterState } from "@tanstack/react-router";
import { type FormEvent, useCallback, useEffect, useMemo, useState } from "react";
import type { ApiClient } from "../../api/client";
import { problemMessage } from "../../api/problem";
import type { components } from "../../api/schema";
import { useSessionIdentity } from "../../api/session";
import { AppShell } from "../../components/AppShell";
import { Banner } from "../../components/Banner";
import { ChartOfAccountsPanel } from "../../components/ChartOfAccountsPanel";
import { copy } from "../../copy";
import { previousPeriod } from "../../format/formatDate";
import { buildPublicUrl } from "../../format/publicUrl";
import { BankAccountsSection } from "./client/BankAccountsSection";
import { ClientHeader } from "./client/ClientHeader";
import type { Feedback } from "./client/feedback";
import { LinkSection } from "./client/LinkSection";
import { PartnersSection } from "./client/PartnersSection";
import { RuleAccountsSection } from "./client/RuleAccountsSection";

type Client = components["schemas"]["ClientDetailResponse"];
type Account = components["schemas"]["BankAccountResponse"];
type ClientLink = components["schemas"]["ClientLinkResponse"];

export interface ClientDetailsProps {
  apiClient: ApiClient;
  clientId: string;
  now: Date;
}

const PORTFOLIOS = ["/chefe", "/contador"] as const;
type Portfolio = (typeof PORTFOLIOS)[number];

function isPortfolio(value: unknown): value is Portfolio {
  return PORTFOLIOS.some((path) => path === value);
}

function validPeriod(value: string): boolean {
  const match = /^(0[1-9]|1[0-2])\/(\d{4})$/.exec(value);
  return Boolean(match && Number(match[2]) > 0);
}

export function ClientDetails({ apiClient, clientId, now }: ClientDetailsProps) {
  const navigate = useNavigate();
  // Back to the list the page was opened from; opened by address, to the area of the role.
  const cameFrom = useRouterState({ select: (state) => state.location.state.voltar });
  const identity = useSessionIdentity(apiClient);
  const back: Portfolio = isPortfolio(cameFrom) ? cameFrom : identity?.role === "manager" ? "/chefe" : "/contador";
  const [client, setClient] = useState<Client | null>(null);
  const [accounts, setAccounts] = useState<Account[] | null>(null);
  const [period, setPeriod] = useState(() => previousPeriod(now));
  const [link, setLink] = useState<ClientLink | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  const handleProblem = useCallback(
    (problem: unknown, response: Response) => {
      const message = problemMessage(problem, response);
      if (response.status === 401) {
        void navigate({ to: "/entrar", state: { motivo: message } });
      } else {
        setError(message);
      }
    },
    [navigate],
  );

  const feedback: Feedback = useMemo(
    () => ({
      start: () => {
        setError("");
        setNotice("");
      },
      problem: (problem, response) => handleProblem(problem, response),
      network: () => setError(copy.general.networkError),
      done: setNotice,
    }),
    [handleProblem],
  );

  const reloadClient = useCallback(async () => {
    const { data } = await apiClient.GET("/api/v1/clients/{client_id}", { params: { path: { client_id: clientId } } });
    if (data) setClient(data);
  }, [apiClient, clientId]);

  const reloadAccounts = useCallback(async () => {
    const { data } = await apiClient.GET("/api/v1/clients/{client_id}/bank-accounts", {
      params: { path: { client_id: clientId } },
    });
    if (data) setAccounts(data);
  }, [apiClient, clientId]);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiClient.GET("/api/v1/clients/{client_id}", { params: { path: { client_id: clientId } } }),
      apiClient.GET("/api/v1/clients/{client_id}/bank-accounts", { params: { path: { client_id: clientId } } }),
    ])
      .then(([clientResult, accountResult]) => {
        if (!active) return;
        if (clientResult.data) setClient(clientResult.data);
        else handleProblem(clientResult.error, clientResult.response);
        if (accountResult.data) setAccounts(accountResult.data);
        else if (clientResult.response.status !== 401) handleProblem(accountResult.error, accountResult.response);
      })
      .catch(() => {
        if (active) setError(copy.general.networkError);
      });
    return () => {
      active = false;
    };
  }, [apiClient, clientId, handleProblem]);

  async function signOut() {
    setSigningOut(true);
    try {
      const { error: problem, response } = await apiClient.DELETE("/api/v1/session");
      if (response.status === 204 || response.status === 401) await navigate({ to: "/entrar" });
      else handleProblem(problem, response);
    } catch {
      setError(copy.general.networkError);
    } finally {
      setSigningOut(false);
    }
  }

  async function generateLink(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setNotice("");
    if (!validPeriod(period)) {
      setError(copy.accountant.invalidPeriod);
      return;
    }
    setBusy(true);
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/clients/{client_id}/links", {
        params: { path: { client_id: clientId } },
        body: { period },
      });
      if (data) setLink(data);
      else handleProblem(problem, response);
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  const address = link ? buildPublicUrl(`/enviar/${encodeURIComponent(link.code)}`) : "";

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(address);
      setNotice(copy.accountant.linkCopied);
    } catch {
      setError(copy.general.copyFailed);
    }
  }

  async function invalidateLink() {
    if (!link) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const { error: problem, response } = await apiClient.DELETE("/api/v1/clients/{client_id}/links/{link_id}", {
        params: { path: { client_id: clientId, link_id: link.id } },
      });
      if (response.status === 204) {
        setLink(null);
        setNotice(copy.accountant.linkInvalidated);
      } else handleProblem(problem, response);
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppShell onSignOut={signOut} signingOut={signingOut} identity={identity}>
      <ClientHeader
        apiClient={apiClient}
        client={client}
        role={identity?.role}
        feedback={feedback}
        onRenamed={setClient}
        clientId={clientId}
        back={back}
        reviewPeriod={validPeriod(period) ? `${period.slice(3)}-${period.slice(0, 2)}` : null}
      />
      {error && <Banner role="alert">{error}</Banner>}
      {notice && (
        <Banner kind="success" role="status">
          {notice}
        </Banner>
      )}
      <div className="client-grid">
        <div className="client-col">
          <BankAccountsSection
            apiClient={apiClient}
            clientId={clientId}
            accounts={accounts}
            feedback={feedback}
            onChanged={reloadAccounts}
          />
          <RuleAccountsSection apiClient={apiClient} clientId={clientId} feedback={feedback} />
          <PartnersSection
            apiClient={apiClient}
            clientId={clientId}
            partners={client?.partners ?? null}
            feedback={feedback}
            onChanged={reloadClient}
          />
        </div>
        <div className="client-col">
          <LinkSection
            period={period}
            link={link}
            address={address}
            busy={busy}
            onPeriodChange={setPeriod}
            onGenerate={generateLink}
            onCopy={copyLink}
            onInvalidate={invalidateLink}
          />
        </div>
      </div>
      {client?.id === clientId && <ChartOfAccountsPanel key={clientId} apiClient={apiClient} clientId={clientId} />}
    </AppShell>
  );
}
