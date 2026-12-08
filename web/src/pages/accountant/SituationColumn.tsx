import type { components } from "../../api/schema";
import { copy } from "../../copy";

export type MonthSituation = components["schemas"]["MonthSituationResponse"];

export interface SituationColumnProps {
  situation?: MonthSituation;
}

function stateOf(situation: MonthSituation): string {
  return situation.classification_failed ? "falhou" : situation.stage;
}

/** Monthly situation cell rendered in the accountant and manager portfolio tables (ENV-06). */
export function SituationColumn({ situation }: SituationColumnProps) {
  if (!situation) {
    return <span className="muted">{copy.accountant.situationUnavailable}</span>;
  }
  return (
    <span className="state-chip" data-state={stateOf(situation)}>
      {situation.text}
    </span>
  );
}
