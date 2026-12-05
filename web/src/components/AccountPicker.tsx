import { copy } from "../copy";

export interface LedgerOption {
  code: string;
  name: string;
  kind: string;
}

export interface AccountPickerProps {
  accounts: LedgerOption[];
  value: string;
  onChange: (code: string) => void;
}

export function AccountPicker({ accounts, value, onChange }: AccountPickerProps) {
  return (
    <div className="field">
      <label htmlFor="ledger-account">{copy.accountant.ledgerAccount}</label>
      <select id="ledger-account" className="picker" value={value} onChange={(event) => onChange(event.target.value)}>
        <option value="">{copy.accountant.chooseLedgerAccount}</option>
        {accounts
          .filter((account) => account.kind === "A")
          .map((account) => (
            <option key={account.code} value={account.code}>{`${account.code} ${account.name}`}</option>
          ))}
      </select>
    </div>
  );
}
