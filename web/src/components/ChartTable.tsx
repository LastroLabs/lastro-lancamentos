import type { components } from "../api/schema";
import { copy } from "../copy";

type LedgerAccount = components["schemas"]["LedgerAccountResponse"];

export interface ChartTableProps {
  accounts: LedgerAccount[];
}

/** Number of ancestors of an account, following `parent_classification` through the list. */
function depthOf(account: LedgerAccount, parents: Map<string, string | null>): number {
  let depth = 0;
  let parent = account.parent_classification;
  // The size limit stops a loop if the data ever had a cycle.
  while (parent !== null && parents.has(parent) && depth < parents.size) {
    depth += 1;
    parent = parents.get(parent) ?? null;
  }
  return depth;
}

/** The accounts of the current chart, in the order of the API. */
export function ChartTable({ accounts }: ChartTableProps) {
  const parents = new Map(accounts.map((account) => [account.classification, account.parent_classification]));

  return (
    <table className="data-table chart-table" aria-label={copy.chart.tableName}>
      <thead>
        <tr>
          <th scope="col">{copy.chart.classification}</th>
          <th scope="col">{copy.chart.account}</th>
          <th scope="col">{copy.chart.kind}</th>
          <th scope="col">{copy.chart.reducedCode}</th>
        </tr>
      </thead>
      <tbody>
        {accounts.map((account) => (
          <tr key={account.id} data-kind={account.kind}>
            <td className="cell-nowrap" data-l={copy.chart.classification}>
              {account.classification}
            </td>
            <td className="cell-wrap chart-account" data-l={copy.chart.account} data-depth={depthOf(account, parents)}>
              {account.name}
            </td>
            <td className="cell-nowrap" data-l={copy.chart.kind}>
              {account.kind === "S" ? copy.chart.group : copy.chart.analytic}
            </td>
            <td className="cell-nowrap" data-l={copy.chart.reducedCode}>
              {account.reduced_code ?? <span className="muted">{copy.chart.noReducedCode}</span>}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
