import { copy } from "../copy";

export interface SourceBadgeProps {
  source: string;
  confidence: string;
}

export function SourceBadge({ source, confidence }: SourceBadgeProps) {
  const sourceNames: Record<string, string> = {
    regra: copy.accountant.sourceRule,
    historico: copy.accountant.sourceHistory,
    ia: copy.accountant.sourceAi,
    nenhuma: copy.accountant.sourceNone,
  };
  const confidenceNames: Record<string, string> = {
    alta: copy.accountant.confidenceHigh,
    media: copy.accountant.confidenceMedium,
    baixa: copy.accountant.confidenceLow,
  };
  const label =
    source === "nenhuma"
      ? copy.accountant.sourceNone
      : `${sourceNames[source] ?? source} · ${confidenceNames[confidence] ?? confidence}`;
  return (
    <span className="source-badge" data-source={source}>
      {label}
    </span>
  );
}
