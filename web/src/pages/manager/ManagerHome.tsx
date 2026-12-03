import type { ApiClient } from "../../api/client";
import { PortfolioPage } from "../PortfolioPage";

export function ManagerHome({ apiClient }: { apiClient: ApiClient }) {
  return <PortfolioPage apiClient={apiClient} audience="manager" />;
}
