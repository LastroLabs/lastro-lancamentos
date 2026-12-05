import type { ApiClient } from "../../api/client";
import { AppShell } from "../../components/AppShell";
import { copy } from "../../copy";

export interface ExportPageProps {
  apiClient: ApiClient;
  clientId: string;
  period: string;
}

/** Export route placeholder; WEB-08 will connect the readiness and download flow. */
export function ExportPage(_props: ExportPageProps) {
  return (
    <AppShell>
      <div className="ph">
        <h1>{copy.export.title}</h1>
      </div>
    </AppShell>
  );
}
