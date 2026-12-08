// @vitest-environment jsdom
/**
 * WEB-02, PR #133 review: the manager's own clients, the way back from a client page and the
 * review row (calendar date and state). Fake API and synthetic data only.
 */
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import { ReviewBoard, type ReviewItemView } from "../src/components/ReviewBoard";
import { createAppRouter } from "../src/router";

const MANAGER = {
  username: "chefe_1",
  name: "Chefe de teste",
  role: "manager",
  firm_id: "firm-1",
  firm_name: "ESCRITORIO SINTETICO",
};
const ACCOUNTANT = { ...MANAGER, username: "contador_a", name: "Contador de teste", role: "accountant" };
const OWN = {
  id: "client-1",
  name: "CLIENTE SINTETICO 1",
  cnpj: "00000000000000",
  responsible: { id: "member-1", name: MANAGER.name, username: MANAGER.username },
};
const OTHER = {
  id: "client-2",
  name: "CLIENTE SINTETICO 2",
  cnpj: "00000000000000",
  responsible: { id: "member-2", name: ACCOUNTANT.name, username: ACCOUNTANT.username },
};
const UNASSIGNED = { id: "client-3", name: "CLIENTE SINTETICO 3", cnpj: "00000000000000", responsible: null };
const OWN_EMPTY = "Nenhum cliente atribuído a você ainda. Os clientes que você atribuir a si mesmo aparecem aqui.";

function fakeApi(identity: object, clients: object[]) {
  return async (request: Request) => {
    const path = new URL(request.url).pathname;
    if (request.method === "GET" && path === "/api/v1/session") return Response.json(identity);
    if (request.method === "GET" && path === "/api/v1/clients") return Response.json(clients);
    if (request.method === "GET" && path === "/api/v1/clients/client-1") {
      return Response.json({ id: OWN.id, name: OWN.name, cnpj: OWN.cnpj, partners: [] });
    }
    if (request.method === "GET" && path === "/api/v1/clients/client-1/bank-accounts") return Response.json([]);
    throw new Error(`Unexpected request: ${request.method} ${path}`);
  };
}

function open(path: string, identity: object, clients: object[] = [OWN, OTHER, UNASSIGNED]) {
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch: fakeApi(identity, clients) });
  const router = createAppRouter({ history: createMemoryHistory({ initialEntries: [path] }), apiClient });
  render(<RouterProvider router={router} />);
  return router;
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("manager's own clients", () => {
  test("office list has a tab to the manager's own clients, which shows only them", async () => {
    const router = open("/chefe", MANAGER);
    await screen.findByText(OTHER.name);
    expect(screen.getByRole("link", { name: "Clientes do escritório" }).getAttribute("aria-current")).toBe("page");
    fireEvent.click(screen.getByRole("link", { name: "Seus clientes" }));
    expect(await screen.findByText(OWN.name)).toBeTruthy();
    expect(router.state.location.pathname).toBe("/contador");
    expect(screen.queryByText(OTHER.name)).toBeNull();
    expect(screen.queryByText(UNASSIGNED.name)).toBeNull();
    expect(screen.getByRole("link", { name: "Seus clientes" }).getAttribute("aria-current")).toBe("page");
    fireEvent.click(screen.getByRole("link", { name: "Clientes do escritório" }));
    expect(await screen.findByText(OTHER.name)).toBeTruthy();
    expect(router.state.location.pathname).toBe("/chefe");
  });

  test("manager without own clients is told what the tab is for", async () => {
    open("/contador", MANAGER, [OTHER, UNASSIGNED]);
    expect(await screen.findByText(OWN_EMPTY)).toBeTruthy();
    expect(screen.queryByText(OTHER.name)).toBeNull();
  });

  test("accountant sees the whole portfolio from the API and no manager tabs", async () => {
    open("/contador", ACCOUNTANT, [OTHER]);
    expect(await screen.findByText(OTHER.name)).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Seus clientes" })).toBeNull();
    expect(screen.queryByRole("link", { name: "Clientes do escritório" })).toBeNull();
  });
});

describe("back from the client page", () => {
  test("client opened from the office list goes back to /chefe", async () => {
    const router = open("/chefe", MANAGER);
    fireEvent.click(await screen.findByRole("link", { name: OWN.name }));
    fireEvent.click(await screen.findByRole("link", { name: "Voltar à carteira" }));
    expect(await screen.findByText("Área do chefe")).toBeTruthy();
    expect(router.state.location.pathname).toBe("/chefe");
  });

  test("client opened from the manager's own tab goes back to that tab", async () => {
    const router = open("/contador", MANAGER);
    fireEvent.click(await screen.findByRole("link", { name: OWN.name }));
    fireEvent.click(await screen.findByRole("link", { name: "Voltar à carteira" }));
    await screen.findByText(OWN.name);
    expect(router.state.location.pathname).toBe("/contador");
  });

  test.each([
    ["manager", MANAGER, "/chefe"],
    ["accountant", ACCOUNTANT, "/contador"],
  ])("client opened by address: %s goes back to its own area", async (_role, identity, target) => {
    open("/contador/clientes/client-1", identity);
    const back = await screen.findByRole("link", { name: "Voltar à carteira" });
    await vi.waitFor(() => expect(back.getAttribute("href")).toBe(target));
  });
});

describe("review row", () => {
  const item = (state: string, postedOn: string): ReviewItemView => ({
    transactionId: `transaction-${state}`,
    postedOn,
    amountCents: -61163,
    description: `MOVIMENTACAO SINTETICA ${state}`,
    bankAccountNickname: "Conta movimento",
    accountCode: "4102",
    accountName: "Aluguel",
    source: "regra",
    confidence: "alta",
    state,
  });

  test("shows the calendar date in pt-BR, without shifting the day, and the state", () => {
    const noop = vi.fn();
    const { container } = render(
      <ReviewBoard
        statements={[]}
        groups={{
          ready: [item("a_revisar", "2026-10-01"), item("aceita", "2026-10-31"), item("trocada", "2026-11-01")],
          client_confirmed: [],
          pending: [item("pendente", "2026-12-31")],
        }}
        selectedIds={new Set<string>()}
        onToggle={noop}
        sourceFilter="todas"
        onAccept={noop}
        onChange={noop}
        onPending={noop}
        reviewedCount={3}
        totalCount={4}
        notices={[]}
      />,
    );
    const text = container.textContent ?? "";
    for (const day of ["01/10/2026", "31/10/2026", "01/11/2026", "31/12/2026"]) expect(text).toContain(day);
    expect(text).not.toContain("2026-10-01");
    for (const state of ["A revisar", "Aceita", "Trocada", "Pendente"]) {
      expect(screen.getByText(state)).toBeTruthy();
    }
  });
});
