import type { components } from "./schema";

type ReviewItem = components["schemas"]["ReviewItemResponse"];
type ReviewGroupsResponse = components["schemas"]["ReviewGroupsResponse"];
type AccountOption = components["schemas"]["AccountOptionResponse"];

export interface ReviewItemView {
  transactionId: string;
  postedOn: string;
  amountCents: number;
  description: string;
  bankAccountNickname: string;
  accountCode: string | null;
  accountName: string | null;
  source: string;
  confidence: string;
  state: string;
}

export interface ReviewGroups {
  ready: ReviewItemView[];
  client_confirmed: ReviewItemView[];
  pending: ReviewItemView[];
}

function itemView(item: ReviewItem): ReviewItemView {
  return {
    transactionId: item.transaction_id,
    postedOn: item.posted_on,
    amountCents: item.amount_cents,
    description: item.description,
    bankAccountNickname: item.bank_account_nickname,
    accountCode: item.account_code,
    accountName: item.account_name,
    source: item.source,
    confidence: item.confidence,
    state: item.state,
  };
}

/** Convert the generated API shape once, at the browser's API boundary. */
export function reviewGroupsView(groups: ReviewGroupsResponse): ReviewGroups {
  return {
    ready: groups.ready.items.map(itemView),
    client_confirmed: groups.client_confirmed.items.map(itemView),
    pending: groups.pending.items.map(itemView),
  };
}

/** The review API promises only analytic accounts in this list. */
export function reviewAccountOptions(accounts: AccountOption[]) {
  return accounts.map((account) => ({ code: account.code, name: account.name, kind: "A" }));
}
