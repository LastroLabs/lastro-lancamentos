import { Link } from "@tanstack/react-router";
import { copy } from "../copy";

/** Abas do chefe: todos os clientes do escritório e os atribuídos a ele (na área do contador). */
export function ManagerTabs() {
  return (
    <nav className="tabs" aria-label={copy.manager.tabsLabel}>
      <Link className="tab" to="/chefe" activeOptions={{ exact: true }} activeProps={{ "aria-current": "page" }}>
        {copy.manager.officeTab}
      </Link>
      <Link className="tab" to="/contador" activeOptions={{ exact: true }} activeProps={{ "aria-current": "page" }}>
        {copy.manager.ownTab}
      </Link>
    </nav>
  );
}
