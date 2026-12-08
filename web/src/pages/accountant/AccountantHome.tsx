import type { ApiClient } from "../../api/client";
import { PortfolioPage } from "../PortfolioPage";

export function AccountantHome({ apiClient, now }: { apiClient: ApiClient; now?: Date }) {
  return <PortfolioPage apiClient={apiClient} audience="accountant" now={now} />;
}
