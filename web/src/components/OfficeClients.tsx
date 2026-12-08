import { Link, useNavigate } from "@tanstack/react-router";
import { useCallback, useId, useRef, useState } from "react";
import type { ApiClient } from "../api/client";
import type { components } from "../api/schema";
import type { SessionIdentity } from "../api/session";
import { copy } from "../copy";
import { formatCnpj } from "../format/formatCnpj";
import { personName } from "../format/personName";
import { type MonthSituation, SituationColumn } from "../pages/accountant/SituationColumn";
import { AssignDialog, type AssignTarget } from "./AssignDialog";
import { EmptyState } from "./EmptyState";
import { Icon } from "./Icon";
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
  situationHeader?: string;
  situations?: ReadonlyMap<string, MonthSituation>;
}

/** The firm's clients on the manager's page, with registration and assignment. */
export function OfficeClients({
  apiClient,
  clients,
  loadFailed,
  identity,
  onReload,
  situationHeader,
  situations,
}: OfficeClientsProps) {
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
      <section className="stack" aria-labelledby={titleId}>
        <div className="section-head">
          <h2 id={titleId}>{copy.manager.portfolio}</h2>
          {isManager && (
            <button
              ref={newButtonRef}
              className="button button-primary"
              type="button"
              onClick={(event) => openDialog({ kind: "new", opener: event.currentTarget })}
            >
              <Icon name="plus" />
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
          <div className="card">
            {/* Until the role is known, the text that is true for everyone: no invitation to register. */}
            <EmptyState>{isManager ? copy.manager.emptyPortfolio : copy.manager.emptyOffice}</EmptyState>
          </div>
        )}
        {clients && clients.length > 0 && (
          <div className="card t">
            <table className="data-table" aria-labelledby={titleId}>
              <thead>
                <tr>
                  <th scope="col">{copy.manager.columnClient}</th>
                  <th scope="col">{copy.manager.columnCnpj}</th>
                  <th scope="col">{copy.manager.columnResponsible}</th>
                  {situationHeader && <th scope="col">{situationHeader}</th>}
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
                          className="client-name-link"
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
                      {situationHeader && (
                        <td className="cell-wrap" data-l={situationHeader}>
                          <SituationColumn situation={situations?.get(client.id)} />
                        </td>
                      )}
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
          </div>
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
