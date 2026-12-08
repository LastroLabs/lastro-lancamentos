import { useEffect, useId, useRef, useState } from "react";
import type { components } from "../api/schema";
import { copy } from "../copy";
import { formatDate, formatTime } from "../format/formatDate";
import { buildPublicUrl } from "../format/publicUrl";

export interface InvitationPanelProps {
  invitation: components["schemas"]["InvitationResponse"];
  /** A new invitation for someone who may already have a link. */
  replaced: boolean;
  onHide: () => void;
}

/**
 * The invitation link, shown only once. The code is a secret: it lives in the props and in this
 * screen only. Give each new invitation its own `key` (never the code), so the panel takes the
 * focus again and forgets the result of the last copy.
 */
export function InvitationPanel({ invitation, replaced, onHide }: InvitationPanelProps) {
  const [copied, setCopied] = useState<"done" | "failed" | null>(null);
  const panelRef = useRef<HTMLElement>(null);
  const linkRef = useRef<HTMLInputElement>(null);
  const titleId = useId();
  const linkId = useId();
  const address = buildPublicUrl(invitation.invitation_path);
  const expiry = `${copy.accountant.expiresAt} ${formatDate(invitation.expires_at)} ${copy.manager.atTime} ${formatTime(invitation.expires_at)}`;

  useEffect(() => {
    panelRef.current?.focus();
  }, []);

  async function handleCopy() {
    setCopied(null);
    try {
      // Without a clipboard this throws too, and lands in the same place.
      await navigator.clipboard.writeText(address);
      setCopied("done");
    } catch {
      setCopied("failed");
      linkRef.current?.focus();
      linkRef.current?.select();
    }
  }

  return (
    <section ref={panelRef} className="card invite-panel" aria-labelledby={titleId} tabIndex={-1}>
      <h2 id={titleId}>{`${copy.manager.inviteFor} ${invitation.name}`}</h2>
      {replaced && <p>{copy.manager.inviteReplaced}</p>}
      <p className="alert warn" role="status">
        {copy.manager.inviteOnce}
      </p>
      <p>{`${copy.manager.accountantUsername}: ${invitation.username}`}</p>
      <p>{copy.manager.inviteSend}</p>
      <div className="field">
        <label htmlFor={linkId}>{copy.manager.inviteLink}</label>
        <div className="invite-link-row">
          <input
            ref={linkRef}
            id={linkId}
            readOnly
            value={address}
            onFocus={(event) => event.currentTarget.select()}
            onClick={(event) => event.currentTarget.select()}
          />
          <button className="button button-primary" type="button" onClick={() => void handleCopy()}>
            {copy.accountant.copyLink}
          </button>
        </div>
      </div>
      <p>{expiry}</p>
      <button className="button button-ghost" type="button" onClick={onHide}>
        {copy.manager.hideInvite}
      </button>
      {copied === "done" && (
        <p className="alert success" role="status">
          {copy.accountant.linkCopied}
        </p>
      )}
      {copied === "failed" && (
        <p className="alert" role="alert">
          {copy.general.copyFailed}
        </p>
      )}
    </section>
  );
}
