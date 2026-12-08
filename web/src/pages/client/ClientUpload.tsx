import { useEffect, useState } from "react";
import type { ApiClient } from "../../api/client";
import { problemMessage } from "../../api/problem";
import type { components, paths } from "../../api/schema";
import { Banner } from "../../components/Banner";
import { Brand } from "../../components/Brand";
import { ClientSteps } from "../../components/ClientSteps";
import { Icon } from "../../components/Icon";
import { ThemeToggle } from "../../components/ThemeToggle";
import { type UploadAccount, UploadForm } from "../../components/UploadForm";
import { copy } from "../../copy";
import { monthParts } from "../../format/formatDate";
import { ClientQuestions } from "./ClientQuestions";

type OpenedLink = components["schemas"]["OpenedLinkResponse"];
type StatementBody =
  paths["/api/v1/publico/{code}/statements"]["post"]["requestBody"]["content"]["multipart/form-data"];
type Stage = "welcome" | "send" | "checking" | "received" | "questions" | "done";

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

function initials(name: string): string {
  return name
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word.charAt(0).toUpperCase())
    .join("");
}

/**
 * Client page opened by the monthly link, without a session. Flow: welcome, send (account and
 * files), checking, received, questions. It only calls the `/api/v1/publico/{code}` routes and never
 * shows the code itself.
 */
export function ClientUpload({ apiClient, code }: ClientUploadProps) {
  const [link, setLink] = useState<OpenedLink | null>(null);
  const [accounts, setAccounts] = useState<UploadAccount[] | null>(null);
  const [blocked, setBlocked] = useState("");
  const [refusal, setRefusal] = useState("");
  const [warnings, setWarnings] = useState<string[]>([]);
  const [stage, setStage] = useState<Stage>("welcome");
  const [accountId, setAccountId] = useState("");
  const [files, setFiles] = useState<File[]>([]);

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
      const list = listed.data.map((account) => ({
        id: account.bank_account_id,
        nickname: account.nickname,
        bankCode: account.bank_code,
        bankName: account.bank_name,
      }));
      setAccounts(list);
      if (list.length === 1) setAccountId(list[0].id);
    }
    load().catch(() => {
      if (active) setBlocked(copy.general.networkError);
    });
    return () => {
      active = false;
    };
  }, [apiClient, code]);

  /** One request per file, in order. The first refusal stops the rest and keeps them in the list. */
  async function send() {
    if (stage === "checking" || files.length === 0) return;
    setStage("checking");
    setRefusal("");
    const collected: string[] = [];
    for (const [index, file] of files.entries()) {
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
          collected.push(...(data.warnings ?? []));
          continue;
        }
        if (response.status === 404) return setBlocked(refusalMessage(error, response));
        setRefusal(refusalMessage(error, response));
      } catch {
        setRefusal(copy.general.networkError);
      }
      setFiles(files.slice(index));
      setStage("send");
      return;
    }
    setWarnings([...new Set(collected)]);
    setFiles([]);
    setStage("received");
  }

  function sendAnother() {
    setWarnings([]);
    setRefusal("");
    setStage("send");
  }

  const opened = link && !blocked ? link : null;
  const parts = opened ? monthParts(opened.period) : null;
  const monthLabel = parts ? parts.month : (opened?.period ?? "");
  const statementLabel = parts
    ? copy.client.statementMonth.replace("{month}", parts.month).replace("{year}", parts.year)
    : `${copy.client.statementOf} ${opened?.period ?? ""}`;

  return (
    <div className="client-page">
      <header className="client-header">
        <div className="client-header-inner">
          {opened ? (
            <div className="client-who">
              <span className="client-avatar" aria-hidden="true">
                {initials(opened.client_name)}
              </span>
              <div>
                <b>{opened.client_name}</b>
                <span>{statementLabel}</span>
              </div>
            </div>
          ) : (
            <Brand variant="light" height={24} />
          )}
          <ThemeToggle />
        </div>
      </header>
      <main className="client-main">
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
        ) : accounts.length === 0 ? (
          <>
            <Banner kind="warning" role="status">
              {copy.client.noAccounts}
            </Banner>
            <ClientQuestions apiClient={apiClient} code={code} />
          </>
        ) : stage === "welcome" ? (
          <>
            <div className="client-intro">
              <h1>{copy.client.welcomeTitle.replace("{month}", monthLabel)}</h1>
              <p className="page-lede">{copy.client.welcomeLead}</p>
            </div>
            <ul className="welcome-steps">
              <li>
                <Icon name="upload" />
                {copy.client.stepSend}
              </li>
              <li>
                <Icon name="check" />
                {copy.client.stepCheck}
              </li>
              <li>
                <Icon name="chat" />
                {copy.client.stepAnswer}
              </li>
            </ul>
            <button className="button button-primary button-large" type="button" onClick={() => setStage("send")}>
              {copy.client.start}
            </button>
            <p className="privacy">
              <Icon name="lock" size={14} />
              {copy.client.privacy}
            </p>
          </>
        ) : stage === "send" ? (
          <>
            <ClientSteps step={1} name={copy.client.progressSend} />
            {refusal && <Banner role="alert">{refusal}</Banner>}
            <UploadForm
              accounts={accounts}
              accountId={accountId}
              onAccountChange={setAccountId}
              files={files}
              onFilesChange={setFiles}
              onSubmit={() => void send()}
              busy={false}
            />
          </>
        ) : stage === "checking" ? (
          <>
            <ClientSteps step={2} name={copy.client.progressCheck} />
            <section className="result" aria-live="polite">
              <span className="checking-icon">
                <Icon name="spin" size={32} />
              </span>
              <h1>{copy.client.checkingTitle}</h1>
              <p className="page-lede">{copy.client.checkingHint}</p>
            </section>
          </>
        ) : stage === "received" ? (
          <>
            <ClientSteps step={2} name={copy.client.progressCheck} />
            <section className="result" aria-live="polite">
              <span className="chk" aria-hidden="true">
                <svg width="64" height="64" viewBox="0 0 44 44" aria-hidden="true" focusable="false">
                  <circle cx="22" cy="22" r="21" fill="var(--okb)" />
                  <path
                    d="M13 22.5l6 6L31 16"
                    fill="none"
                    stroke="var(--ok)"
                    strokeWidth="3.2"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    pathLength="1"
                  />
                </svg>
              </span>
              <h1>{copy.client.receivedTitle}</h1>
              <p className="page-lede">{copy.client.receivedText}</p>
              <p className="page-lede">{copy.client.answerLead}</p>
              {warnings.map((warning) => (
                <Banner key={warning} kind="warning" role="status">
                  {warning}
                </Banner>
              ))}
            </section>
            <div className="client-bottom">
              <button
                className="button button-primary button-large"
                type="button"
                onClick={() => setStage("questions")}
              >
                {copy.client.answerQuestions}
              </button>
              <button className="button button-large" type="button" onClick={() => setStage("done")}>
                {copy.client.finish}
              </button>
            </div>
          </>
        ) : stage === "questions" ? (
          <>
            <ClientSteps step={3} name={copy.client.progressAnswer} />
            <ClientQuestions apiClient={apiClient} code={code} />
            <div className="client-bottom">
              <button className="button button-primary button-large" type="button" onClick={() => setStage("done")}>
                {copy.client.finish}
              </button>
            </div>
          </>
        ) : (
          <section className="result" aria-live="polite">
            <h1>{copy.client.doneTitle}</h1>
            <p className="page-lede">{copy.client.doneText}</p>
            <button className="button button-large" type="button" onClick={sendAnother}>
              {copy.general.sendAnotherStatement}
            </button>
          </section>
        )}
      </main>
      <footer className="client-footer">
        <span>{copy.general.madeWith}</span>
        <Brand variant="light" height={16} />
      </footer>
    </div>
  );
}
