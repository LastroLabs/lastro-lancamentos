import { type RefObject, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import type { components } from "../api/schema";
import { copy } from "../copy";
import { Dialog } from "./Dialog";

export interface CancelInvitationDialogProps {
  apiClient: ApiClient;
  person: Pick<components["schemas"]["PersonResponse"], "id" | "name">;
  opener: HTMLElement;
  fallbackFocusRef: RefObject<HTMLElement | null>;
  onClose: () => void;
  onCancelled: () => void;
  /** The server refused because the list on screen is out of date. */
  onStale: () => void;
  onSessionExpired: (reason: string) => void;
}

/** Confirms the cancellation of a pending invitation. No call is made before the confirmation. */
export function CancelInvitationDialog({
  apiClient,
  person,
  opener,
  fallbackFocusRef,
  onClose,
  onCancelled,
  onStale,
  onSessionExpired,
}: CancelInvitationDialogProps) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleConfirm() {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      const { error: problem, response } = await apiClient.DELETE("/api/v1/accountants/{member_id}/invitation", {
        params: { path: { member_id: person.id } },
      });
      // 204 has no body, so the status is what tells success.
      if (response.status === 204) onCancelled();
      else if (response.status === 401) onSessionExpired(problemMessage(problem, response));
      else {
        setError(problemMessage(problem, response));
        if (response.status === 404) onStale();
      }
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  // No initial focus: it stays on the dialog, so a repeated Enter does not confirm.
  return (
    <Dialog
      title={copy.manager.cancelInvite}
      onClose={onClose}
      busy={busy}
      opener={opener}
      fallbackFocusRef={fallbackFocusRef}
    >
      <div className="dialog-body">
        <p>{`${copy.manager.roleAccountant}: ${person.name}`}</p>
        <p>{copy.manager.cancelInviteEffect}</p>
        <p>{copy.manager.cancelInviteNext}</p>
        {error && (
          <p className="alert" role="alert">
            {error}
          </p>
        )}
      </div>
      <footer className="dialog-foot">
        <button className="button button-ghost" type="button" onClick={onClose} disabled={busy}>
          {copy.manager.keepInvite}
        </button>
        <button className="button button-danger" type="button" onClick={() => void handleConfirm()} disabled={busy}>
          {copy.manager.confirmCancelInvite}
        </button>
      </footer>
    </Dialog>
  );
}
