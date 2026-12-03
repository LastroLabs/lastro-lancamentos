import { type FormEvent, type RefObject, useId, useRef, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import type { components } from "../api/schema";
import { copy } from "../copy";
import { Dialog } from "./Dialog";

export interface NewClientDialogProps {
  apiClient: ApiClient;
  opener: HTMLElement;
  fallbackFocusRef: RefObject<HTMLElement | null>;
  onClose: () => void;
  onCreated: (client: components["schemas"]["ClientResponse"]) => void;
  onSessionExpired: (reason: string) => void;
}

/** Registers one client. There is no check here: the API's message is shown as it comes. */
export function NewClientDialog({
  apiClient,
  opener,
  fallbackFocusRef,
  onClose,
  onCreated,
  onSessionExpired,
}: NewClientDialogProps) {
  const [name, setName] = useState("");
  const [cnpj, setCnpj] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const nameRef = useRef<HTMLInputElement>(null);
  const nameId = useId();
  const cnpjId = useId();
  const hintId = useId();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const { data, error: problem, response } = await apiClient.POST("/api/v1/clients", { body: { name, cnpj } });
      if (data) onCreated(data);
      else if (response.status === 401) onSessionExpired(problemMessage(problem, response));
      else setError(problemMessage(problem, response));
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog
      title={copy.manager.newClient}
      onClose={onClose}
      busy={busy}
      opener={opener}
      fallbackFocusRef={fallbackFocusRef}
      initialFocusRef={nameRef}
    >
      <form className="dialog-form" noValidate onSubmit={handleSubmit}>
        <div className="dialog-body">
          <div className="field">
            <label htmlFor={nameId}>{copy.manager.clientName}</label>
            <input
              ref={nameRef}
              id={nameId}
              autoComplete="off"
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor={cnpjId}>{copy.manager.columnCnpj}</label>
            <input
              id={cnpjId}
              autoComplete="off"
              spellCheck={false}
              aria-describedby={hintId}
              value={cnpj}
              onChange={(event) => setCnpj(event.target.value)}
            />
            <p className="field-hint" id={hintId}>
              {copy.manager.cnpjHint}
            </p>
          </div>
          {error && (
            <p className="alert" role="alert">
              {error}
            </p>
          )}
        </div>
        <footer className="dialog-foot">
          <button className="button button-ghost" type="button" onClick={onClose} disabled={busy}>
            {copy.general.cancel}
          </button>
          <button className="button button-primary" type="submit" disabled={busy}>
            {copy.manager.saveClient}
          </button>
        </footer>
      </form>
    </Dialog>
  );
}
