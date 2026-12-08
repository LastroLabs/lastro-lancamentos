import { copy } from "../../../copy";

export interface ClientAnswerNoteProps {
  answer?: { label: string } | null;
}

/** Show the client's own words on the accountant's review row. */
export function ClientAnswerNote({ answer }: ClientAnswerNoteProps) {
  if (!answer) return null;
  return <p className="review-meta">{`${copy.accountant.clientSaid} ${answer.label}`}</p>;
}
