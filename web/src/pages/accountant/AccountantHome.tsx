import type { ApiClient } from "../../api/client";
import { PortfolioPage } from "../PortfolioPage";

export function AccountantHome({ apiClient }: { apiClient: ApiClient }) {
  return <PortfolioPage apiClient={apiClient} audience="accountant" />;
}
