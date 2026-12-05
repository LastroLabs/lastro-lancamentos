import { Link } from "@tanstack/react-router";
import type { components } from "../../../api/schema";
import { Icon } from "../../../components/Icon";
import { copy } from "../../../copy";

type Client = components["schemas"]["ClientDetailResponse"];

export interface ClientHeaderProps {
  client: Client | null;
  clientId: string;
  back: "/chefe" | "/contador";
  reviewPeriod: string | null;
}

/** Existing client heading and review link, separated for the final-wave sections. */
export function ClientHeader({ client, clientId, back, reviewPeriod }: ClientHeaderProps) {
  return (
    <div className="ph">
      <div>
        <Link className="crumb" to={back}>
          <Icon name="chevL" size={14} />
          {copy.accountant.backToPortfolio}
        </Link>
        <h1>{client?.name ?? copy.accountant.clientDetails}</h1>
        {client && <p className="page-lede">{client.cnpj}</p>}
      </div>
      {client && reviewPeriod && (
        <Link
          className="button button-primary"
          to="/contador/clientes/$clientId/revisao/$period"
          params={{ clientId, period: reviewPeriod }}
        >
          {copy.accountant.reviewMonth}
        </Link>
      )}
    </div>
  );
}
