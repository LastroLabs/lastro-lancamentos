import type { components } from "../../../api/schema";
import { Icon } from "../../../components/Icon";
import { copy } from "../../../copy";

type Account = components["schemas"]["BankAccountResponse"];

export interface BankAccountsSectionProps {
  accounts: Account[] | null;
}

/** Current bank account list; CAD-10 will add editing here. */
export function BankAccountsSection({ accounts }: BankAccountsSectionProps) {
  return (
    <section className="card stack">
      <h2>{copy.accountant.bankAccounts}</h2>
      {accounts?.length === 0 && <p className="muted">{copy.accountant.emptyBankAccounts}</p>}
      {accounts && accounts.length > 0 && (
        <ul className="account-list">
          {accounts.map((account) => (
            <li key={account.id}>
              <Icon name="bank" />
              {`${account.nickname} · ${account.bank} ${account.bank_name}`}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
