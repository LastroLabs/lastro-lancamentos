import { useId, useState } from "react";
import type { ApiClient } from "../api/client";
import { copy } from "../copy";
import { ChartOfAccountsBody } from "./ChartOfAccountsBody";

export interface ChartOfAccountsPanelProps {
  apiClient: ApiClient;
  clientId: string;
}

/**
 * Chart of accounts of one client. It starts closed and calls nothing until opened
 * (ORQ-TELAS, wave 3, D1). The server decides who may see it.
 */
export function ChartOfAccountsPanel({ apiClient, clientId }: ChartOfAccountsPanelProps) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const titleId = useId();
  const bodyId = useId();

  return (
    <section className="card chart-panel" aria-labelledby={titleId}>
      <div className="card-head">
        <h2 id={titleId}>{copy.chart.title}</h2>
        <button
          className="button"
          type="button"
          aria-expanded={open}
          aria-controls={open ? bodyId : undefined}
          disabled={busy}
          onClick={() => setOpen((current) => !current)}
        >
          {open ? copy.chart.hide : copy.chart.show}
        </button>
      </div>
      {open && (
        <div className="reveal">
          <div className="reveal-inner">
            <div className="chart-body" id={bodyId}>
              <ChartOfAccountsBody apiClient={apiClient} clientId={clientId} busy={busy} onBusyChange={setBusy} />
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
