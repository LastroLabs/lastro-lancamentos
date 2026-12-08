import { Link, useNavigate } from "@tanstack/react-router";
import { useCallback, useEffect, useState } from "react";
import type { ApiClient } from "../../api/client";
import { problemMessage } from "../../api/problem";
import type { components } from "../../api/schema";
import { useSessionIdentity } from "../../api/session";
import { AppShell } from "../../components/AppShell";
import { Banner } from "../../components/Banner";
import { Icon } from "../../components/Icon";
import { ListSkeleton } from "../../components/ListSkeleton";
import { copy } from "../../copy";
import { formatMoney } from "../../format/formatMoney";

type Readiness = components["schemas"]["ExportReadinessResponse"];
type Summary = components["schemas"]["ExportSummaryResponse"];
type LedgerAccount = components["schemas"]["LedgerAccountResponse"];

export interface ExportPageProps {
  apiClient: ApiClient;
  clientId: string;
  period: string;
}

function apiPeriod(value: string): string | null {
  const match = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(value);
  return match && Number(match[1]) > 0 ? `${match[2]}/${match[1]}` : null;
}

function SummaryCard({ item, busy, download }: { item: Summary; busy: boolean; download: (item: Summary) => void }) {
  return (
    <div className="card stack">
      <p>{`${item.lines} ${copy.export.lines}, ${item.transitory_lines} ${copy.export.transitoryLines} · ${copy.export.inflow} ${formatMoney(item.inflow_cents)} · ${copy.export.outflow} ${formatMoney(item.outflow_cents)}`}</p>
      <div className="inline-actions summary-actions">
        <span className="muted">{item.filename}</span>
        <button className="button button-primary" type="button" disabled={busy} onClick={() => download(item)}>
          {copy.export.download}
        </button>
      </div>
    </div>
  );
}

/** Readiness, bank accounts, and immutable exports for one client and month. */
export function ExportPage({ apiClient, clientId, period }: ExportPageProps) {
  const navigate = useNavigate();
  const identity = useSessionIdentity(apiClient);
  const month = apiPeriod(period);
  const [readiness, setReadiness] = useState<Readiness | null>(null);
  const [history, setHistory] = useState<Summary[]>([]);
  const [current, setCurrent] = useState<Summary | null>(null);
  const [accounts, setAccounts] = useState<LedgerAccount[]>([]);
  const [choices, setChoices] = useState<Record<string, string>>({});
  const [editing, setEditing] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const handleProblem = useCallback(
    (problem: unknown, response: Response) => {
      const message = problemMessage(problem, response);
      if (response.status === 401) void navigate({ to: "/entrar", state: { motivo: message } });
      else setError(message);
    },
    [navigate],
  );

  const loadAccounts = useCallback(async () => {
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.GET("/api/v1/clients/{client_id}/chart-of-accounts", {
        params: { path: { client_id: clientId } },
      });
      if (data) setAccounts(data.filter((account) => account.kind === "A"));
      else handleProblem(problem, response);
    } catch {
      setError(copy.general.networkError);
    }
  }, [apiClient, clientId, handleProblem]);

  const loadReadiness = useCallback(async () => {
    if (!month) {
      setError(copy.accountant.invalidPeriod);
      return;
    }
    setReadiness(null);
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.GET("/api/v1/clients/{client_id}/exports/readiness", {
        params: { path: { client_id: clientId }, query: { period: month } },
      });
      if (data) {
        setReadiness(data);
        if (data.bank_accounts.some((bank) => !bank.account_code)) await loadAccounts();
      } else handleProblem(problem, response);
    } catch {
      setError(copy.general.networkError);
    }
  }, [apiClient, clientId, handleProblem, loadAccounts, month]);

  const loadHistory = useCallback(async () => {
    if (!month) return;
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.GET("/api/v1/clients/{client_id}/exports", {
        params: { path: { client_id: clientId }, query: { period: month } },
      });
      if (data) setHistory(data);
      else handleProblem(problem, response);
    } catch {
      setError(copy.general.networkError);
    }
  }, [apiClient, clientId, handleProblem, month]);

  useEffect(() => {
    setLoading(true);
    setReadiness(null);
    setHistory([]);
    setCurrent(null);
    setError("");
    setNotice("");
    void Promise.all([loadReadiness(), loadHistory()]).finally(() => setLoading(false));
  }, [loadReadiness, loadHistory]);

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

  async function saveBank(accountId: string) {
    const accountCode = choices[accountId];
    if (!accountCode || busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.PUT("/api/v1/clients/{client_id}/bank-accounts/{account_id}/ledger-account", {
        params: { path: { client_id: clientId, account_id: accountId } },
        body: { account_code: accountCode },
      });
      if (data) {
        setEditing((previous) => new Set([...previous].filter((id) => id !== accountId)));
        setNotice(copy.export.bankSaved);
        await loadReadiness();
      } else handleProblem(problem, response);
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  async function generate() {
    if (!readiness?.ready || !month || busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/clients/{client_id}/exports", {
        params: { path: { client_id: clientId } },
        body: { period: month },
      });
      if (data) {
        setCurrent(data);
        setNotice(copy.export.generated);
        await loadHistory();
      } else {
        handleProblem(problem, response);
        if (response.status === 409) await loadReadiness();
      }
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  async function download(item: Summary) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.GET("/api/v1/clients/{client_id}/exports/{export_id}/file", {
        params: { path: { client_id: clientId, export_id: item.export_id } },
        parseAs: "blob",
      });
      if (response.ok && data) {
        const blob = data instanceof Blob ? data : new Blob([data]);
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.href = url;
        link.download = item.filename;
        document.body.appendChild(link);
        link.click();
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 0);
      } else {
        let detail: unknown = problem;
        if (problem instanceof Blob) {
          try {
            detail = JSON.parse(await problem.text());
          } catch {
            detail = problem;
          }
        }
        handleProblem(detail, response);
      }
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
          <Link className="crumb" to="/contador/clientes/$clientId/revisao/$period" params={{ clientId, period }}>
            <Icon name="chevL" size={14} />
            {copy.export.backToReview}
          </Link>
          <h1>{copy.export.title}</h1>
          {month && <p className="page-lede">{month}</p>}
        </div>
      </div>
      {error && <Banner role="alert">{error}</Banner>}
      {notice && (
        <Banner kind="success" role="status">
          {notice}
        </Banner>
      )}
      {loading && !error && <ListSkeleton rows={3} />}
      {!loading && readiness && (
        <div className="stack">
          {readiness.missing.length > 0 && (
            <section className="card stack">
              <h2>{copy.export.missingTitle}</h2>
              <ul>
                {readiness.missing.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
              <div className="inline-actions">
                <Link
                  className="button"
                  to="/contador/clientes/$clientId/revisao/$period"
                  params={{ clientId, period }}
                >
                  {copy.export.openReview}
                </Link>
                <Link className="button" to="/contador/clientes/$clientId" params={{ clientId }}>
                  {copy.export.openClient}
                </Link>
              </div>
            </section>
          )}
          {readiness.bank_accounts.length > 0 && (
            <section className="card stack">
              <h2>{copy.export.bankAccountsTitle}</h2>
              {readiness.bank_accounts.map((bank) => {
                const choosing = !bank.account_code || editing.has(bank.bank_account_id);
                return (
                  <div className="stack" key={bank.bank_account_id}>
                    <strong>{bank.nickname}</strong>
                    {bank.account_code && <span>{`${copy.export.currentCode} ${bank.account_code}`}</span>}
                    {choosing ? (
                      <div className="inline-actions">
                        <div className="field">
                          <label htmlFor={`bank-ledger-${bank.bank_account_id}`}>
                            {copy.export.bankLedgerLabel.replace("{bank}", bank.nickname)}
                          </label>
                          <select
                            id={`bank-ledger-${bank.bank_account_id}`}
                            value={choices[bank.bank_account_id] ?? ""}
                            onChange={(event) =>
                              setChoices((previous) => ({ ...previous, [bank.bank_account_id]: event.target.value }))
                            }
                            disabled={busy}
                          >
                            <option value="">{copy.accountant.chooseLedgerAccount}</option>
                            {accounts.map((account) => (
                              <option
                                key={account.id}
                                value={account.classification}
                              >{`${account.classification} ${account.name}`}</option>
                            ))}
                          </select>
                        </div>
                        <button
                          className="button"
                          type="button"
                          disabled={busy || !choices[bank.bank_account_id]}
                          onClick={() => saveBank(bank.bank_account_id)}
                        >
                          {copy.export.save}
                        </button>
                      </div>
                    ) : (
                      <button
                        className="button button-small"
                        type="button"
                        disabled={busy}
                        onClick={() => {
                          setEditing((previous) => new Set([...previous, bank.bank_account_id]));
                          void loadAccounts();
                        }}
                      >
                        {copy.export.change}
                      </button>
                    )}
                  </div>
                );
              })}
            </section>
          )}
          <div className="inline-actions">
            <button
              className="button button-primary"
              type="button"
              disabled={!readiness.ready || busy}
              onClick={generate}
            >
              {copy.export.generate}
            </button>
          </div>
          {current && (
            <section className="stack">
              <h2>{copy.export.latestTitle}</h2>
              <SummaryCard item={current} busy={busy} download={download} />
            </section>
          )}
          <section className="stack">
            <h2>{copy.export.historyTitle}</h2>
            {history.filter((item) => item.export_id !== current?.export_id).length === 0 ? (
              <p>{copy.export.noHistory}</p>
            ) : (
              history
                .filter((item) => item.export_id !== current?.export_id)
                .map((item) => <SummaryCard key={item.export_id} item={item} busy={busy} download={download} />)
            )}
          </section>
        </div>
      )}
    </AppShell>
  );
}
