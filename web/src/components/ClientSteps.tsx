import { copy } from "../copy";

/** "Passo N de 3 · Nome" with three bars: the ones before the current step are done. */
export function ClientSteps({ step, name }: { step: 1 | 2 | 3; name: string }) {
  return (
    <div className="steps">
      <p className="steps-label">{copy.client.progress.replace("{n}", String(step)).replace("{name}", name)}</p>
      <div className="steps-bars" aria-hidden="true">
        {[1, 2, 3].map((position) => (
          <i key={position} data-state={position < step ? "done" : position === step ? "current" : "next"} />
        ))}
      </div>
    </div>
  );
}
