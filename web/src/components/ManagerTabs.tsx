import { Link } from "@tanstack/react-router";
import { copy } from "../copy";

/** Manager tabs: every client of the firm, the ones assigned to the manager (accountant area) and the team. */
export function ManagerTabs() {
  return (
    <nav className="tabs" aria-label={copy.manager.tabsLabel}>
      <Link className="tab" to="/chefe" activeOptions={{ exact: true }} activeProps={{ "aria-current": "page" }}>
        {copy.manager.officeTab}
      </Link>
      <Link className="tab" to="/contador" activeOptions={{ exact: true }} activeProps={{ "aria-current": "page" }}>
        {copy.manager.ownTab}
      </Link>
      <Link className="tab" to="/chefe/equipe" activeOptions={{ exact: true }} activeProps={{ "aria-current": "page" }}>
        {copy.manager.teamTab}
      </Link>
    </nav>
  );
}
