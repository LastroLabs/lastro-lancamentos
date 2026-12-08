import { type ChangeEvent, type FormEvent, useRef, useState } from "react";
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
  accountId: string;
  onAccountChange: (accountId: string) => void;
  files: File[];
  onFilesChange: (files: File[]) => void;
  onSubmit: () => void;
  busy: boolean;
}

function fileKind(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot >= 0 ? name.slice(dot + 1).toUpperCase() : "";
}

/** Step 1 of the client page: the account, then one or more statement files (OFX or PDF). */
export function UploadForm({
  accounts,
  accountId,
  onAccountChange,
  files,
  onFilesChange,
  onSubmit,
  busy,
}: UploadFormProps) {
  const fileInput = useRef<HTMLInputElement>(null);
  const [accountError, setAccountError] = useState(false);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!accountId) {
      setAccountError(true);
      return;
    }
    setAccountError(false);
    onSubmit();
  }

  function pick(event: ChangeEvent<HTMLInputElement>) {
    const picked = Array.from(event.target.files ?? []);
    if (picked.length) onFilesChange([...files, ...picked]);
    event.target.value = "";
  }

  const sendLabel =
    files.length === 1 ? copy.client.sendOne : copy.client.sendMany.replace("{n}", String(files.length));

  return (
    <form className="upload-form" onSubmit={handleSubmit}>
      <h1>{files.length ? copy.client.readyTitle : copy.client.pickTitle}</h1>
      <div className="field">
        <label htmlFor="upload-account">{copy.general.bankAccount}</label>
        <select
          id="upload-account"
          value={accountId}
          onChange={(event) => {
            setAccountError(false);
            onAccountChange(event.target.value);
          }}
          aria-invalid={accountError || undefined}
          aria-describedby={accountError ? "upload-account-error" : undefined}
        >
          <option value="">{copy.general.chooseAccountOption}</option>
          {accounts.map((account) => (
            <option key={account.id} value={account.id}>
              {`${account.nickname} · ${account.bankName}`}
            </option>
          ))}
        </select>
      </div>
      <input
        ref={fileInput}
        id="upload-file"
        className="file-input"
        type="file"
        accept=".ofx,.pdf"
        multiple
        aria-label={copy.client.fileInputLabel}
        onChange={pick}
      />
      {files.length > 0 && (
        <ul className="file-list">
          {files.map((file) => (
            <li className="file-row" key={`${file.name}-${file.size}-${files.indexOf(file)}`}>
              <Icon name="file" size={20} />
              <div className="grow">
                <b>{file.name}</b>
                <span className="hint">
                  {`${fileKind(file.name)} · ${copy.general.fileSize.replace("{n}", String(Math.max(1, Math.round(file.size / 1024))))}`}
                </span>
              </div>
              <button
                className="button button-small file-remove"
                type="button"
                disabled={busy}
                onClick={() => onFilesChange(files.filter((other) => other !== file))}
                aria-label={`${copy.general.removeFile} ${file.name}`}
              >
                <Icon name="x" size={16} />
              </button>
            </li>
          ))}
        </ul>
      )}
      <label
        className={`button button-large file-pick${files.length ? "" : " button-primary"}`}
        htmlFor="upload-file"
        aria-hidden="true"
      >
        <Icon name={files.length ? "plus" : "upload"} />
        {files.length ? copy.client.addAnotherFile : copy.general.chooseFile}
      </label>
      <p className="muted sm">{copy.client.fileTypes}</p>
      {accountError && (
        <Banner role="alert" id="upload-account-error">
          {copy.general.chooseBankAccount}
        </Banner>
      )}
      {files.length > 0 && (
        <div className="client-bottom">
          <button className="button button-primary button-large" type="submit" disabled={busy}>
            {sendLabel}
          </button>
        </div>
      )}
    </form>
  );
}
