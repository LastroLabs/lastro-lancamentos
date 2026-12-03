import { type FormEvent, useEffect, useState } from "react";
import { copy } from "../copy";

export interface UploadAccount {
  id: string;
  nickname: string;
  bankCode: string;
  bankName: string;
}

export interface UploadFormProps {
  accounts: UploadAccount[];
  onSubmit: (accountId: string, file: File) => void;
  busy: boolean;
  defaultAccountId?: string;
}

export function UploadForm({ accounts, onSubmit, busy, defaultAccountId = "" }: UploadFormProps) {
  const [accountId, setAccountId] = useState(defaultAccountId || (accounts.length === 1 ? accounts[0].id : ""));
  const [file, setFile] = useState<File | null>(null);
  const [error, setError] = useState("");
  const [errorField, setErrorField] = useState<"account" | "file" | null>(null);

  useEffect(() => {
    setAccountId((current) => {
      if (defaultAccountId) return defaultAccountId;
      if (accounts.some((account) => account.id === current)) return current;
      return accounts.length === 1 ? accounts[0].id : "";
    });
  }, [accounts, defaultAccountId]);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accountId) {
      setError(copy.general.chooseBankAccount);
      setErrorField("account");
      return;
    }
    if (!file) {
      setError(copy.general.chooseOfxFile);
      setErrorField("file");
      return;
    }
    setError("");
    setErrorField(null);
    onSubmit(accountId, file);
  }

  return (
    <form className="card" onSubmit={handleSubmit}>
      <div className="field">
        <label htmlFor="upload-account">{copy.general.bankAccount}</label>
        <select
          id="upload-account"
          value={accountId}
          onChange={(event) => setAccountId(event.target.value)}
          aria-invalid={errorField === "account" || undefined}
          aria-describedby={errorField === "account" ? "upload-account-error" : undefined}
        >
          <option value="">{copy.general.chooseAccountOption}</option>
          {accounts.map((account) => (
            <option key={account.id} value={account.id}>
              {`${account.nickname} · ${account.bankName}`}
            </option>
          ))}
        </select>
      </div>
      <div className="field">
        <label htmlFor="upload-file">{copy.general.ofxFile}</label>
        <input
          id="upload-file"
          type="file"
          accept=".ofx"
          aria-invalid={errorField === "file" || undefined}
          aria-describedby={errorField === "file" ? "upload-file-error" : undefined}
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
      </div>
      {error && (
        <p className="alert" role="alert" id={errorField ? `upload-${errorField}-error` : undefined}>
          {error}
        </p>
      )}
      <button className="button button-primary" type="submit" disabled={busy}>
        {copy.general.sendStatement}
      </button>
    </form>
  );
}
