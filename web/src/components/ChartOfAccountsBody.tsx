import { useNavigate } from "@tanstack/react-router";
import { type FormEvent, useCallback, useEffect, useId, useRef, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import type { components, paths } from "../api/schema";
import { copy } from "../copy";
import { AccountPicker } from "./AccountPicker";
import { ChartTable } from "./ChartTable";

type LedgerAccount = components["schemas"]["LedgerAccountResponse"];
type Transitory = components["schemas"]["TransitoryAccountResponse"];
type LoadResult = components["schemas"]["ChartLoadResponse"];
type ChartBody = NonNullable<
  paths["/api/v1/clients/{client_id}/chart-of-accounts"]["post"]["requestBody"]
>["content"]["multipart/form-data"];
type Plan = { accounts: LedgerAccount[]; transitory: Transitory | null };
/** `null` means the answer must be ignored: it is stale or the session ended. */
type Reading = Plan | { failure: string } | null;
type FocusTarget = "file" | "upload" | "picker";

export interface ChartOfAccountsBodyProps {
  apiClient: ApiClient;
  clientId: string;
  /** A file or the transitory account is being saved. */
  busy: boolean;
  onBusyChange: (busy: boolean) => void;
}

/**
 * Content of the open chart of accounts panel: upload, transitory account and list. It is
 * mounted on opening and unmounted on hiding, so nothing old is ever shown again.
 */
export function ChartOfAccountsBody({ apiClient, clientId, busy, onBusyChange }: ChartOfAccountsBodyProps) {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [openError, setOpenError] = useState("");
  // `null` after a failed reading: the old list would no longer be the current chart.
  const [accounts, setAccounts] = useState<LedgerAccount[] | null>(null);
  const [transitory, setTransitory] = useState<Transitory | null>(null);
  const [choice, setChoice] = useState("");
  const [rereading, setRereading] = useState(false);
  const [file, setFile] = useState<File | null>(null);
  const [fileKey, setFileKey] = useState(0);
  const [result, setResult] = useState<LoadResult | null>(null);
  const [uploadError, setUploadError] = useState("");
  const [saveError, setSaveError] = useState("");
  const [saved, setSaved] = useState(false);
  const [focusRequest, setFocusRequest] = useState<FocusTarget | null>(null);
  const alive = useRef(true);
  const latestRead = useRef(0);
  const fileRef = useRef<HTMLInputElement>(null);
  const uploadRef = useRef<HTMLButtonElement>(null);
  const fileId = useId();
  const fileHintId = useId();
  const skippedId = useId();
  const warningsId = useId();

  const expireSession = useCallback(
    (reason: string) => {
      void navigate({ to: "/entrar", state: { motivo: reason } });
    },
    [navigate],
  );

  // One request after the other: a refused chart costs a single call.
  const readPlan = useCallback(async (): Promise<Reading> => {
    latestRead.current += 1;
    const read = latestRead.current;
    const options = { params: { path: { client_id: clientId } } };
    const refused = (problem: unknown, response: Response): Reading => {
      const message = problemMessage(problem, response);
      if (response.status !== 401) return { failure: message };
      expireSession(message);
      return null;
    };
    try {
      const listed = await apiClient.GET("/api/v1/clients/{client_id}/chart-of-accounts", options);
      if (read !== latestRead.current) return null;
      if (!listed.data) return refused(listed.error, listed.response);
      if (listed.data.length === 0) return { accounts: [], transitory: null };
      const chosen = await apiClient.GET("/api/v1/clients/{client_id}/transitory-account", options);
      if (read !== latestRead.current) return null;
      if (!chosen.data) return refused(chosen.error, chosen.response);
      return { accounts: listed.data, transitory: chosen.data.account };
    } catch {
      return read === latestRead.current ? { failure: copy.general.networkError } : null;
    }
  }, [apiClient, clientId, expireSession]);

  const showPlan = useCallback((plan: Plan) => {
    setAccounts(plan.accounts);
    setTransitory(plan.transitory);
    setChoice(plan.transitory?.classification ?? "");
  }, []);

  useEffect(() => {
    alive.current = true;
    void readPlan().then((reading) => {
      if (!reading) return;
      setLoading(false);
      if ("failure" in reading) setOpenError(reading.failure);
      else showPlan(reading);
    });
    return () => {
      // Any answer still on the way is ignored.
      alive.current = false;
      latestRead.current += 1;
    };
  }, [readPlan, showPlan]);

  // Gives the focus back after saving, only if the disabled or remounted control lost it.
  useEffect(() => {
    if (!focusRequest || busy) return;
    if (document.activeElement === document.body) {
      if (focusRequest === "file") fileRef.current?.focus();
      else if (focusRequest === "upload") uploadRef.current?.focus();
      else document.getElementById("ledger-account")?.focus();
    }
    setFocusRequest(null);
  }, [focusRequest, busy]);

  function clearMessages() {
    setResult(null);
    setUploadError("");
    setSaveError("");
    setSaved(false);
  }

  // After an accepted file: what is on screen stays until the new answer arrives.
  async function reread() {
    setRereading(true);
    const reading = await readPlan();
    if (!reading) return;
    setRereading(false);
    if ("failure" in reading) {
      // The load result stays; the old list and transitory account are dropped.
      setAccounts(null);
      setTransitory(null);
      setChoice("");
      setUploadError(reading.failure);
    } else showPlan(reading);
  }

  async function handleUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file || busy || rereading) return;
    clearMessages();
    onBusyChange(true);
    const form = new FormData();
    form.append("file", file);
    try {
      const { data, error, response } = await apiClient.POST("/api/v1/clients/{client_id}/chart-of-accounts", {
        params: { path: { client_id: clientId } },
        body: form as unknown as ChartBody,
        bodySerializer: (body) => body as unknown as FormData,
      });
      if (!alive.current) return;
      if (data) {
        setResult(data);
        setFile(null);
        setFileKey((key) => key + 1);
        setFocusRequest("file");
        void reread();
      } else if (response.status === 401) {
        expireSession(problemMessage(error, response));
      } else {
        setUploadError(problemMessage(error, response));
        setFocusRequest("upload");
      }
    } catch {
      if (!alive.current) return;
      setUploadError(copy.general.networkError);
      setFocusRequest("upload");
    } finally {
      onBusyChange(false);
    }
  }

  async function handleSave(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || rereading || !choice || choice === transitory?.classification) return;
    clearMessages();
    onBusyChange(true);
    try {
      const { data, error, response } = await apiClient.PUT("/api/v1/clients/{client_id}/transitory-account", {
        params: { path: { client_id: clientId } },
        body: { classification: choice },
      });
      if (!alive.current) return;
      if (data) {
        setTransitory(data);
        setChoice(data.classification);
        setSaved(true);
      } else if (response.status === 401) {
        expireSession(problemMessage(error, response));
        return;
      } else {
        setSaveError(problemMessage(error, response));
      }
      setFocusRequest("picker");
    } catch {
      if (!alive.current) return;
      setSaveError(copy.general.networkError);
      setFocusRequest("picker");
    } finally {
      onBusyChange(false);
    }
  }

  if (loading) {
    return (
      <p className="muted" role="status">
        {copy.chart.loading}
      </p>
    );
  }
  if (openError) {
    return (
      <p className="alert" role="alert">
        {openError}
      </p>
    );
  }

  const isEmpty = accounts?.length === 0;
  const resultText = result
    ? `${copy.chart.loaded} ${copy.chart.previousCount} ${result.previous_count}. ${copy.chart.currentCount} ${result.current_count}.`
    : "";

  return (
    <>
      <div className="chart-block">
        {isEmpty && <p className="muted">{copy.chart.empty}</p>}
        <form className="chart-form" onSubmit={handleUpload}>
          <div className="field">
            <label htmlFor={fileId}>{copy.chart.fileLabel}</label>
            <input
              key={fileKey}
              ref={fileRef}
              id={fileId}
              type="file"
              accept=".txt"
              aria-describedby={fileHintId}
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
            />
            <p className="field-hint" id={fileHintId}>
              {isEmpty ? copy.chart.fileHint : copy.chart.replaceHint}
            </p>
          </div>
          <button ref={uploadRef} className="button button-primary" type="submit" disabled={!file || busy || rereading}>
            {copy.chart.upload}
          </button>
        </form>
        {uploadError && (
          <p className="alert" role="alert">
            {uploadError}
          </p>
        )}
        {result && (
          <>
            <p className="alert success" role="status">
              {resultText}
            </p>
            {result.errors.length > 0 && (
              <div className="chart-notes">
                <h3 id={skippedId}>{copy.chart.skippedLines}</h3>
                <ul aria-labelledby={skippedId}>
                  {result.errors.map((line, index) => (
                    // biome-ignore lint/suspicious/noArrayIndexKey: sentences may repeat and the list never reorders.
                    <li key={`${index} ${line}`}>{line}</li>
                  ))}
                </ul>
              </div>
            )}
            {result.warnings.length > 0 && (
              <div className="chart-notes">
                <h3 id={warningsId}>{copy.chart.warnings}</h3>
                <ul aria-labelledby={warningsId}>
                  {result.warnings.map((line, index) => (
                    // biome-ignore lint/suspicious/noArrayIndexKey: sentences may repeat and the list never reorders.
                    <li key={`${index} ${line}`}>{line}</li>
                  ))}
                </ul>
              </div>
            )}
          </>
        )}
      </div>
      {accounts && accounts.length > 0 && (
        <>
          <div className="chart-block">
            <h3>{copy.chart.transitoryTitle}</h3>
            <p className="field-hint">{copy.chart.transitoryHint}</p>
            <p>
              {transitory
                ? `${copy.chart.transitoryCurrent} ${transitory.classification} ${transitory.name}`
                : copy.chart.transitoryNone}
            </p>
            <form className="chart-form" onSubmit={handleSave}>
              <AccountPicker
                accounts={accounts.map((account) => ({
                  code: account.classification,
                  name: account.name,
                  kind: account.kind,
                }))}
                value={choice}
                onChange={setChoice}
              />
              <button
                className="button"
                type="submit"
                disabled={busy || rereading || !choice || choice === transitory?.classification}
              >
                {copy.chart.transitorySave}
              </button>
            </form>
            {saveError && (
              <p className="alert" role="alert">
                {saveError}
              </p>
            )}
            {saved && (
              <p className="alert success" role="status">
                {copy.chart.transitorySaved}
              </p>
            )}
          </div>
          <div className="chart-block">
            <p className="chart-total">{`${copy.chart.total} ${accounts.length}`}</p>
            <ChartTable accounts={accounts} />
          </div>
        </>
      )}
    </>
  );
}
