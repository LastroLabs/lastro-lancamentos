import { Link, useNavigate } from "@tanstack/react-router";
import { useCallback, useEffect, useState } from "react";
import type { ApiClient } from "../../api/client";
import { problemMessage } from "../../api/problem";
import { reviewAccountOptions, reviewGroupsView } from "../../api/review";
import type { components } from "../../api/schema";
import { useSessionIdentity } from "../../api/session";
import { AccountPicker } from "../../components/AccountPicker";
import { AppShell } from "../../components/AppShell";
import { Banner } from "../../components/Banner";
import { EmptyState } from "../../components/EmptyState";
import { Icon } from "../../components/Icon";
import { ListSkeleton } from "../../components/ListSkeleton";
import { ReviewBoard } from "../../components/ReviewBoard";
import { copy } from "../../copy";
import { formatMoney } from "../../format/formatMoney";

type Board = components["schemas"]["ReviewBoardResponse"];
type ReviewAction = "aceitar" | "trocar" | "pendente";

export interface ReviewPageProps {
  apiClient: ApiClient;
  clientId: string;
  period: string;
}

function apiPeriod(routePeriod: string): string | null {
  const match = /^(\d{4})-(0[1-9]|1[0-2])$/.exec(routePeriod);
  return match && Number(match[1]) > 0 ? `${match[2]}/${match[1]}` : null;
}

function classificationStatus(status: string): string {
  const names: Record<string, string> = {
    aguardando: copy.accountant.classificationWaiting,
    concluida: copy.accountant.classificationComplete,
    falhou: copy.accountant.classificationFailed,
  };
  return names[status] ?? status;
}

/** The accountant's monthly review, backed by the REV-01 and INT-01 routes. */
export function ReviewPage({ apiClient, clientId, period }: ReviewPageProps) {
  const navigate = useNavigate();
  const identity = useSessionIdentity(apiClient);
  const [board, setBoard] = useState<Board | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [sourceFilter, setSourceFilter] = useState("todas");
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [changeId, setChangeId] = useState<string | null>(null);
  const [accountCode, setAccountCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const month = apiPeriod(period);

  const handleProblem = useCallback(
    (problem: unknown, response: Response) => {
      const message = problemMessage(problem, response);
      if (response.status === 401) void navigate({ to: "/entrar", state: { motivo: message } });
      else setError(message);
    },
    [navigate],
  );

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

  const loadBoard = useCallback(async () => {
    if (!month) {
      setBoard(null);
      setError(copy.accountant.invalidPeriod);
      return;
    }
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.GET("/api/v1/clients/{client_id}/review", {
        params: { path: { client_id: clientId }, query: { period: month } },
      });
      if (data) {
        setBoard(data);
        setSelectedIds(new Set());
      } else {
        setBoard(null);
        handleProblem(problem, response);
      }
    } catch {
      setBoard(null);
      setError(copy.general.networkError);
    }
  }, [apiClient, clientId, handleProblem, month]);

  useEffect(() => {
    setBoard(null);
    setError("");
    setNotice("");
    setSelectedIds(new Set());
    setChangeId(null);
    void loadBoard();
  }, [loadBoard]);

  function toggleSelected(id: string) {
    setSelectedIds((current) => {
      const next = new Set(current);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function selectVisible() {
    if (!board) return;
    const visible = board.groups.ready.items.filter((item) => sourceFilter === "todas" || item.source === sourceFilter);
    setSelectedIds((current) => new Set([...current, ...visible.map((item) => item.transaction_id)]));
  }

  function openChange(id: string) {
    setChangeId(id);
    setAccountCode("");
    setError("");
  }

  async function reviewOne(id: string, action: ReviewAction, code?: string) {
    if (busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/clients/{client_id}/transactions/{transaction_id}/review", {
        params: { path: { client_id: clientId, transaction_id: id } },
        body: { action, ...(code ? { account_code: code } : {}) },
      });
      if (data) {
        setChangeId(null);
        setAccountCode("");
        await loadBoard();
      } else handleProblem(problem, response);
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  async function acceptSelected(ids: string[]) {
    if (busy || ids.length === 0) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/clients/{client_id}/review/accept", {
        params: { path: { client_id: clientId } },
        body: { transaction_ids: ids },
      });
      if (data) await loadBoard();
      else handleProblem(problem, response);
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  async function classifyAgain(statementId: string) {
    if (busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/clients/{client_id}/statements/{statement_id}/classify", {
        params: { path: { client_id: clientId, statement_id: statementId } },
      });
      if (data) {
        setNotice(
          copy.accountant.classificationDone.replace("{ia}", String(data.ia)).replace("{none}", String(data.nenhuma)),
        );
        await loadBoard();
      } else handleProblem(problem, response);
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  async function cancelQuestion(questionId: string) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const { error: problem, response } = await apiClient.POST(
        "/api/v1/clients/{client_id}/questions/{question_id}/cancel",
        { params: { path: { client_id: clientId, question_id: questionId } } },
      );
      if (response.status === 204) await loadBoard();
      else handleProblem(problem, response);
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
          <Link className="crumb" to="/contador/clientes/$clientId" params={{ clientId }}>
            <Icon name="chevL" size={14} />
            {copy.accountant.backToClient}
          </Link>
          <h1>{copy.accountant.reviewBoard}</h1>
          {board && <p className="page-lede">{board.period}</p>}
        </div>
        {board && (
          <Link className="button" to="/contador/clientes/$clientId/exportacao/$period" params={{ clientId, period }}>
            {copy.export.goToExport}
          </Link>
        )}
      </div>
      {error && <Banner role="alert">{error}</Banner>}
      {notice && (
        <Banner kind="success" role="status">
          {notice}
        </Banner>
      )}
      {!board && !error && (
        <>
          <p className="sr-only" role="status">
            {copy.accountant.loadingReview}
          </p>
          <ListSkeleton rows={6} />
        </>
      )}
      {board && (
        <div className="stack">
          {board.statements.length === 0 && (
            <div className="card">
              <EmptyState>{copy.accountant.noStatements}</EmptyState>
            </div>
          )}
          {board.statements.map((statement) => (
            <section className="card" key={statement.statement_id}>
              <div className="section-head">
                <div>
                  <h2>
                    {`${statement.bank_account_nickname}: ${statement.transaction_count} ${copy.accountant.transactions} · ${copy.accountant.bankClosingBalance} ${statement.closing_balance_cents === null ? copy.accountant.notReported : formatMoney(statement.closing_balance_cents)}`}
                  </h2>
                  <p className="muted">
                    <span>
                      {statement.ai_enabled === null
                        ? copy.accountant.aiNotReported
                        : statement.ai_enabled
                          ? copy.accountant.aiEnabled
                          : copy.accountant.aiDisabled}
                    </span>
                    <span>{` · ${classificationStatus(statement.classification)}`}</span>
                  </p>
                </div>
                <button
                  className="button"
                  type="button"
                  disabled={busy}
                  onClick={() => classifyAgain(statement.statement_id)}
                >
                  {copy.accountant.classifyAgain}
                </button>
              </div>
            </section>
          ))}
          {board.statements.length > 0 && (
            <div className="inline-actions tools">
              <div className="field">
                <label htmlFor="review-source">{copy.accountant.filterBySource}</label>
                <select
                  id="review-source"
                  value={sourceFilter}
                  onChange={(event) => setSourceFilter(event.target.value)}
                  disabled={busy}
                >
                  <option value="todas">{copy.accountant.allSources}</option>
                  <option value="regra">{copy.accountant.sourceRule}</option>
                  <option value="historico">{copy.accountant.sourceHistory}</option>
                  <option value="ia">{copy.accountant.sourceAi}</option>
                  <option value="nenhuma">{copy.accountant.sourceNone}</option>
                </select>
              </div>
              <button className="button" type="button" onClick={selectVisible} disabled={busy}>
                {copy.accountant.selectVisible}
              </button>
              <button className="button" type="button" onClick={() => setSelectedIds(new Set())} disabled={busy}>
                {copy.accountant.clearSelection}
              </button>
            </div>
          )}
          {changeId && (
            <section className="card stack" aria-label={copy.accountant.changeAccount}>
              <AccountPicker
                accounts={reviewAccountOptions(board.accounts)}
                value={accountCode}
                onChange={setAccountCode}
              />
              <div className="inline-actions">
                <button
                  className="button button-primary"
                  type="button"
                  disabled={!accountCode || busy}
                  onClick={() => reviewOne(changeId, "trocar", accountCode)}
                >
                  {copy.accountant.confirmChange}
                </button>
                <button className="button" type="button" disabled={busy} onClick={() => setChangeId(null)}>
                  {copy.accountant.cancel}
                </button>
              </div>
            </section>
          )}
          {board.statements.length > 0 && (
            <ReviewBoard
              statements={board.statements}
              groups={reviewGroupsView(board.groups)}
              groupCounts={{
                ready: board.groups.ready.count,
                client_confirmed: board.groups.client_confirmed.count,
                pending: board.groups.pending.count,
              }}
              selectedIds={selectedIds}
              onToggle={toggleSelected}
              sourceFilter={sourceFilter}
              onAccept={acceptSelected}
              onAcceptOne={(id) => reviewOne(id, "aceitar")}
              onCancelQuestion={cancelQuestion}
              onChange={openChange}
              onPending={(id) => reviewOne(id, "pendente")}
              busy={busy}
              reviewedCount={board.reviewed_count}
              totalCount={board.total_count}
              notices={board.notices}
            />
          )}
        </div>
      )}
    </AppShell>
  );
}
