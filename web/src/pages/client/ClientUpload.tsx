import { useEffect, useState } from "react";
import type { ApiClient } from "../../api/client";
import { problemMessage } from "../../api/problem";
import type { components, paths } from "../../api/schema";
import { AppShell } from "../../components/AppShell";
import { type UploadAccount, UploadForm } from "../../components/UploadForm";
import { UploadResult } from "../../components/UploadResult";
import { copy } from "../../copy";
import { formatDate } from "../../format/formatDate";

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
  const [busy, setBusy] = useState(false);
  const [lastAccount, setLastAccount] = useState("");
  const [formKey, setFormKey] = useState(0);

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
      if (data) setReceived(data.message);
      else if (response.status === 404) setBlocked(refusalMessage(error, response));
      else setRefusal(refusalMessage(error, response));
    } catch {
      setRefusal(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  function sendAnother() {
    setReceived("");
    setRefusal("");
    setLastAccount("");
    setFormKey((key) => key + 1);
  }

  return (
    <AppShell>
      <div className="page-head">
        <div>
          <h1>{copy.client.title}</h1>
          {link && !blocked && (
            <>
              <p className="page-lede">{`${link.client_name} · ${copy.client.statementOf} ${link.period}`}</p>
              <p className="muted">{`${copy.client.linkValidUntil} ${formatDate(link.expires_at)}`}</p>
            </>
          )}
        </div>
      </div>
      {blocked ? (
        <p className="alert" role="alert">
          {blocked}
        </p>
      ) : !link || !accounts ? (
        <p className="muted" role="status">
          {copy.client.loading}
        </p>
      ) : received ? (
        <UploadResult kind="received" message={received} onSendAnother={sendAnother} />
      ) : accounts.length === 0 ? (
        <p className="alert" role="status">
          {copy.client.noAccounts}
        </p>
      ) : (
        <div className="stack">
          {refusal && (
            <p className="alert" role="alert">
              {refusal}
            </p>
          )}
          <UploadForm key={formKey} accounts={accounts} onSubmit={send} busy={busy} defaultAccountId={lastAccount} />
        </div>
      )}
    </AppShell>
  );
}
