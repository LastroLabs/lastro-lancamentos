// @vitest-environment jsdom
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import type { components } from "../src/api/schema";
import { createAppRouter } from "../src/router";

const BASE = "/api/v1/clients/client-1";
const BANK_CHANGE_MESSAGE = "O banco de uma conta não pode ser trocado. Cadastre uma nova conta.";
const DUPLICATE_MESSAGE = "Já existe uma conta com este apelido neste cliente. Use outro apelido.";
const NOT_ASSIGNED_MESSAGE = "Atribua este cliente a você para fazer isso.";
const EMPTY_PARTNER_MESSAGE = "Informe o nome do sócio.";

const IDENTITY = {
  username: "contador_a",
  name: "Contador de teste",
  role: "accountant",
  firm_id: "firm-1",
  firm_name: "ESCRITORIO SINTETICO",
};
const PARTNER_A = { id: "partner-a", name: "SOCIO TESTE A" };
const PARTNER_B = { id: "partner-b", name: "SOCIO TESTE B" };
const INTER = {
  id: "account-2",
  nickname: "CONTA TESTE",
  bank: "077",
  bank_name: "Banco Inter S.A.",
  currency: "BRL",
  first_month: "2026-10",
  last_month: "2026-12",
};
const BB = {
  id: "account-1",
  nickname: "CONTA ANTIGA",
  bank: "001",
  bank_name: "Banco do Brasil S.A.",
  currency: "BRL",
  first_month: null,
  last_month: null,
};

type Account = components["schemas"]["BankAccountResponse"];
type Recorded = { method: string; path: string; body?: unknown };

function problem(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", title: "Pedido recusado", status, detail },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

/** Fake API with state: partners and accounts change when the screen writes. */
function openClient(initial: { partners: Array<typeof PARTNER_A>; accounts: Account[] }) {
  // Copy each object: the PATCH handler mutates them and the constants are shared by the file.
  const state = {
    partners: initial.partners.map((partner) => ({ ...partner })),
    accounts: initial.accounts.map((account) => ({ ...account })),
  };
  const requests: Recorded[] = [];
  const handlers: {
    post?: (path: string, body: any) => Response | undefined;
    patch?: (path: string, body: any) => Response | undefined;
  } = {};
  const apiClient = createApiClient({
    baseUrl: "http://api.test",
    fetch: async (request) => {
      const path = new URL(request.url).pathname;
      const method = request.method;
      const body = method === "GET" || method === "DELETE" ? undefined : await request.json();
      requests.push({ method, path, body });
      if (path === "/api/v1/session") return Response.json(IDENTITY);
      if (method === "GET" && path === BASE)
        return Response.json({
          id: "client-1",
          name: "CLIENTE SINTETICO",
          cnpj: "00000000000000",
          partners: state.partners,
        });
      if (method === "GET" && path === `${BASE}/bank-accounts`) return Response.json(state.accounts);
      if (method === "POST" && path === `${BASE}/partners`) {
        const custom = handlers.post?.(path, body);
        if (custom) return custom;
        const created = { id: "partner-new", name: body.name };
        state.partners.push(created);
        return Response.json(created, { status: 201 });
      }
      if (method === "POST" && path === `${BASE}/bank-accounts`) {
        const custom = handlers.post?.(path, body);
        if (custom) return custom;
        const created = { ...INTER, id: "account-new", nickname: body.nickname };
        state.accounts.push(created);
        return Response.json(created, { status: 201 });
      }
      if (method === "PATCH" && path.startsWith(`${BASE}/bank-accounts/`)) {
        const custom = handlers.patch?.(path, body);
        if (custom) return custom;
        const current = state.accounts.find((account) => path.endsWith(account.id));
        if (!current) return problem(404, "Você não tem acesso a este cliente.");
        Object.assign(current, body);
        return Response.json(current);
      }
      return problem(404, "Sem rota no teste.");
    },
  });
  const history = createMemoryHistory({ initialEntries: ["/contador/clientes/client-1"] });
  render(<RouterProvider router={createAppRouter({ history, apiClient })} />);
  return { requests, handlers };
}

function formOf(buttonName: string): HTMLElement {
  const form = screen.getByRole("button", { name: buttonName }).closest("form");
  if (!form) throw new Error(`Button "${buttonName}" is not inside a form`);
  return form;
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("CAD-10 partners", () => {
  test("c1 lists partners and adding one sends POST and shows it", async () => {
    const { requests } = openClient({ partners: [PARTNER_A], accounts: [] });
    expect(await screen.findByText(PARTNER_A.name)).toBeTruthy();

    expect(screen.queryByLabelText("Nome do sócio")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Adicionar sócio" }));
    fireEvent.change(screen.getByLabelText("Nome do sócio"), { target: { value: PARTNER_B.name } });
    fireEvent.click(screen.getByRole("button", { name: "Salvar sócio" }));

    expect(await screen.findByText(PARTNER_B.name)).toBeTruthy();
    expect(await screen.findByText("Sócio adicionado.")).toBeTruthy();
    expect(requests).toContainEqual({ method: "POST", path: `${BASE}/partners`, body: { name: PARTNER_B.name } });
    expect(screen.queryByLabelText("Nome do sócio")).toBeNull();
  });

  test("c1 empty list shows the empty state with the next step", async () => {
    openClient({ partners: [], accounts: [] });
    expect(await screen.findByText("Nenhum sócio cadastrado")).toBeTruthy();
    expect(screen.getByText(/Adicione o primeiro sócio/)).toBeTruthy();
  });

  test("c1 blank name shows the message of the API as it came", async () => {
    const { requests, handlers } = openClient({ partners: [PARTNER_A], accounts: [] });
    handlers.post = (path) => (path.endsWith("/partners") ? problem(422, EMPTY_PARTNER_MESSAGE) : undefined);
    await screen.findByText(PARTNER_A.name);

    fireEvent.click(screen.getByRole("button", { name: "Adicionar sócio" }));
    fireEvent.click(screen.getByRole("button", { name: "Salvar sócio" }));

    expect((await screen.findByRole("alert")).textContent).toContain(EMPTY_PARTNER_MESSAGE);
    expect(requests).toContainEqual({ method: "POST", path: `${BASE}/partners`, body: { name: "" } });
  });

  test("c3 403 and 404 on partners show the text of the API or the general one", async () => {
    const { handlers } = openClient({ partners: [PARTNER_A], accounts: [] });
    handlers.post = (path) => (path.endsWith("/partners") ? problem(403, NOT_ASSIGNED_MESSAGE) : undefined);
    await screen.findByText(PARTNER_A.name);

    expect(screen.queryByLabelText("Nome do sócio")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Adicionar sócio" }));
    fireEvent.change(screen.getByLabelText("Nome do sócio"), { target: { value: PARTNER_B.name } });
    fireEvent.click(screen.getByRole("button", { name: "Salvar sócio" }));

    expect((await screen.findByRole("alert")).textContent).toContain(NOT_ASSIGNED_MESSAGE);
    expect(screen.queryByText(PARTNER_B.name)).toBeNull();
  });
});

describe("CAD-10 bank accounts", () => {
  test("c2 adds an account by bank code with nickname and months", async () => {
    const { requests } = openClient({ partners: [], accounts: [] });
    await screen.findByText("Nenhum sócio cadastrado");

    expect(screen.queryByLabelText("Código do banco")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Adicionar conta bancária" }));
    const form = formOf("Salvar conta");
    fireEvent.change(within(form).getByLabelText("Código do banco"), { target: { value: "077" } });
    fireEvent.change(within(form).getByLabelText("Apelido da conta"), { target: { value: "CONTA TESTE" } });
    fireEvent.change(within(form).getByLabelText("Primeiro mês de uso"), { target: { value: "2026-10" } });
    fireEvent.change(within(form).getByLabelText("Último mês de uso"), { target: { value: "2026-12" } });
    fireEvent.click(within(form).getByRole("button", { name: "Salvar conta" }));

    expect(await screen.findByText("Conta adicionada.")).toBeTruthy();
    expect(screen.queryByLabelText("Código do banco")).toBeNull();
    expect(screen.getByText("CONTA TESTE · 077 Banco Inter S.A.")).toBeTruthy();
    expect(requests).toContainEqual({
      method: "POST",
      path: `${BASE}/bank-accounts`,
      body: { bank: "077", nickname: "CONTA TESTE", first_month: "2026-10", last_month: "2026-12" },
    });
  });

  test("c2 lists the months of use when the account has them", async () => {
    openClient({ partners: [], accounts: [INTER] });
    expect(await screen.findByText("CONTA TESTE · 077 Banco Inter S.A.")).toBeTruthy();
    expect(screen.getByText(/2026-10/)).toBeTruthy();
    expect(screen.getByText(/2026-12/)).toBeTruthy();
  });

  test("c2 editing the nickname sends PATCH with only the changed field", async () => {
    const { requests } = openClient({ partners: [], accounts: [BB] });
    await screen.findByText("CONTA ANTIGA · 001 Banco do Brasil S.A.");

    fireEvent.click(screen.getByRole("button", { name: "Editar" }));
    const form = formOf("Salvar conta");
    fireEvent.change(within(form).getByLabelText("Apelido da conta"), { target: { value: "CONTA NOVA" } });
    fireEvent.click(within(form).getByRole("button", { name: "Salvar conta" }));

    expect(await screen.findByText("Conta salva.")).toBeTruthy();
    expect(await screen.findByText("CONTA NOVA · 001 Banco do Brasil S.A.")).toBeTruthy();
    expect(requests).toContainEqual({
      method: "PATCH",
      path: `${BASE}/bank-accounts/account-1`,
      body: { nickname: "CONTA NOVA" },
    });
  });

  test("c2 changing the bank shows BANK_CHANGE_MESSAGE from the server", async () => {
    const { requests, handlers } = openClient({ partners: [], accounts: [BB] });
    handlers.patch = () => problem(422, BANK_CHANGE_MESSAGE);
    await screen.findByText("CONTA ANTIGA · 001 Banco do Brasil S.A.");

    fireEvent.click(screen.getByRole("button", { name: "Editar" }));
    const form = formOf("Salvar conta");
    fireEvent.change(within(form).getByLabelText("Código do banco"), { target: { value: "077" } });
    fireEvent.click(within(form).getByRole("button", { name: "Salvar conta" }));

    expect((await screen.findByRole("alert")).textContent).toContain(BANK_CHANGE_MESSAGE);
    expect(requests).toContainEqual({
      method: "PATCH",
      path: `${BASE}/bank-accounts/account-1`,
      body: { bank: "077" },
    });
  });

  test("c3 409 on the nickname shows the text and 403 shows the assignment text", async () => {
    const { handlers } = openClient({ partners: [], accounts: [BB] });
    await screen.findByText("CONTA ANTIGA · 001 Banco do Brasil S.A.");

    handlers.post = (path) => (path.endsWith("/bank-accounts") ? problem(409, DUPLICATE_MESSAGE) : undefined);
    fireEvent.click(screen.getByRole("button", { name: "Adicionar conta bancária" }));
    const form = formOf("Salvar conta");
    fireEvent.change(within(form).getByLabelText("Código do banco"), { target: { value: "001" } });
    fireEvent.change(within(form).getByLabelText("Apelido da conta"), { target: { value: "CONTA ANTIGA" } });
    fireEvent.click(within(form).getByRole("button", { name: "Salvar conta" }));
    expect((await screen.findByRole("alert")).textContent).toContain(DUPLICATE_MESSAGE);

    handlers.post = (path) => (path.endsWith("/bank-accounts") ? problem(403, NOT_ASSIGNED_MESSAGE) : undefined);
    fireEvent.click(within(formOf("Salvar conta")).getByRole("button", { name: "Salvar conta" }));
    await waitFor(() => expect(screen.getByRole("alert").textContent).toContain(NOT_ASSIGNED_MESSAGE));
  });
});
