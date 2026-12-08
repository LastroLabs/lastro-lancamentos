import { type FormEvent, useState } from "react";
import type { ApiClient } from "../../../api/client";
import type { components } from "../../../api/schema";
import { Icon } from "../../../components/Icon";
import { ListSkeleton } from "../../../components/ListSkeleton";
import { copy } from "../../../copy";
import type { Feedback } from "./feedback";

type Account = components["schemas"]["BankAccountResponse"];
type AccountPatch = components["schemas"]["BankAccountPatch"];

export interface BankAccountsSectionProps {
  apiClient: ApiClient;
  clientId: string;
  accounts: Account[] | null;
  feedback: Feedback;
  onChanged: () => Promise<void>;
}

interface Values {
  bank: string;
  nickname: string;
  firstMonth: string;
  lastMonth: string;
}

const BLANK: Values = { bank: "", nickname: "", firstMonth: "", lastMonth: "" };

interface AccountFormProps {
  idPrefix: string;
  values: Values;
  submitLabel: string;
  busy: boolean;
  onChange: (values: Values) => void;
  onSubmit: () => void;
  onCancel?: () => void;
}

function AccountForm({ idPrefix, values, submitLabel, busy, onChange, onSubmit, onCancel }: AccountFormProps) {
  const fields = [
    ["bank", copy.accountant.accountBank, copy.accountant.accountBankHint],
    ["nickname", copy.accountant.accountNickname, ""],
    ["firstMonth", copy.accountant.accountFirstMonth, copy.accountant.accountMonthHint],
    ["lastMonth", copy.accountant.accountLastMonth, ""],
  ] as const;
  return (
    <form
      className="stack"
      onSubmit={(event: FormEvent<HTMLFormElement>) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      {fields.map(([key, label, hint]) => (
        <div className="field" key={key}>
          <label htmlFor={`${idPrefix}-${key}`}>{label}</label>
          <input
            id={`${idPrefix}-${key}`}
            value={values[key]}
            onChange={(event) => onChange({ ...values, [key]: event.target.value })}
          />
          {hint && <p className="field-hint">{hint}</p>}
        </div>
      ))}
      <div>
        <button className="button button-primary" type="submit" disabled={busy}>
          {submitLabel}
        </button>
        {onCancel && (
          <>
            {" "}
            <button className="button button-danger" type="button" disabled={busy} onClick={onCancel}>
              {copy.accountant.cancel}
            </button>
          </>
        )}
      </div>
    </form>
  );
}

function valuesOf(account: Account): Values {
  return {
    bank: account.bank,
    nickname: account.nickname,
    firstMonth: account.first_month ?? "",
    lastMonth: account.last_month ?? "",
  };
}

/** Only what changed, so the server judges each field (the bank cannot change). */
function changes(account: Account, values: Values): AccountPatch {
  const patch: AccountPatch = {};
  if (values.bank !== account.bank) patch.bank = values.bank;
  if (values.nickname !== account.nickname) patch.nickname = values.nickname;
  if (values.firstMonth !== (account.first_month ?? "")) patch.first_month = values.firstMonth || null;
  if (values.lastMonth !== (account.last_month ?? "")) patch.last_month = values.lastMonth || null;
  return patch;
}

/** Bank accounts of the client: list, add and edit (CAD-10). */
export function BankAccountsSection({ apiClient, clientId, accounts, feedback, onChanged }: BankAccountsSectionProps) {
  const [fresh, setFresh] = useState<Values>(BLANK);
  const [adding, setAdding] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [edited, setEdited] = useState<Values>(BLANK);
  const [busy, setBusy] = useState(false);

  async function run(request: () => Promise<{ ok: boolean; problem: unknown; response: Response }>, message: string) {
    feedback.start();
    setBusy(true);
    try {
      const { ok, problem, response } = await request();
      if (ok) {
        await onChanged();
        feedback.done(message);
      } else feedback.problem(problem, response);
      return ok;
    } catch {
      feedback.network();
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function add() {
    const body = {
      bank: fresh.bank,
      nickname: fresh.nickname,
      ...(fresh.firstMonth && { first_month: fresh.firstMonth }),
      ...(fresh.lastMonth && { last_month: fresh.lastMonth }),
    };
    const ok = await run(async () => {
      const { data, error, response } = await apiClient.POST("/api/v1/clients/{client_id}/bank-accounts", {
        params: { path: { client_id: clientId } },
        body,
      });
      return { ok: Boolean(data), problem: error, response };
    }, copy.accountant.accountAdded);
    if (ok) {
      setFresh(BLANK);
      setAdding(false);
    }
  }

  async function save(account: Account) {
    const ok = await run(async () => {
      const { data, error, response } = await apiClient.PATCH(
        "/api/v1/clients/{client_id}/bank-accounts/{account_id}",
        { params: { path: { client_id: clientId, account_id: account.id } }, body: changes(account, edited) },
      );
      return { ok: Boolean(data), problem: error, response };
    }, copy.accountant.accountSaved);
    if (ok) setEditingId(null);
  }

  return (
    <section className="card stack">
      <h2>{copy.accountant.bankAccounts}</h2>
      {accounts === null && <ListSkeleton rows={2} />}
      {accounts?.length === 0 && <p className="muted">{copy.accountant.emptyBankAccounts}</p>}
      {accounts && accounts.length > 0 && (
        <ul className="account-list">
          {accounts.map((account) => (
            <li key={account.id}>
              {editingId === account.id ? (
                <AccountForm
                  idPrefix={`account-${account.id}`}
                  values={edited}
                  submitLabel={copy.accountant.saveAccount}
                  busy={busy}
                  onChange={setEdited}
                  onSubmit={() => void save(account)}
                  onCancel={() => setEditingId(null)}
                />
              ) : (
                <>
                  <Icon name="bank" />
                  <span>{`${account.nickname} · ${account.bank} ${account.bank_name}`}</span>
                  {(account.first_month || account.last_month) && (
                    <span className="muted">{` ${account.first_month ?? ""} – ${account.last_month ?? ""}`}</span>
                  )}{" "}
                  <button
                    className="button button-small button-ghost"
                    type="button"
                    onClick={() => {
                      setEdited(valuesOf(account));
                      setEditingId(account.id);
                    }}
                  >
                    {copy.accountant.editAccount}
                  </button>
                </>
              )}
            </li>
          ))}
        </ul>
      )}
      {adding ? (
        <div className="reveal">
          <div className="reveal-inner">
            <AccountForm
              idPrefix="new-account"
              values={fresh}
              submitLabel={copy.accountant.saveAccount}
              busy={busy}
              onChange={setFresh}
              onSubmit={() => void add()}
              onCancel={() => {
                setAdding(false);
                setFresh(BLANK);
              }}
            />
          </div>
        </div>
      ) : (
        <div>
          <button className="button" type="button" onClick={() => setAdding(true)}>
            <Icon name="plus" size={16} />
            {copy.accountant.openAddAccount}
          </button>
        </div>
      )}
    </section>
  );
}
