// @vitest-environment jsdom
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

const BASE = "/api/v1/clients/client-1";
const CNPJ = "11222333000100";
const EMPTY_NAME_MESSAGE = "Informe o nome do cliente.";
const MANAGER_ONLY_MESSAGE = "Só o chefe do escritório pode fazer isso.";

type Recorded = { method: string; path: string; body?: unknown };

function identity(role: "manager" | "accountant") {
  return {
    username: role === "manager" ? "chefe_a" : "contador_a",
    name: "Pessoa de teste",
    role,
    firm_id: "firm-1",
    firm_name: "ESCRITORIO SINTETICO",
  };
}

function problem(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", title: "Pedido recusado", status, detail },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

function open(role: "manager" | "accountant", on: (request: Recorded) => Response | undefined = () => undefined) {
  const requests: Recorded[] = [];
  let name = "CLIENTE SINTETICO";
  const apiClient = createApiClient({
    baseUrl: "http://api.test",
    fetch: async (request) => {
      const path = new URL(request.url).pathname;
      const method = request.method;
      const body = method === "GET" || method === "DELETE" ? undefined : await request.json().catch(() => undefined);
      const recorded = { method, path, body };
      requests.push(recorded);
      const custom = on(recorded);
      if (custom) return custom;
      if (path === "/api/v1/session") return Response.json(identity(role));
      if (path === BASE && method === "GET") return Response.json({ id: "client-1", name, cnpj: CNPJ, partners: [] });
      if (path === BASE && method === "PATCH") {
        name = (body as { name: string }).name;
        return Response.json({ id: "client-1", name, cnpj: CNPJ, partners: [] });
      }
      if (path === `${BASE}/bank-accounts`) return Response.json([]);
      if (path === `${BASE}/deactivate` && method === "POST") return new Response(null, { status: 204 });
      if (path === "/api/v1/clients") return Response.json([]);
      return problem(404, "Sem rota no teste.");
    },
  });
  const history = createMemoryHistory({ initialEntries: ["/contador/clientes/client-1"] });
  const router = createAppRouter({ history, apiClient });
  render(<RouterProvider router={router} />);
  return { requests, router };
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("CAD-10 client header", () => {
  test("c6 shows the CNPJ with the mask inside the header", async () => {
    open("accountant");
    expect(await screen.findByText("11.222.333/0001-00")).toBeTruthy();
    expect(screen.queryByText(CNPJ)).toBeNull();
  });

  test("extra nome: editing the name sends PATCH and updates the title", async () => {
    const { requests } = open("accountant");
    await screen.findByRole("heading", { name: "CLIENTE SINTETICO" });

    fireEvent.click(screen.getByRole("button", { name: "Editar nome" }));
    const form = screen.getByRole("button", { name: "Salvar nome" }).closest("form") as HTMLElement;
    fireEvent.change(within(form).getByRole("textbox"), { target: { value: "NOVO NOME" } });
    fireEvent.click(within(form).getByRole("button", { name: "Salvar nome" }));

    expect(await screen.findByText("Nome salvo.")).toBeTruthy();
    expect(await screen.findByRole("heading", { name: "NOVO NOME" })).toBeTruthy();
    expect(requests).toContainEqual({ method: "PATCH", path: BASE, body: { name: "NOVO NOME" } });
  });

  test("extra nome: the empty name shows the message of the API", async () => {
    open("accountant", (request) =>
      request.method === "PATCH" ? problem(422, EMPTY_NAME_MESSAGE) : undefined,
    );
    await screen.findByRole("heading", { name: "CLIENTE SINTETICO" });

    fireEvent.click(screen.getByRole("button", { name: "Editar nome" }));
    const form = screen.getByRole("button", { name: "Salvar nome" }).closest("form") as HTMLElement;
    fireEvent.change(within(form).getByRole("textbox"), { target: { value: "" } });
    fireEvent.click(within(form).getByRole("button", { name: "Salvar nome" }));

    expect((await screen.findByRole("alert")).textContent).toContain(EMPTY_NAME_MESSAGE);
  });

  test("extra inativar: the manager confirms in the dialog and goes back to the portfolio", async () => {
    const { requests, router } = open("manager");
    await screen.findByRole("heading", { name: "CLIENTE SINTETICO" });

    fireEvent.click(await screen.findByRole("button", { name: "Inativar cliente" }));
    expect(await screen.findByText("Inativar este cliente?")).toBeTruthy();
    expect(screen.getByText(/Ele sai da carteira/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Inativar" }));

    await waitFor(() => expect(router.state.location.pathname).toBe("/chefe"));
    expect(requests).toContainEqual({ method: "POST", path: `${BASE}/deactivate`, body: undefined });
  });

  test("extra inativar: cancelling keeps the client and sends nothing", async () => {
    const { requests, router } = open("manager");
    fireEvent.click(await screen.findByRole("button", { name: "Inativar cliente" }));
    fireEvent.click(await screen.findByRole("button", { name: "Manter cliente" }));

    expect(requests.some((request) => request.path.endsWith("/deactivate"))).toBe(false);
    expect(router.state.location.pathname).toBe("/contador/clientes/client-1");
  });

  test("extra inativar: 403 shows the text of the API in the dialog", async () => {
    const { router } = open("manager", (request) =>
      request.path.endsWith("/deactivate") ? problem(403, MANAGER_ONLY_MESSAGE) : undefined,
    );
    fireEvent.click(await screen.findByRole("button", { name: "Inativar cliente" }));
    fireEvent.click(await screen.findByRole("button", { name: "Inativar" }));

    expect(await screen.findByText(MANAGER_ONLY_MESSAGE)).toBeTruthy();
    expect(router.state.location.pathname).toBe("/contador/clientes/client-1");
  });

  test("extra inativar: the accountant does not see the button", async () => {
    open("accountant");
    await screen.findByRole("heading", { name: "CLIENTE SINTETICO" });
    expect(screen.queryByRole("button", { name: "Inativar cliente" })).toBeNull();
  });
});
