import { Link, useNavigate, useRouterState } from "@tanstack/react-router";
import { type FormEvent, useCallback, useEffect, useState } from "react";
import type { ApiClient } from "../../api/client";
import { problemMessage } from "../../api/problem";
import type { components } from "../../api/schema";
import { useSessionIdentity } from "../../api/session";
import { AppShell } from "../../components/AppShell";
import { Banner } from "../../components/Banner";
import { ChartOfAccountsPanel } from "../../components/ChartOfAccountsPanel";
import { Icon } from "../../components/Icon";
import { copy } from "../../copy";
import { formatDate, previousPeriod } from "../../format/formatDate";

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

  const address = link ? `${window.location.origin}/enviar/${encodeURIComponent(link.code)}` : "";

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
      <div className="ph">
        <div>
          <Link className="crumb" to={back}>
            <Icon name="chevL" size={14} />
            {copy.accountant.backToPortfolio}
          </Link>
          <h1>{client?.name ?? copy.accountant.clientDetails}</h1>
          {client && <p className="page-lede">{client.cnpj}</p>}
        </div>
        {client && validPeriod(period) && (
          <Link
            className="button button-primary"
            to="/contador/clientes/$clientId/revisao/$period"
            params={{ clientId, period: `${period.slice(3)}-${period.slice(0, 2)}` }}
          >
            {copy.accountant.reviewMonth}
          </Link>
        )}
      </div>
      {error && <Banner role="alert">{error}</Banner>}
      {notice && (
        <Banner kind="success" role="status">
          {notice}
        </Banner>
      )}
      <div className="client-grid">
        <section className="card stack">
          <h2>{copy.accountant.bankAccounts}</h2>
          {accounts?.length === 0 && <p className="muted">{copy.accountant.emptyBankAccounts}</p>}
          {accounts && accounts.length > 0 && (
            <ul className="account-list">
              {accounts.map((account) => (
                <li key={account.id}>
                  <Icon name="bank" />
                  {`${account.nickname} · ${account.bank} ${account.bank_name}`}
                </li>
              ))}
            </ul>
          )}
        </section>
        <section className="card stack">
          <h2>{copy.accountant.linkPanel}</h2>
          <form className="link-form" onSubmit={generateLink}>
            <div className="field">
              <label htmlFor="link-period">{copy.accountant.period}</label>
              <input
                id="link-period"
                value={period}
                onChange={(event) => setPeriod(event.target.value)}
                inputMode="numeric"
                placeholder={copy.accountant.periodPlaceholder}
              />
            </div>
            <button className="button button-primary" type="submit" disabled={busy}>
              <Icon name="link" />
              {copy.accountant.generateLink}
            </button>
          </form>
          {link && (
            <div className="stack link-result">
              <div className="field">
                <span className="lab">{copy.accountant.linkAddress}</span>
                <div className="link-line">
                  <p className="link-address">{address}</p>
                  <button className="button" type="button" onClick={copyLink}>
                    <Icon name="copy" />
                    {copy.accountant.copyLink}
                  </button>
                </div>
                <span className="hint">{`${copy.accountant.expiresAt} ${formatDate(link.expires_at)}`}</span>
              </div>
              <div className="inline-actions">
                <button
                  className="button button-danger button-small"
                  type="button"
                  onClick={invalidateLink}
                  disabled={busy}
                >
                  {copy.accountant.invalidateLink}
                </button>
                <span className="muted sm">{copy.accountant.invalidateHint}</span>
              </div>
            </div>
          )}
        </section>
      </div>
      {client?.id === clientId && <ChartOfAccountsPanel key={clientId} apiClient={apiClient} clientId={clientId} />}
    </AppShell>
  );
}
