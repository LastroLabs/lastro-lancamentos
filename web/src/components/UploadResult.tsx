import { copy } from "../copy";
import { Banner } from "./Banner";

export interface UploadResultProps {
  kind: "received" | "refused";
  message: string;
  warnings?: readonly string[];
  onSendAnother: () => void;
}

export function UploadResult({ kind, message, warnings = [], onSendAnother }: UploadResultProps) {
  return (
    <section className="result" aria-live="polite">
      {kind === "received" && (
        <span className="chk" aria-hidden="true">
          <svg width="56" height="56" viewBox="0 0 44 44" aria-hidden="true" focusable="false">
            <circle cx="22" cy="22" r="21" fill="var(--okb)" />
            <path
              d="M13 22.5l6 6L31 16"
              fill="none"
              stroke="var(--ok)"
              strokeWidth="3.2"
              strokeLinecap="round"
              strokeLinejoin="round"
              pathLength="1"
            />
          </svg>
        </span>
      )}
      <Banner kind={kind === "received" ? "success" : "error"} role={kind === "refused" ? "alert" : "status"}>
        {message}
      </Banner>
      {warnings.map((warning) => (
        <Banner key={warning} kind="warning" role="status">
          {warning}
        </Banner>
      ))}
      <button className="button button-large" type="button" onClick={onSendAnother}>
        {copy.general.sendAnotherStatement}
      </button>
    </section>
  );
}
