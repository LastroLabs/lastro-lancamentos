import { Link } from "@tanstack/react-router";
import { copy } from "../copy";

/** Manager menu in the top bar: every client of the firm, the ones assigned to the manager (accountant area) and the team. */
export function ManagerTabs() {
  return (
    <nav className="topnav" aria-label={copy.manager.tabsLabel}>
      <Link
        className="topnav-link"
        to="/chefe"
        activeOptions={{ exact: true }}
        activeProps={{ "aria-current": "page" }}
      >
        {copy.manager.officeTab}
      </Link>
      <Link
        className="topnav-link"
        to="/contador"
        activeOptions={{ exact: true }}
        activeProps={{ "aria-current": "page" }}
      >
        {copy.manager.ownTab}
      </Link>
      <Link
        className="topnav-link"
        to="/chefe/equipe"
        activeOptions={{ exact: true }}
        activeProps={{ "aria-current": "page" }}
      >
        {copy.manager.teamTab}
      </Link>
    </nav>
  );
}
