// @vitest-environment jsdom
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

const CLIENT = { id: "client-1", name: "CLIENTE SINTETICO 1", cnpj: "00000000000000", responsible: null };
const DETAIL = { id: CLIENT.id, name: CLIENT.name, cnpj: CLIENT.cnpj, partners: [] };
const ACCOUNTS = [
  {
    id: "account-1",
    nickname: "Conta movimento",
    bank: "001",
    bank_name: "Banco do Brasil S.A.",
    currency: "BRL",
    first_month: null,
    last_month: null,
  },
  {
    id: "account-2",
    nickname: "Conta reserva",
    bank: "077",
    bank_name: "Banco Inter S.A.",
    currency: "BRL",
    first_month: null,
    last_month: null,
  },
];
const IDENTITY = {
  username: "contador_a",
  name: "Contador de teste",
  role: "accountant",
  firm_id: "firm-1",
  firm_name: "ESCRITORIO SINTETICO",
};

type FakeFetch = (request: Request) => Promise<Response>;

function open(path: string, fakeFetch: FakeFetch) {
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch: fakeFetch });
  const history = createMemoryHistory({ initialEntries: [path] });
  const router = createAppRouter({ history, apiClient });
  render(<RouterProvider router={router} />);
  return router;
}

function problem(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", title: "Pedido recusado", status, detail },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("WEB-02 accountant flow", () => {
  test("c2 correct login opens the accountant portfolio with the API client", async () => {
    const requests: Array<{ path: string; method: string; body?: unknown }> = [];
    const router = open("/entrar", async (request) => {
      const path = new URL(request.url).pathname;
      requests.push({
        path,
        method: request.method,
        ...(request.method === "POST" ? { body: await request.json() } : {}),
      });
      if (path === "/api/v1/session" && request.method === "POST") return Response.json(IDENTITY);
      if (path === "/api/v1/clients") return Response.json([CLIENT]);
      throw new Error(`Unexpected request: ${request.method} ${path}`);
    });
    fireEvent.change(await screen.findByLabelText("Usuário"), { target: { value: "contador_a" } });
    fireEvent.change(screen.getByLabelText("Senha"), { target: { value: "senha-sintetica" } });
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    expect(await screen.findByText(CLIENT.name)).toBeTruthy();
    expect(router.state.location.pathname).toBe("/contador");
    expect(requests).toContainEqual({
      path: "/api/v1/session",
      method: "POST",
      body: { username: "contador_a", password: "senha-sintetica" },
    });
    expect(requests.some((request) => request.path === "/api/v1/clients")).toBe(true);
  });

  test("c2 rejected login stays on the form and shows the API detail", async () => {
    const router = open("/entrar", async () => problem(401, "Usuário ou senha incorretos."));
    fireEvent.change(await screen.findByLabelText("Usuário"), { target: { value: "contador_a" } });
    fireEvent.change(screen.getByLabelText("Senha"), { target: { value: "errada" } });
    fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
    expect(await screen.findByRole("alert")).toHaveProperty("textContent", "Usuário ou senha incorretos.");
    expect(router.state.location.pathname).toBe("/entrar");
  });

  test("c3 signing out calls DELETE and returns to sign in", async () => {
    const requests: string[] = [];
    const router = open("/contador", async (request) => {
      const path = new URL(request.url).pathname;
      requests.push(`${request.method} ${path}`);
      if (request.method === "GET" && path === "/api/v1/clients") return Response.json([CLIENT]);
      if (request.method === "DELETE" && path === "/api/v1/session") return new Response(null, { status: 204 });
      throw new Error(`Unexpected request: ${request.method} ${path}`);
    });
    await screen.findByText(CLIENT.name);
    fireEvent.click(screen.getByRole("button", { name: "Sair" }));
    await screen.findByRole("heading", { name: "Entrar" });
    expect(requests).toContain("DELETE /api/v1/session");
    expect(router.state.location.pathname).toBe("/entrar");
  });

  test("c3 expired session redirects with the API reason", async () => {
    const router = open("/contador", async () => problem(401, "Sua sessão terminou. Entre de novo."));
    expect(await screen.findByText("Sua sessão terminou. Entre de novo.")).toBeTruthy();
    expect(router.state.location.pathname).toBe("/entrar");
  });

  test("c4 client page renders both bank accounts from the API", async () => {
    const requests: string[] = [];
    open("/contador/clientes/client-1", async (request) => {
      const path = new URL(request.url).pathname;
      requests.push(path);
      if (path === "/api/v1/clients/client-1") return Response.json(DETAIL);
      if (path === "/api/v1/clients/client-1/bank-accounts") return Response.json(ACCOUNTS);
      throw new Error(`Unexpected request: ${path}`);
    });
    expect(await screen.findByText("Conta movimento · 001 Banco do Brasil S.A.")).toBeTruthy();
    expect(screen.getByText("Conta reserva · 077 Banco Inter S.A.")).toBeTruthy();
    expect(requests).toContain("/api/v1/clients/client-1");
    expect(requests).toContain("/api/v1/clients/client-1/bank-accounts");
  });
});
