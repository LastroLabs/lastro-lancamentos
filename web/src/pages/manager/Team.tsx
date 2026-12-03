import { useNavigate } from "@tanstack/react-router";
import { useCallback, useEffect, useId, useRef, useState } from "react";
import type { ApiClient } from "../../api/client";
import { problemMessage } from "../../api/problem";
import type { components } from "../../api/schema";
import { useSessionIdentity } from "../../api/session";
import { AppShell } from "../../components/AppShell";
import { CancelInvitationDialog } from "../../components/CancelInvitationDialog";
import { Icon } from "../../components/Icon";
import { InvitationPanel } from "../../components/InvitationPanel";
import { ManagerTabs } from "../../components/ManagerTabs";
import { NewAccountantDialog } from "../../components/NewAccountantDialog";
import { copy } from "../../copy";
import { personName } from "../../format/personName";

type Person = components["schemas"]["PersonResponse"];
type Invitation = components["schemas"]["InvitationResponse"];
type OpenDialog = { kind: "new"; opener: HTMLElement } | { kind: "cancel"; opener: HTMLElement; person: Person };
/** `issue` counts the invitations shown, to remount the panel without using the secret code. */
type ShownInvitation = { data: Invitation; replaced: boolean; issue: number };

const ROLE_TEXTS: Record<Person["role"], string> = {
  manager: copy.manager.roleManager,
  accountant: copy.manager.roleAccountant,
};

const STATUS_TEXTS: Record<Person["status"], string> = {
  ativo: copy.manager.statusActive,
  convite_pendente: copy.manager.statusPending,
  convite_vencido: copy.manager.statusExpired,
  sem_convite: copy.manager.statusNoInvite,
};

/** The manager's team: people of the firm and the accountant invitations. */
export function Team({ apiClient }: { apiClient: ApiClient }) {
  const navigate = useNavigate();
  const [people, setPeople] = useState<Person[] | null>(null);
  const [listError, setListError] = useState("");
  // Errors of an action; a reload of the list does not clear them.
  const [actionError, setActionError] = useState("");
  const [cancelled, setCancelled] = useState(false);
  // The only place where the invitation code lives: never in storage, history or cache.
  const [invitation, setInvitation] = useState<ShownInvitation | null>(null);
  const [dialog, setDialog] = useState<OpenDialog | null>(null);
  const [issuing, setIssuing] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  // Where to put the focus once the buttons are enabled again; no target means "register".
  const [focusRequest, setFocusRequest] = useState<{ target: HTMLElement | null } | null>(null);
  const latestLoad = useRef(0);
  const issued = useRef(0);
  const newButtonRef = useRef<HTMLButtonElement>(null);
  const titleId = useId();
  const identity = useSessionIdentity(apiClient);
  // Only a convenience of the screen: the server refuses these actions to anyone else.
  const isManager = identity?.role === "manager";
  const error = actionError || listError;

  const handleSessionExpired = useCallback(
    (reason: string) => {
      void navigate({ to: "/entrar", state: { motivo: reason } });
    },
    [navigate],
  );

  // Also reloads after a change; the list on screen stays until the new answer arrives.
  const loadPeople = useCallback(() => {
    latestLoad.current += 1;
    const load = latestLoad.current;
    return apiClient
      .GET("/api/v1/accountants")
      .then(({ data, error: problem, response }) => {
        if (load !== latestLoad.current) return;
        if (response.status === 401) {
          handleSessionExpired(problemMessage(problem, response));
        } else if (data) {
          setPeople(data);
          setListError("");
        } else {
          if (response.status === 403) setPeople(null);
          setListError(problemMessage(problem, response));
        }
      })
      .catch(() => {
        if (load === latestLoad.current) setListError(copy.general.networkError);
      });
  }, [apiClient, handleSessionExpired]);

  useEffect(() => {
    void loadPeople();
    return () => {
      // Any answer still on the way is ignored.
      latestLoad.current += 1;
    };
  }, [loadPeople]);

  // Runs after a closing dialog has given the focus back, so this choice wins.
  useEffect(() => {
    if (!focusRequest || issuing) return;
    const { target } = focusRequest;
    (target?.isConnected ? target : newButtonRef.current)?.focus();
    setFocusRequest(null);
  }, [focusRequest, issuing]);

  function clearMessages() {
    setActionError("");
    setCancelled(false);
  }

  function openDialog(next: OpenDialog) {
    clearMessages();
    setDialog(next);
  }

  function closeDialog() {
    setDialog(null);
  }

  /** The panel takes the focus by itself, so any pending focus request is dropped. */
  function showInvitation(data: Invitation, replaced: boolean) {
    issued.current += 1;
    setFocusRequest(null);
    setInvitation({ data, replaced, issue: issued.current });
    void loadPeople();
  }

  function handleCreated(data: Invitation) {
    setDialog(null);
    showInvitation(data, false);
  }

  function handleCancelled(memberId: string) {
    setDialog(null);
    setCancelled(true);
    setInvitation((shown) => (shown?.data.id === memberId ? null : shown));
    // The button that opened the dialog leaves the page after the reload.
    setFocusRequest({ target: null });
    void loadPeople();
  }

  function handleHide() {
    setInvitation(null);
    setFocusRequest({ target: null });
  }

  // Buttons stay disabled meanwhile: two requests together could show a link already revoked.
  async function handleRenew(person: Person, opener: HTMLElement) {
    clearMessages();
    setIssuing(true);
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/accountants/{member_id}/invitation", {
        params: { path: { member_id: person.id } },
      });
      if (data) {
        showInvitation(data, true);
        return;
      }
      if (response.status === 401) {
        handleSessionExpired(problemMessage(problem, response));
        return;
      }
      setActionError(problemMessage(problem, response));
      if (response.status === 404 || response.status === 409) await loadPeople();
    } catch {
      setActionError(copy.general.networkError);
    } finally {
      setIssuing(false);
    }
    setFocusRequest({ target: opener });
  }

  async function handleSignOut() {
    setSigningOut(true);
    try {
      const { error: problem, response } = await apiClient.DELETE("/api/v1/session");
      if (response.status === 204 || response.status === 401) {
        await navigate({ to: "/entrar" });
      } else {
        setActionError(problemMessage(problem, response));
      }
    } catch {
      setActionError(copy.general.networkError);
    } finally {
      setSigningOut(false);
    }
  }

  return (
    <AppShell onSignOut={handleSignOut} signingOut={signingOut} identity={identity} nav={<ManagerTabs />}>
      <div className="ph">
        <div>
          <h1>{copy.manager.title}</h1>
          <p className="page-lede">{copy.manager.teamDescription}</p>
        </div>
      </div>
      {error && (
        <p className="alert" role="alert">
          {error}
        </p>
      )}
      {cancelled && (
        <p className="alert success" role="status">
          {copy.manager.inviteCancelled}
        </p>
      )}
      {invitation && (
        <InvitationPanel
          key={invitation.issue}
          invitation={invitation.data}
          replaced={invitation.replaced}
          onHide={handleHide}
        />
      )}
      <section className="stack" aria-labelledby={titleId}>
        <div className="section-head">
          <h2 id={titleId}>{copy.manager.team}</h2>
          {isManager && (
            <button
              ref={newButtonRef}
              className="button button-primary"
              type="button"
              disabled={issuing}
              onClick={(event) => openDialog({ kind: "new", opener: event.currentTarget })}
            >
              <Icon name="plus" />
              {copy.manager.newAccountant}
            </button>
          )}
        </div>
        {!people && !listError && (
          <p className="muted" role="status">
            {copy.manager.loadingTeam}
          </p>
        )}
        {people && (
          <div className="card t">
            <table className="data-table" aria-labelledby={titleId}>
              <thead>
                <tr>
                  <th scope="col">{copy.manager.columnName}</th>
                  <th scope="col">{copy.manager.columnUsername}</th>
                  <th scope="col">{copy.manager.columnRole}</th>
                  <th scope="col">{copy.manager.columnStatus}</th>
                  {isManager && (
                    <th scope="col">
                      <span className="sr-only">{copy.manager.columnAction}</span>
                    </th>
                  )}
                </tr>
              </thead>
              <tbody>
                {people.map((person) => (
                  <tr key={person.id}>
                    <td className="cell-wrap" data-l={copy.manager.columnName}>
                      {personName(person, identity?.username)}
                    </td>
                    <td className="cell-wrap" data-l={copy.manager.columnUsername}>
                      {person.username}
                    </td>
                    <td data-l={copy.manager.columnRole}>{ROLE_TEXTS[person.role]}</td>
                    <td className="cell-nowrap" data-l={copy.manager.columnStatus}>
                      <span className="state-chip" data-state={person.status}>
                        {STATUS_TEXTS[person.status]}
                      </span>
                    </td>
                    {isManager && (
                      // Left really empty for an active person: the phone layout hides it with `:empty`.
                      <td className="cell-action" data-l={copy.manager.columnAction}>
                        {person.status !== "ativo" && (
                          <div className="row-actions">
                            <button
                              className="button button-small"
                              type="button"
                              disabled={issuing}
                              aria-label={`${copy.manager.renewInvite}: ${person.name}`}
                              onClick={(event) => void handleRenew(person, event.currentTarget)}
                            >
                              {copy.manager.renewInvite}
                            </button>
                            {person.status === "convite_pendente" && (
                              <button
                                className="button button-small button-danger"
                                type="button"
                                disabled={issuing}
                                aria-label={`${copy.manager.cancelInvite}: ${person.name}`}
                                onClick={(event) => openDialog({ kind: "cancel", opener: event.currentTarget, person })}
                              >
                                {copy.manager.cancelInvite}
                              </button>
                            )}
                          </div>
                        )}
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {people && !people.some((person) => person.role === "accountant") && (
          <p className="muted table-note">{copy.manager.noAccountants}</p>
        )}
      </section>
      {dialog?.kind === "new" && (
        <NewAccountantDialog
          apiClient={apiClient}
          opener={dialog.opener}
          fallbackFocusRef={newButtonRef}
          onClose={closeDialog}
          onCreated={handleCreated}
          onSessionExpired={handleSessionExpired}
        />
      )}
      {dialog?.kind === "cancel" && (
        <CancelInvitationDialog
          apiClient={apiClient}
          person={dialog.person}
          opener={dialog.opener}
          fallbackFocusRef={newButtonRef}
          onClose={closeDialog}
          onCancelled={() => handleCancelled(dialog.person.id)}
          onStale={() => void loadPeople()}
          onSessionExpired={handleSessionExpired}
        />
      )}
    </AppShell>
  );
}
