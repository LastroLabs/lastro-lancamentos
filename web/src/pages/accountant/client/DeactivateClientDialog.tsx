import { type RefObject, useState } from "react";
import type { ApiClient } from "../../../api/client";
import { problemMessage } from "../../../api/problem";
import { Dialog } from "../../../components/Dialog";
import { copy } from "../../../copy";

export interface DeactivateClientDialogProps {
  apiClient: ApiClient;
  clientId: string;
  opener: HTMLElement;
  fallbackFocusRef: RefObject<HTMLElement | null>;
  onClose: () => void;
  onDeactivated: () => void;
  onSessionExpired: (reason: string) => void;
}

/** Confirms the deactivation. No call is made before the confirmation. */
export function DeactivateClientDialog({
  apiClient,
  clientId,
  opener,
  fallbackFocusRef,
  onClose,
  onDeactivated,
  onSessionExpired,
}: DeactivateClientDialogProps) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleConfirm() {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const { error: problem, response } = await apiClient.POST("/api/v1/clients/{client_id}/deactivate", {
        params: { path: { client_id: clientId } },
      });
      // 204 has no body, so the status is what tells success.
      if (response.status === 204) onDeactivated();
      else if (response.status === 401) onSessionExpired(problemMessage(problem, response));
      else setError(problemMessage(problem, response));
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  // No initial focus: it stays on the dialog, so a repeated Enter does not confirm.
  return (
    <Dialog
      title={copy.accountant.deactivateAsk}
      onClose={onClose}
      busy={busy}
      opener={opener}
      fallbackFocusRef={fallbackFocusRef}
    >
      <div className="dialog-body">
        <p>{copy.accountant.deactivateEffect}</p>
        {error && (
          <p className="alert" role="alert">
            {error}
          </p>
        )}
      </div>
      <footer className="dialog-foot">
        <button className="button button-ghost" type="button" onClick={onClose} disabled={busy}>
          {copy.accountant.deactivateKeep}
        </button>
        <button className="button button-danger" type="button" onClick={() => void handleConfirm()} disabled={busy}>
          {copy.accountant.deactivateConfirm}
        </button>
      </footer>
    </Dialog>
  );
}
