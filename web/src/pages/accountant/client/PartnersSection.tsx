import { type FormEvent, useState } from "react";
import type { ApiClient } from "../../../api/client";
import type { components } from "../../../api/schema";
import { EmptyState } from "../../../components/EmptyState";
import { Icon } from "../../../components/Icon";
import { ListSkeleton } from "../../../components/ListSkeleton";
import { copy } from "../../../copy";
import type { Feedback } from "./feedback";

type Partner = components["schemas"]["PartnerResponse"];

export interface PartnersSectionProps {
  apiClient: ApiClient;
  clientId: string;
  /** `null` while the client is loading. */
  partners: Partner[] | null;
  feedback: Feedback;
  onChanged: () => Promise<void>;
}

/** Partners of the client: the list and a form to add one by name. */
export function PartnersSection({ apiClient, clientId, partners, feedback, onChanged }: PartnersSectionProps) {
  const [name, setName] = useState("");
  const [adding, setAdding] = useState(false);
  const [busy, setBusy] = useState(false);

  async function add(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    feedback.start();
    setBusy(true);
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/clients/{client_id}/partners", {
        params: { path: { client_id: clientId } },
        body: { name },
      });
      if (data) {
        setName("");
        setAdding(false);
        await onChanged();
        feedback.done(copy.accountant.partnerAdded);
      } else feedback.problem(problem, response);
    } catch {
      feedback.network();
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card stack">
      <h2>{copy.accountant.partners}</h2>
      {partners === null && <ListSkeleton rows={2} />}
      {partners?.length === 0 && (
        <>
          <h3>{copy.accountant.partnersEmptyTitle}</h3>
          <EmptyState>{copy.accountant.partnersEmpty}</EmptyState>
        </>
      )}
      {partners && partners.length > 0 && (
        <ul className="account-list">
          {partners.map((partner) => (
            <li key={partner.id}>{partner.name}</li>
          ))}
        </ul>
      )}
      {adding ? (
        <div className="reveal">
          <div className="reveal-inner">
            <form className="stack" onSubmit={(event) => void add(event)}>
              <div className="field">
                <label htmlFor="partner-name">{copy.accountant.partnerName}</label>
                <input id="partner-name" value={name} onChange={(event) => setName(event.target.value)} />
                <p className="field-hint">{copy.accountant.partnerHint}</p>
              </div>
              <div>
                <button className="button button-primary" type="submit" disabled={busy}>
                  {copy.accountant.savePartner}
                </button>{" "}
                <button
                  className="button button-danger"
                  type="button"
                  disabled={busy}
                  onClick={() => {
                    setAdding(false);
                    setName("");
                  }}
                >
                  {copy.accountant.cancel}
                </button>
              </div>
            </form>
          </div>
        </div>
      ) : (
        <div>
          <button className="button" type="button" onClick={() => setAdding(true)}>
            <Icon name="plus" size={16} />
            {copy.accountant.openAddPartner}
          </button>
        </div>
      )}
    </section>
  );
}
