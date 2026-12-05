import { type RefObject, useEffect, useId, useRef, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import type { components } from "../api/schema";
import { copy } from "../copy";
import { personName } from "../format/personName";
import { Dialog } from "./Dialog";

type Person = components["schemas"]["PersonResponse"];
export type AssignTarget = Pick<components["schemas"]["ClientListItem"], "id" | "name" | "responsible">;

/** Invitation situation shown after the name; an active person has no suffix. */
const STATUS_SUFFIX: Record<Person["status"], string> = {
  ativo: "",
  convite_pendente: copy.manager.invitePending,
  convite_vencido: copy.manager.inviteExpired,
  sem_convite: copy.manager.noInvite,
};

export interface AssignDialogProps {
  apiClient: ApiClient;
  /** The client as it was when the dialog opened; it decides between assigning and changing. */
  client: AssignTarget;
  currentUsername: string | undefined;
  opener: HTMLElement;
  fallbackFocusRef: RefObject<HTMLElement | null>;
  onClose: () => void;
  onSaved: (kind: "assigned" | "changed") => void;
  /** The server refused because the list on screen is out of date. */
  onStale: () => void;
  /** Must keep the same identity between renders, or the people are fetched again. */
  onSessionExpired: (reason: string) => void;
}

/** Assigns the first responsible, or changes it in two steps (choose, then confirm). */
export function AssignDialog({
  apiClient,
  client,
  currentUsername,
  opener,
  fallbackFocusRef,
  onClose,
  onSaved,
  onStale,
  onSessionExpired,
}: AssignDialogProps) {
  const [people, setPeople] = useState<Person[] | null>(null);
  const [choice, setChoice] = useState("");
  const [step, setStep] = useState<"choose" | "confirm">("choose");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const selectRef = useRef<HTMLSelectElement>(null);
  const confirmRef = useRef<HTMLDivElement>(null);
  const previousStep = useRef(step);
  const selectId = useId();
  const hintId = useId();

  const current = client.responsible;
  // Both ids are member ids, so the current responsible can be left out of the options.
  const options = people?.filter((person) => person.id !== current?.id);
  const chosen = options?.find((person) => person.id === choice);

  useEffect(() => {
    let active = true;
    apiClient
      .GET("/api/v1/accountants")
      .then(({ data, error: problem, response }) => {
        if (!active) return;
        if (data) setPeople(data);
        else if (response.status === 401) onSessionExpired(problemMessage(problem, response));
        else setError(problemMessage(problem, response));
      })
      .catch(() => {
        if (active) setError(copy.general.networkError);
      });
    return () => {
      active = false;
    };
  }, [apiClient, onSessionExpired]);

  // The field only exists after the people arrive.
  useEffect(() => {
    const select = selectRef.current;
    if (people && select && select.closest("dialog") === document.activeElement) select.focus();
  }, [people]);

  // The focused element leaves the page between steps; never leave the focus on the confirm button.
  useEffect(() => {
    if (previousStep.current === step) return;
    previousStep.current = step;
    if (step === "confirm") confirmRef.current?.focus();
    else selectRef.current?.focus();
  }, [step]);

  async function save() {
    if (!chosen || busy) return;
    setBusy(true);
    setError("");
    const request = { params: { path: { client_id: client.id } }, body: { member_id: chosen.id } };
    try {
      const {
        data,
        error: problem,
        response,
      } = current
        ? await apiClient.PUT("/api/v1/clients/{client_id}/assignment", request)
        : await apiClient.POST("/api/v1/clients/{client_id}/assignment", request);
      if (data) {
        onSaved(current ? "changed" : "assigned");
      } else if (response.status === 401) {
        onSessionExpired(problemMessage(problem, response));
      } else {
        setError(problemMessage(problem, response));
        if (response.status === 404 || response.status === 409) onStale();
      }
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  function optionLabel(person: Person): string {
    const name = personName(person, currentUsername);
    const suffix = STATUS_SUFFIX[person.status];
    return suffix ? `${name} · ${suffix}` : name;
  }

  const clientLine = <p>{`${copy.manager.columnClient}: ${client.name}`}</p>;
  const alert = error && (
    <p className="alert" role="alert">
      {error}
    </p>
  );

  return (
    <Dialog
      title={current ? copy.manager.changeResponsible : copy.manager.assignTitle}
      onClose={onClose}
      busy={busy}
      opener={opener}
      fallbackFocusRef={fallbackFocusRef}
      initialFocusRef={selectRef}
    >
      {step === "confirm" && current && chosen ? (
        // Different keys per step: React must not reuse "Continuar" as the confirm button.
        <>
          <div className="dialog-body" key="confirm-body">
            {clientLine}
            <div className="confirm-box" ref={confirmRef} tabIndex={-1}>
              <p className="confirm-title">{copy.manager.confirmIntro}</p>
              <p>{`${copy.manager.newResponsible}: ${personName(chosen, currentUsername)}`}</p>
              <ul>
                <li>
                  {current.username === currentUsername
                    ? copy.manager.youLoseAccess
                    : `${current.name} ${copy.manager.losesAccess}`}
                </li>
                <li>
                  {chosen.username === currentUsername
                    ? copy.manager.youGainAccess
                    : `${chosen.name} ${copy.manager.gainsAccess}`}
                </li>
                <li>{copy.manager.dataUnchanged}</li>
              </ul>
            </div>
            {alert}
          </div>
          <footer className="dialog-foot" key="confirm-foot">
            <button
              className="button"
              type="button"
              disabled={busy}
              onClick={() => {
                setError("");
                setStep("choose");
              }}
            >
              {copy.manager.backStep}
            </button>
            <button className="button button-primary" type="button" disabled={busy} onClick={() => void save()}>
              {copy.manager.confirmChange}
            </button>
          </footer>
        </>
      ) : (
        <>
          <div className="dialog-body" key="choose-body">
            {clientLine}
            {current && <p>{`${copy.manager.currentResponsible}: ${personName(current, currentUsername)}`}</p>}
            {!options && !error && (
              <p className="muted" role="status">
                {copy.manager.loadingPeople}
              </p>
            )}
            {options && current && options.length === 0 && (
              <p className="alert notice" role="status">
                {copy.manager.noOtherPerson}
              </p>
            )}
            {options && options.length > 0 && (
              <div className="field">
                <label htmlFor={selectId}>
                  {current ? copy.manager.newResponsible : copy.manager.columnResponsible}
                </label>
                <select
                  ref={selectRef}
                  id={selectId}
                  value={choice}
                  aria-describedby={current ? undefined : hintId}
                  onChange={(event) => setChoice(event.target.value)}
                >
                  <option value="">{copy.manager.choosePerson}</option>
                  {options.map((person) => (
                    <option key={person.id} value={person.id}>
                      {optionLabel(person)}
                    </option>
                  ))}
                </select>
                {!current && (
                  <p className="field-hint" id={hintId}>
                    {copy.manager.assignHint}
                  </p>
                )}
              </div>
            )}
            {alert}
          </div>
          <footer className="dialog-foot" key="choose-foot">
            <button className="button button-ghost" type="button" disabled={busy} onClick={onClose}>
              {copy.general.cancel}
            </button>
            <button
              className="button button-primary"
              type="button"
              disabled={!chosen || busy}
              onClick={() => {
                if (!current) {
                  void save();
                  return;
                }
                setError("");
                setStep("confirm");
              }}
            >
              {current ? copy.manager.continueChange : copy.manager.assignTitle}
            </button>
          </footer>
        </>
      )}
    </Dialog>
  );
}
