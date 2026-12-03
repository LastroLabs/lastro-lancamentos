import { copy } from "../copy";
import { formatDay } from "../format/formatDate";
import { formatMoney } from "../format/formatMoney";
import { SourceBadge } from "./SourceBadge";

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

export interface ReviewBoardProps {
  statements: unknown[];
  groups: ReviewGroups;
  groupCounts?: Record<keyof ReviewGroups, number>;
  selectedIds: Set<string>;
  onToggle: (id: string) => void;
  sourceFilter: string;
  onAccept: (ids: string[]) => void;
  onChange: (id: string) => void;
  onPending: (id: string) => void;
  onAcceptOne?: (id: string) => void;
  busy?: boolean;
  reviewedCount: number;
  totalCount: number;
  notices: string[];
}

const STATE_NAMES: Record<string, string> = {
  a_revisar: copy.accountant.stateToReview,
  aceita: copy.accountant.stateAccepted,
  trocada: copy.accountant.stateChanged,
  pendente: copy.accountant.statePending,
};

export function ReviewBoard({
  groups,
  groupCounts,
  selectedIds,
  onToggle,
  sourceFilter,
  onAccept,
  onChange,
  onPending,
  onAcceptOne,
  busy = false,
  reviewedCount,
  totalCount,
  notices,
}: ReviewBoardProps) {
  const sections: { key: keyof ReviewGroups; title: string; items: ReviewItemView[] }[] = [
    { key: "ready", title: copy.accountant.ready, items: groups.ready },
    { key: "client_confirmed", title: copy.accountant.clientConfirmed, items: groups.client_confirmed },
    { key: "pending", title: copy.accountant.pending, items: groups.pending },
  ];
  const visibleReady = groups.ready.filter((item) => sourceFilter === "todas" || item.source === sourceFilter);
  const selectedVisible = visibleReady
    .filter((item) => selectedIds.has(item.transactionId))
    .map((item) => item.transactionId);

  return (
    <section className="card">
      <div className="page-head">
        <div>
          <h2>{copy.accountant.reviewBoard}</h2>
          <p className="muted">{`${copy.accountant.reviewed} ${reviewedCount} ${copy.accountant.of} ${totalCount}`}</p>
        </div>
        <button
          className="button button-primary"
          type="button"
          disabled={!selectedVisible.length || busy}
          onClick={() => onAccept(selectedVisible)}
        >
          {copy.accountant.acceptSelected}
        </button>
      </div>
      {notices.map((notice) => (
        <p className="alert notice" key={notice}>
          {notice}
        </p>
      ))}
      {sections.map((section) => {
        const items = section.key === "ready" ? visibleReady : section.items;
        return (
          <section className="review-group" key={section.key}>
            <h3>{`${section.title} (${groupCounts?.[section.key] ?? section.items.length})`}</h3>
            <ul className="review-list">
              {items.map((item) => (
                <li className="review-row" key={item.transactionId}>
                  {section.key === "ready" && (
                    <input
                      type="checkbox"
                      aria-label={`${copy.accountant.selectTransaction} ${item.description}`}
                      checked={selectedIds.has(item.transactionId)}
                      disabled={busy}
                      onChange={() => onToggle(item.transactionId)}
                    />
                  )}
                  <div>
                    <div className="review-description">{item.description}</div>
                    <div className="review-meta">{`${formatDay(item.postedOn)} · ${item.bankAccountNickname}`}</div>
                    <div className="review-tags">
                      <SourceBadge source={item.source} confidence={item.confidence} />
                      <span className="state-chip" data-state={item.state}>
                        {STATE_NAMES[item.state] ?? item.state}
                      </span>
                    </div>
                    {item.accountCode && (
                      <div className="review-meta">{`${item.accountCode} ${item.accountName ?? ""}`}</div>
                    )}
                    <div className="inline-actions">
                      {onAcceptOne && (
                        <button
                          className="button button-small"
                          type="button"
                          disabled={busy}
                          onClick={() => onAcceptOne(item.transactionId)}
                        >
                          {copy.accountant.acceptOne}
                        </button>
                      )}
                      <button
                        className="button button-small"
                        type="button"
                        disabled={busy}
                        onClick={() => onChange(item.transactionId)}
                      >
                        {copy.accountant.changeAccount}
                      </button>
                      <button
                        className="button button-small"
                        type="button"
                        disabled={busy}
                        onClick={() => onPending(item.transactionId)}
                      >
                        {copy.accountant.leavePending}
                      </button>
                    </div>
                  </div>
                  <span className={`money ${item.amountCents < 0 ? "neg" : "pos"}`}>
                    {formatMoney(item.amountCents)}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </section>
  );
}
