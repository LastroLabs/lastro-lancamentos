import { createRootRoute, createRoute, createRouter, Outlet, type RouterHistory } from "@tanstack/react-router";
import { type ApiClient, createApiClient } from "./api/client";
import { AccountantHome } from "./pages/accountant/AccountantHome";
import { ClientDetails } from "./pages/accountant/ClientDetails";
import { ExportPage } from "./pages/accountant/ExportPage";
import { ReviewPage } from "./pages/accountant/ReviewPage";
import { ClientUpload } from "./pages/client/ClientUpload";
import { Home } from "./pages/Home";
import { Invitation } from "./pages/Invitation";
import { ManagerHome } from "./pages/manager/ManagerHome";
import { Team } from "./pages/manager/Team";
import { NotFound } from "./pages/NotFound";
import { SignIn } from "./pages/SignIn";

export interface AppRouterOptions {
  history?: RouterHistory;
  apiClient?: ApiClient;
  now?: Date;
}

export function createAppRouter({ history, apiClient, now = new Date() }: AppRouterOptions = {}) {
  const client = apiClient ?? createApiClient();
  const rootRoute = createRootRoute({ component: Outlet, notFoundComponent: NotFound });
  const route = (path: string, component: () => React.JSX.Element) =>
    createRoute({ getParentRoute: () => rootRoute, path, component });

  const clientRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: "/contador/clientes/$clientId",
    component: () => <ClientDetails apiClient={client} clientId={clientRoute.useParams().clientId} now={now} />,
  });
  const reviewRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: "/contador/clientes/$clientId/revisao/$period",
    component: () => (
      <ReviewPage
        apiClient={client}
        clientId={reviewRoute.useParams().clientId}
        period={reviewRoute.useParams().period}
      />
    ),
  });
  const exportRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: "/contador/clientes/$clientId/exportacao/$period",
    component: () => (
      <ExportPage
        apiClient={client}
        clientId={exportRoute.useParams().clientId}
        period={exportRoute.useParams().period}
      />
    ),
  });
  const uploadRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: "/enviar/$token",
    component: () => <ClientUpload apiClient={client} code={uploadRoute.useParams().token} />,
  });
  const inviteRoute = createRoute({
    getParentRoute: () => rootRoute,
    path: "/convite/$token",
    component: () => <Invitation apiClient={client} code={inviteRoute.useParams().token} />,
  });
  const routeTree = rootRoute.addChildren([
    route("/", () => <Home apiClient={client} />),
    route("/entrar", () => <SignIn apiClient={client} />),
    inviteRoute,
    route("/chefe", () => <ManagerHome apiClient={client} now={now} />),
    route("/chefe/equipe", () => <Team apiClient={client} />),
    route("/contador", () => <AccountantHome apiClient={client} now={now} />),
    clientRoute,
    reviewRoute,
    exportRoute,
    uploadRoute,
  ]);
  return createRouter({ routeTree, ...(history ? { history } : {}) });
}
