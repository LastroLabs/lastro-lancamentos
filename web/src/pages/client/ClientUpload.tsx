import { useEffect, useState } from "react";
import type { ApiClient } from "../../api/client";
import { problemMessage } from "../../api/problem";
import type { components, paths } from "../../api/schema";
import { Banner } from "../../components/Banner";
import { Brand } from "../../components/Brand";
import { Icon } from "../../components/Icon";
import { ThemeToggle } from "../../components/ThemeToggle";
import { type UploadAccount, UploadForm } from "../../components/UploadForm";
import { UploadResult } from "../../components/UploadResult";
import { copy } from "../../copy";
import { formatDate } from "../../format/formatDate";
import { ClientQuestions } from "./ClientQuestions";

type OpenedLink = components["schemas"]["OpenedLinkResponse"];
type StatementBody =
  paths["/api/v1/publico/{code}/statements"]["post"]["requestBody"]["content"]["multipart/form-data"];

export interface ClientUploadProps {
  apiClient: ApiClient;
  code: string;
}

/** Message for a refused public call. A 404 always means the link is no longer valid. */
function refusalMessage(problem: unknown, response: Response): string {
  const message = problemMessage(problem);
  if (response.status === 404 && message === copy.general.networkError) return copy.client.invalidLink;
  return message;
}

/**
 * Client page opened by the monthly link, without a session (WEB-04). It only calls the
 * `/api/v1/publico/{code}` routes and never shows the code itself.
 */
export function ClientUpload({ apiClient, code }: ClientUploadProps) {
  const [link, setLink] = useState<OpenedLink | null>(null);
  const [accounts, setAccounts] = useState<UploadAccount[] | null>(null);
  const [blocked, setBlocked] = useState("");
  const [refusal, setRefusal] = useState("");
  const [received, setReceived] = useState("");
  const [warnings, setWarnings] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [lastAccount, setLastAccount] = useState("");
  const [formKey, setFormKey] = useState(0);
  const [questionsKey, setQuestionsKey] = useState(0);

  useEffect(() => {
    let active = true;
    const path = { params: { path: { code } } };
    // Opens the link first and asks for the accounts only if it is valid: each 404 counts
    // as a refused attempt in the server's rate limiter, so an invalid link must cost one.
    async function load() {
      const opened = await apiClient.GET("/api/v1/publico/{code}", path);
      if (!active) return;
      if (!opened.data) return setBlocked(refusalMessage(opened.error, opened.response));
      const listed = await apiClient.GET("/api/v1/publico/{code}/bank-accounts", path);
      if (!active) return;
      if (!listed.data) return setBlocked(refusalMessage(listed.error, listed.response));
      setLink(opened.data);
      setAccounts(
        listed.data.map((account) => ({
          id: account.bank_account_id,
          nickname: account.nickname,
          bankCode: account.bank_code,
          bankName: account.bank_name,
        })),
      );
    }
    load().catch(() => {
      if (active) setBlocked(copy.general.networkError);
    });
    return () => {
      active = false;
    };
  }, [apiClient, code]);

  async function send(accountId: string, file: File) {
    setBusy(true);
    setRefusal("");
    setLastAccount(accountId);
    const form = new FormData();
    form.append("bank_account_id", accountId);
    form.append("file", file);
    try {
      const { data, error, response } = await apiClient.POST("/api/v1/publico/{code}/statements", {
        params: { path: { code } },
        body: form as unknown as StatementBody,
        bodySerializer: (body) => body as unknown as FormData,
      });
      if (data) {
        setReceived(data.message);
        setWarnings(data.warnings ?? []);
        setQuestionsKey((key) => key + 1);
      } else if (response.status === 404) {
        setBlocked(refusalMessage(error, response));
      } else {
        setRefusal(refusalMessage(error, response));
      }
    } catch {
      setRefusal(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  function sendAnother() {
    setReceived("");
    setWarnings([]);
    setRefusal("");
    setLastAccount("");
    setFormKey((key) => key + 1);
  }

  const opened = link && !blocked ? link : null;
  return (
    <div className="client-page">
      <header className="client-header">
        <div className="client-header-inner">
          <Brand variant="light" height={24} />
          <ThemeToggle />
        </div>
      </header>
      <main className="client-main">
        <div className="client-intro">
          <h1>{copy.client.title}</h1>
          {opened && (
            <>
              <p className="page-lede">{`${opened.client_name} · ${copy.client.statementOf} ${opened.period}`}</p>
              <p className="muted sm">{`${copy.client.linkValidUntil} ${formatDate(opened.expires_at)}`}</p>
            </>
          )}
        </div>
        {blocked ? (
          <div className="client-notice">
            <span className="notice-icon" aria-hidden="true">
              <Icon name="link" size={24} />
            </span>
            <Banner role="alert">{blocked}</Banner>
          </div>
        ) : !link || !accounts ? (
          <p className="muted loading-line" role="status">
            <Icon name="spin" />
            {copy.client.loading}
          </p>
        ) : received ? (
          <UploadResult kind="received" message={received} warnings={warnings} onSendAnother={sendAnother} />
        ) : accounts.length === 0 ? (
          <Banner kind="warning" role="status">
            {copy.client.noAccounts}
          </Banner>
        ) : (
          <>
            {refusal && <Banner role="alert">{refusal}</Banner>}
            <UploadForm key={formKey} accounts={accounts} onSubmit={send} busy={busy} defaultAccountId={lastAccount} />
          </>
        )}
        {opened && <ClientQuestions apiClient={apiClient} code={code} refreshKey={questionsKey} />}
      </main>
      <footer className="client-footer">
        <span>{copy.general.madeWith}</span>
        <Brand variant="light" height={16} />
      </footer>
    </div>
  );
}
