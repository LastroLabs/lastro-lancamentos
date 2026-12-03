import { Link, useNavigate } from "@tanstack/react-router";
import { useCallback, useId, useRef, useState } from "react";
import type { ApiClient } from "../api/client";
import type { components } from "../api/schema";
import type { SessionIdentity } from "../api/session";
import { copy } from "../copy";
import { formatCnpj } from "../format/formatCnpj";
import { personName } from "../format/personName";
import { AssignDialog, type AssignTarget } from "./AssignDialog";
import { NewClientDialog } from "./NewClientDialog";

type Client = components["schemas"]["ClientListItem"];
type OpenDialog = { kind: "new"; opener: HTMLElement } | { kind: "assign"; opener: HTMLElement; client: AssignTarget };
type Notice = { kind: "created"; client: AssignTarget } | { kind: "assigned" } | { kind: "changed" };

const NOTICE_TEXTS: Record<Notice["kind"], string> = {
  created: copy.manager.createdNotice,
  assigned: copy.manager.assignedNotice,
  changed: copy.manager.changedNotice,
};

export interface OfficeClientsProps {
  apiClient: ApiClient;
  /** `null` until the first answer. */
  clients: Client[] | null;
  loadFailed: boolean;
  identity: SessionIdentity | null | undefined;
  onReload: () => void;
}

/** The firm's clients on the manager's page, with registration and assignment. */
export function OfficeClients({ apiClient, clients, loadFailed, identity, onReload }: OfficeClientsProps) {
  const navigate = useNavigate();
  const [dialog, setDialog] = useState<OpenDialog | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const newButtonRef = useRef<HTMLButtonElement>(null);
  const titleId = useId();
  // Only a convenience of the screen: the server refuses these actions to anyone else.
  const isManager = identity?.role === "manager";

  const handleSessionExpired = useCallback(
    (reason: string) => {
      void navigate({ to: "/entrar", state: { motivo: reason } });
    },
    [navigate],
  );

  function openDialog(next: OpenDialog) {
    setNotice(null);
    setDialog(next);
  }

  function closeDialog() {
    setDialog(null);
  }

  function finish(next: Notice) {
    setDialog(null);
    setNotice(next);
    onReload();
  }

  return (
    <>
      {notice && (
        <div className="alert success alert-action" role="status">
          <p>{NOTICE_TEXTS[notice.kind]}</p>
          {notice.kind === "created" && (
            <button
              className="button button-small"
              type="button"
              onClick={(event) => openDialog({ kind: "assign", opener: event.currentTarget, client: notice.client })}
            >
              {copy.manager.assignNow}
            </button>
          )}
        </div>
      )}
      <section className="card" aria-labelledby={titleId}>
        <div className="card-head">
          <h2 id={titleId}>{copy.manager.portfolio}</h2>
          {isManager && (
            <button
              ref={newButtonRef}
              className="button button-primary"
              type="button"
              onClick={(event) => openDialog({ kind: "new", opener: event.currentTarget })}
            >
              {copy.manager.newClient}
            </button>
          )}
        </div>
        {!clients && !loadFailed && (
          <p className="muted" role="status">
            {copy.manager.loadingClients}
          </p>
        )}
        {clients?.length === 0 && (
          <div className="empty-state">
            <svg className="empty-art" viewBox="0 0 96 76" width="96" height="76" aria-hidden="true" focusable="false">
              <path className="empty-art-sheet" d="M18 4h46l14 14v54H18z" />
              <path className="empty-art-line" d="M28 24h30M28 36h40M28 48h24" />
              <path className="empty-art-seal" d="M60 52h14v6h6v10H60z" />
            </svg>
            {/* Until the role is known, the text that is true for everyone: no invitation to register. */}
            <p>{isManager ? copy.manager.emptyPortfolio : copy.manager.emptyOffice}</p>
          </div>
        )}
        {clients && clients.length > 0 && (
          <table className="data-table" aria-labelledby={titleId}>
            <thead>
              <tr>
                <th scope="col">{copy.manager.columnClient}</th>
                <th scope="col">{copy.manager.columnCnpj}</th>
                <th scope="col">{copy.manager.columnResponsible}</th>
                {isManager && (
                  <th scope="col">
                    <span className="sr-only">{copy.manager.columnAction}</span>
                  </th>
                )}
              </tr>
            </thead>
            <tbody>
              {clients.map((client) => {
                const action = client.responsible ? copy.manager.changeResponsible : copy.manager.assign;
                return (
                  <tr key={client.id}>
                    <td className="cell-wrap" data-l={copy.manager.columnClient}>
                      <Link
                        to="/contador/clientes/$clientId"
                        params={{ clientId: client.id }}
                        state={{ voltar: "/chefe" }}
                      >
                        {client.name}
                      </Link>
                    </td>
                    <td className="cell-nowrap" data-l={copy.manager.columnCnpj}>
                      {formatCnpj(client.cnpj)}
                    </td>
                    <td className="cell-wrap" data-l={copy.manager.columnResponsible}>
                      {client.responsible ? (
                        personName(client.responsible, identity?.username)
                      ) : (
                        <span className="state-chip" data-state="pendente">
                          {copy.manager.noResponsible}
                        </span>
                      )}
                    </td>
                    {isManager && (
                      <td className="cell-action" data-l={copy.manager.columnAction}>
                        <button
                          className="button button-small"
                          type="button"
                          aria-label={`${action}: ${client.name}`}
                          onClick={(event) => openDialog({ kind: "assign", opener: event.currentTarget, client })}
                        >
                          {action}
                        </button>
                      </td>
                    )}
                  </tr>
                );
              })}
            </tbody>
          </table>
        )}
      </section>
      {dialog?.kind === "new" && (
        <NewClientDialog
          apiClient={apiClient}
          opener={dialog.opener}
          fallbackFocusRef={newButtonRef}
          onClose={closeDialog}
          onCreated={({ id, name }) => finish({ kind: "created", client: { id, name, responsible: null } })}
          onSessionExpired={handleSessionExpired}
        />
      )}
      {dialog?.kind === "assign" && (
        <AssignDialog
          apiClient={apiClient}
          client={dialog.client}
          currentUsername={identity?.username}
          opener={dialog.opener}
          fallbackFocusRef={newButtonRef}
          onClose={closeDialog}
          onSaved={(kind) => finish({ kind })}
          onStale={onReload}
          onSessionExpired={handleSessionExpired}
        />
      )}
    </>
  );
}
