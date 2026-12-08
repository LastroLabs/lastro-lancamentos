import type { FormEventHandler } from "react";
import type { components } from "../../../api/schema";
import { Icon } from "../../../components/Icon";
import { copy } from "../../../copy";
import { formatDate } from "../../../format/formatDate";

type ClientLink = components["schemas"]["ClientLinkResponse"];

export interface LinkSectionProps {
  period: string;
  link: ClientLink | null;
  address: string;
  busy: boolean;
  onPeriodChange: (period: string) => void;
  onGenerate: FormEventHandler<HTMLFormElement>;
  onCopy: () => void;
  onInvalidate: () => void;
}

/** Current monthly link form and result; WEB-06 will improve the public URL. */
export function LinkSection({
  period,
  link,
  address,
  busy,
  onPeriodChange,
  onGenerate,
  onCopy,
  onInvalidate,
}: LinkSectionProps) {
  return (
    <section className="card stack">
      <h2>{copy.accountant.linkPanel}</h2>
      <form className="link-form" onSubmit={onGenerate}>
        <div className="field">
          <label htmlFor="link-period">{copy.accountant.period}</label>
          <input
            id="link-period"
            value={period}
            onChange={(event) => onPeriodChange(event.target.value)}
            inputMode="numeric"
            placeholder={copy.accountant.periodPlaceholder}
          />
        </div>
        <button className="button button-primary" type="submit" disabled={busy}>
          <Icon name="link" />
          {copy.accountant.generateLink}
        </button>
      </form>
      {link && (
        <div className="stack link-result">
          <div className="field">
            <span className="lab">{copy.accountant.linkAddress}</span>
            <div className="link-line">
              <p className="link-address">{address}</p>
              <button className="button" type="button" onClick={onCopy}>
                <Icon name="copy" />
                {copy.accountant.copyLink}
              </button>
            </div>
            <span className="hint">{`${copy.accountant.expiresAt} ${formatDate(link.expires_at)}`}</span>
          </div>
          <div className="inline-actions">
            <button className="button button-danger button-small" type="button" onClick={onInvalidate} disabled={busy}>
              {copy.accountant.invalidateLink}
            </button>
            <span className="muted sm">{copy.accountant.invalidateHint}</span>
          </div>
        </div>
      )}
    </section>
  );
}
