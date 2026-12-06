import { type FormEvent, useEffect, useRef, useState } from "react";
import { copy } from "../copy";
import { Banner } from "./Banner";
import { Icon } from "./Icon";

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
  const fileInput = useRef<HTMLInputElement>(null);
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

  function removeFile() {
    setFile(null);
    if (fileInput.current) fileInput.current.value = "";
  }

  return (
    <form className="upload-form" onSubmit={handleSubmit}>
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
          ref={fileInput}
          id="upload-file"
          className="file-input"
          type="file"
          accept=".ofx,.pdf"
          aria-invalid={errorField === "file" || undefined}
          aria-describedby={errorField === "file" ? "upload-file-error" : "upload-file-hint"}
          onChange={(event) => setFile(event.target.files?.[0] ?? null)}
        />
        {file ? (
          <div className="file-row">
            <Icon name="file" size={20} />
            <div className="grow">
              <b>{file.name}</b>
              <span className="hint">
                {copy.general.fileSize.replace("{n}", String(Math.max(1, Math.round(file.size / 1024))))}
              </span>
            </div>
            <button
              className="button file-remove"
              type="button"
              onClick={removeFile}
              aria-label={copy.general.removeFile}
            >
              <Icon name="x" size={16} />
            </button>
          </div>
        ) : (
          <label className="button button-large file-pick" htmlFor="upload-file" aria-hidden="true">
            <Icon name="upload" />
            {copy.general.chooseFile}
          </label>
        )}
        <p id="upload-file-hint" className="hint">
          {copy.client.fileHint}
        </p>
      </div>
      {error && (
        <Banner role="alert" id={errorField ? `upload-${errorField}-error` : undefined}>
          {error}
        </Banner>
      )}
      <button className="button button-primary button-large" type="submit" disabled={busy}>
        <Icon name="send" />
        {copy.general.sendStatement}
      </button>
    </form>
  );
}
