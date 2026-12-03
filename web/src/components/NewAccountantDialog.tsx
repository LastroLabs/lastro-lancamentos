import { type FormEvent, type RefObject, useId, useRef, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import type { components } from "../api/schema";
import { copy } from "../copy";
import { Dialog } from "./Dialog";

export interface NewAccountantDialogProps {
  apiClient: ApiClient;
  opener: HTMLElement;
  fallbackFocusRef: RefObject<HTMLElement | null>;
  onClose: () => void;
  /** Receives the whole answer: the invitation address only comes this once. */
  onCreated: (invitation: components["schemas"]["InvitationResponse"]) => void;
  onSessionExpired: (reason: string) => void;
}

/** Registers one accountant. There is no check here: the API's message is shown as it comes. */
export function NewAccountantDialog({
  apiClient,
  opener,
  fallbackFocusRef,
  onClose,
  onCreated,
  onSessionExpired,
}: NewAccountantDialogProps) {
  const [name, setName] = useState("");
  const [username, setUsername] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const nameRef = useRef<HTMLInputElement>(null);
  const nameId = useId();
  const usernameId = useId();
  const hintId = useId();

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/accountants", { body: { name, username } });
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
      title={copy.manager.newAccountant}
      onClose={onClose}
      busy={busy}
      opener={opener}
      fallbackFocusRef={fallbackFocusRef}
      initialFocusRef={nameRef}
    >
      <form className="dialog-form" noValidate onSubmit={handleSubmit}>
        <div className="dialog-body">
          <div className="field">
            <label htmlFor={nameId}>{copy.manager.accountantName}</label>
            <input
              ref={nameRef}
              id={nameId}
              autoComplete="off"
              value={name}
              onChange={(event) => setName(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor={usernameId}>{copy.manager.accountantUsername}</label>
            <input
              id={usernameId}
              autoComplete="off"
              autoCapitalize="none"
              autoCorrect="off"
              spellCheck={false}
              aria-describedby={hintId}
              value={username}
              onChange={(event) => setUsername(event.target.value)}
            />
            <p className="field-hint" id={hintId}>
              {copy.manager.accountantUsernameHint}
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
            {copy.manager.saveAccountant}
          </button>
        </footer>
      </form>
    </Dialog>
  );
}
