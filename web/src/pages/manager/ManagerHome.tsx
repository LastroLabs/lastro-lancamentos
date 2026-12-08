import type { ApiClient } from "../../api/client";
import { PortfolioPage } from "../PortfolioPage";

export function ManagerHome({ apiClient, now }: { apiClient: ApiClient; now?: Date }) {
  return <PortfolioPage apiClient={apiClient} audience="manager" now={now} />;
}
