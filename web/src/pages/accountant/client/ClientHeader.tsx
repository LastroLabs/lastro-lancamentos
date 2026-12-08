import { Link, useNavigate } from "@tanstack/react-router";
import { type FormEvent, useRef, useState } from "react";
import type { ApiClient } from "../../../api/client";
import type { components } from "../../../api/schema";
import { Icon } from "../../../components/Icon";
import { copy } from "../../../copy";
import { formatCnpj } from "../../../format/formatCnpj";
import { DeactivateClientDialog } from "./DeactivateClientDialog";
import type { Feedback } from "./feedback";

type Client = components["schemas"]["ClientDetailResponse"];

export interface ClientHeaderProps {
  apiClient: ApiClient;
  client: Client | null;
  clientId: string;
  back: "/chefe" | "/contador";
  reviewPeriod: string | null;
  role: "manager" | "accountant" | undefined;
  feedback: Feedback;
  onRenamed: (client: Client) => void;
}

/** Client heading: masked CNPJ, name editing, deactivation (manager) and the review link. */
export function ClientHeader({
  apiClient,
  client,
  clientId,
  back,
  reviewPeriod,
  role,
  feedback,
  onRenamed,
}: ClientHeaderProps) {
  const navigate = useNavigate();
  const headerRef = useRef<HTMLDivElement>(null);
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [opener, setOpener] = useState<HTMLElement | null>(null);

  async function saveName(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    feedback.start();
    setBusy(true);
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.PATCH("/api/v1/clients/{client_id}", {
        params: { path: { client_id: clientId } },
        body: { name },
      });
      if (data) {
        onRenamed(data);
        setEditing(false);
        feedback.done(copy.accountant.nameSaved);
      } else feedback.problem(problem, response);
    } catch {
      feedback.network();
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="ph" ref={headerRef}>
      <div>
        <Link className="crumb" to={back}>
          <Icon name="chevL" size={14} />
          {copy.accountant.backToPortfolio}
        </Link>
        <h1>{client?.name ?? copy.accountant.clientDetails}</h1>
        {client && <p className="page-lede">{formatCnpj(client.cnpj)}</p>}
        {client && editing && (
          <form className="stack" onSubmit={(event) => void saveName(event)}>
            <div className="field">
              <label htmlFor="client-name">{copy.accountant.clientName}</label>
              <input id="client-name" value={name} onChange={(event) => setName(event.target.value)} />
            </div>
            <div>
              <button className="button button-primary" type="submit" disabled={busy}>
                {copy.accountant.saveName}
              </button>{" "}
              <button className="button button-ghost" type="button" disabled={busy} onClick={() => setEditing(false)}>
                {copy.accountant.cancel}
              </button>
            </div>
          </form>
        )}
        {client && !editing && (
          <div>
            <button
              className="button button-small button-ghost"
              type="button"
              onClick={() => {
                setName(client.name);
                setEditing(true);
              }}
            >
              {copy.accountant.editName}
            </button>
            {role === "manager" && (
              <>
                {" "}
                <button
                  className="button button-small button-danger"
                  type="button"
                  onClick={(event) => setOpener(event.currentTarget)}
                >
                  {copy.accountant.deactivate}
                </button>
              </>
            )}
          </div>
        )}
      </div>
      {client && reviewPeriod && (
        <Link
          className="button button-primary"
          to="/contador/clientes/$clientId/revisao/$period"
          params={{ clientId, period: reviewPeriod }}
        >
          {copy.accountant.reviewMonth}
        </Link>
      )}
      {opener && (
        <DeactivateClientDialog
          apiClient={apiClient}
          clientId={clientId}
          opener={opener}
          fallbackFocusRef={headerRef}
          onClose={() => setOpener(null)}
          onDeactivated={() => void navigate({ to: back })}
          onSessionExpired={(reason) => void navigate({ to: "/entrar", state: { motivo: reason } })}
        />
      )}
    </div>
  );
}
