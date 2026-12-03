import { copy } from "../copy";

export interface UploadResultProps {
  kind: "received" | "refused";
  message: string;
  onSendAnother: () => void;
}

export function UploadResult({ kind, message, onSendAnother }: UploadResultProps) {
  return (
    <section className="card stack" aria-live="polite">
      <div className={kind === "received" ? "alert success" : "alert"} role={kind === "refused" ? "alert" : "status"}>
        {message}
      </div>
      <button className="button" type="button" onClick={onSendAnother}>
        {copy.general.sendAnotherStatement}
      </button>
    </section>
  );
}
