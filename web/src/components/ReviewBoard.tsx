import { copy } from "../copy";
import { formatDay } from "../format/formatDate";
import { formatMoney } from "../format/formatMoney";
import { ClientAnswerNote } from "../pages/accountant/review/ClientAnswerNote";
import { Banner } from "./Banner";
import { Icon } from "./Icon";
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
  clientAnswer?: { kind: string; label: string; answered_at: string } | null;
  openQuestionId?: string | null;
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
  onCancelQuestion?: (id: string) => void;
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

/**
 * Lines not reviewed yet come first and the reviewed ones (accepted, changed, pending) go below,
 * each block in date order. The sort is stable, so the API order breaks ties on the same day.
 */
function notReviewedFirst(items: ReviewItemView[]): ReviewItemView[] {
  const rank = (item: ReviewItemView) => (item.state === "a_revisar" ? 0 : 1);
  return [...items].sort((a, b) => rank(a) - rank(b) || a.postedOn.localeCompare(b.postedOn));
}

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
  onCancelQuestion,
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

  const percent = totalCount > 0 ? Math.round((reviewedCount / totalCount) * 100) : 0;
  const dots: Record<keyof ReviewGroups, string> = { ready: "cl", client_confirmed: "ok", pending: "pe" };
  return (
    <section className="card review-board">
      <div className="review-top">
        <div className="grow">
          <h2>{copy.accountant.reviewBoard}</h2>
          <p className="muted">{`${copy.accountant.reviewed} ${reviewedCount} ${copy.accountant.of} ${totalCount}`}</p>
          <div
            className="prog"
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={100}
            aria-valuenow={percent}
            aria-label={copy.accountant.reviewBoard}
          >
            <i style={{ width: `${percent}%` }} />
          </div>
        </div>
        <button
          className="button button-primary"
          type="button"
          disabled={!selectedVisible.length || busy}
          onClick={() => onAccept(selectedVisible)}
        >
          <Icon name="check" />
          {copy.accountant.acceptSelected}
        </button>
      </div>
      {notices.map((notice) => (
        <Banner kind="info" role="status" key={notice}>
          {notice}
        </Banner>
      ))}
      {sections.map((section) => {
        const items = notReviewedFirst(section.key === "ready" ? visibleReady : section.items);
        return (
          <section className="review-group" key={section.key}>
            <h3 className="sh">
              <i className={`dt ${dots[section.key]}`} aria-hidden="true" />
              {`${section.title} (${groupCounts?.[section.key] ?? section.items.length})`}
            </h3>
            <ul className="review-list">
              {items.length > 0 && (
                <li className="review-head" aria-hidden="true">
                  <span />
                  <span>{copy.accountant.colDate}</span>
                  <span>{copy.accountant.colDescription}</span>
                  <span className="r">{copy.accountant.colValue}</span>
                  <span>{copy.accountant.colAccount}</span>
                  <span />
                </li>
              )}
              {items.map((item) => (
                <li className="review-row" data-state={item.state} key={item.transactionId}>
                  <span className="review-check">
                    {section.key === "ready" && (
                      <input
                        type="checkbox"
                        aria-label={`${copy.accountant.selectTransaction} ${item.description}`}
                        checked={selectedIds.has(item.transactionId)}
                        disabled={busy}
                        onChange={() => onToggle(item.transactionId)}
                      />
                    )}
                  </span>
                  <span className="review-date">{formatDay(item.postedOn)}</span>
                  <div className="review-main">
                    <div className="review-description">{item.description}</div>
                    <div className="review-meta">{item.bankAccountNickname}</div>
                    <ClientAnswerNote answer={item.clientAnswer} />
                    {item.openQuestionId && <div className="review-meta">{copy.accountant.questionSentToClient}</div>}
                  </div>
                  <span className={`money ${item.amountCents < 0 ? "neg" : "pos"}`}>
                    {formatMoney(item.amountCents)}
                  </span>
                  <div className="review-account">
                    {item.accountCode && (
                      <span className="review-account-name">{`${item.accountCode} ${item.accountName ?? ""}`}</span>
                    )}
                    <div className="review-tags">
                      <SourceBadge source={item.source} confidence={item.confidence} />
                      <span className="state-chip" data-state={item.state}>
                        {STATE_NAMES[item.state] ?? item.state}
                      </span>
                    </div>
                  </div>
                  <div className="review-actions">
                    {item.openQuestionId && onCancelQuestion && (
                      <button
                        className="button button-small button-ghost"
                        type="button"
                        disabled={busy}
                        onClick={() => {
                          if (item.openQuestionId) onCancelQuestion?.(item.openQuestionId);
                        }}
                      >
                        {copy.accountant.cancelQuestion}
                      </button>
                    )}
                    {onAcceptOne && (
                      <button
                        className="button button-small button-primary"
                        type="button"
                        disabled={busy}
                        onClick={() => onAcceptOne(item.transactionId)}
                      >
                        <Icon name="check" size={16} />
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
                      className="button button-small button-ghost"
                      type="button"
                      disabled={busy}
                      onClick={() => onPending(item.transactionId)}
                    >
                      {copy.accountant.leavePending}
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </section>
  );
}
