// @vitest-environment jsdom
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

const CLIENT_ID = "client-1";
const STATEMENT_ID = "statement-1";
const ROUTE = `/contador/clientes/${CLIENT_ID}/revisao/2026-10`;
const REVIEW_PATH = `/api/v1/clients/${CLIENT_ID}/review`;
const ACCEPT_PATH = `${REVIEW_PATH}/accept`;
const CLASSIFY_PATH = `/api/v1/clients/${CLIENT_ID}/statements/${STATEMENT_ID}/classify`;
const RENT_ID = "transaction-1";
const OTHER_ID = "transaction-2";
const NOTICE = "Falta indicar a conta de imposto deste cliente: 7 movimentações seguiram para as outras camadas.";

type FakeFetch = (request: Request) => Promise<Response>;
type Call = { method: string; path: string; query: string; body?: unknown };

function item(index: number, source: string, accountCode: string | null) {
  return {
    transaction_id: `transaction-${index}`,
    posted_on: "2026-10-01",
    amount_cents: index === 1 ? -48626 : -61163,
    description: index === 1 ? "PAGTO ALUGUEL" : `MOVIMENTACAO SINTETICA ${index}`,
    bank_account_nickname: "Conta movimento",
    account_code: accountCode,
    account_name: accountCode ? "Despesas bancárias" : null,
    source,
    confidence: accountCode ? "alta" : "baixa",
    state: "a_revisar",
  };
}

function board(withAiReady = false, reviewedCount = 0) {
  const ready = Array.from({ length: 13 }, (_, index) => item(index + 1, "regra", "4101"));
  if (withAiReady) ready.push(item(31, "ia", "4102"));
  const pending = Array.from({ length: 17 }, (_, index) => item(index + 14, "nenhuma", null));
  return {
    period: "10/2026",
    statements: [
      {
        statement_id: STATEMENT_ID,
        bank_account_nickname: "Conta movimento",
        origin: "link",
        received_at: "2026-12-01T09:00:00Z",
        transaction_count: 30,
        closing_balance_cents: -1000033,
        classification: "concluida",
        ai_enabled: true,
      },
    ],
    groups: {
      ready: { count: ready.length, items: ready },
      client_confirmed: { count: 0, items: [] },
      pending: { count: 17, items: pending },
    },
    accounts: [
      { code: "4101", name: "Despesas bancárias" },
      { code: "4102", name: "Aluguel" },
    ],
    reviewed_count: reviewedCount,
    total_count: ready.length + pending.length,
    notices: [NOTICE],
  };
}

function problem(status: number, detail?: string) {
  return Response.json(
    { type: "about:blank", title: "Pedido recusado", status, ...(detail ? { detail } : {}) },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

function fakeApi(
  options: { board?: () => ReturnType<typeof board> | Response; post?: (request: Request) => Promise<Response> } = {},
) {
  const calls: Call[] = [];
  const fetch: FakeFetch = async (request) => {
    const url = new URL(request.url);
    const call: Call = { method: request.method, path: url.pathname, query: url.search };
    if (request.method === "POST")
      call.body = await request
        .clone()
        .json()
        .catch(() => undefined);
    calls.push(call);
    if (request.method === "GET" && url.pathname === REVIEW_PATH) {
      const response = options.board?.() ?? board();
      return response instanceof Response ? response : Response.json(response);
    }
    if (request.method === "POST" && options.post) return options.post(request);
    throw new Error(`Unexpected request ${request.method} ${url.pathname}`);
  };
  return { fetch, calls };
}

function open(path: string, fakeFetch: FakeFetch) {
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch: fakeFetch });
  const history = createMemoryHistory({ initialEntries: [path] });
  const router = createAppRouter({ history, apiClient, now: new Date("2026-11-01T12:00:00Z") });
  render(<RouterProvider router={router} />);
  return router;
}

function row(description: string): HTMLElement {
  const descriptionElement = screen.getByText(description);
  const listItem = descriptionElement.closest("li");
  if (!listItem) throw new Error(`No review row for ${description}`);
  return listItem;
}

afterEach(cleanup);

describe("c1 review board, statements, progress and notices", () => {
  test("c1 shows the three groups and bank balance only as reported by the bank", async () => {
    const api = fakeApi();
    open(ROUTE, api.fetch);
    expect(await screen.findByText("Prontas (13)")).toBeTruthy();
    expect(screen.getByText("Confirmadas pelo cliente (0)")).toBeTruthy();
    expect(screen.getByText("Pendentes (17)")).toBeTruthy();
    expect(screen.getByText("Revisadas 0 de 30")).toBeTruthy();
    expect(
      screen.getByText("Conta movimento: 30 movimentações · saldo final segundo o banco R$ -10.000,33"),
    ).toBeTruthy();
    expect(screen.getByText("IA ligada")).toBeTruthy();
    expect(screen.getByText(NOTICE)).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/saldo confere|extrato conferido/i);
    expect(api.calls.filter((call) => call.path === REVIEW_PATH)).toEqual([
      { method: "GET", path: REVIEW_PATH, query: "?period=10%2F2026" },
    ]);
  });

  test("c1 uses server group counts and selects only ready transactions", async () => {
    const api = fakeApi({
      board: () => {
        const value = board();
        value.groups.ready.count = 12;
        return value;
      },
    });
    open(ROUTE, api.fetch);
    expect(await screen.findByText("Prontas (12)")).toBeTruthy();
    expect(screen.getAllByRole("checkbox")).toHaveLength(13);
  });

  test("c1 client details opens the review of the chosen month", async () => {
    const api = fakeApi();
    const router = open(`/contador/clientes/${CLIENT_ID}`, async (request) => {
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/session") {
        return Response.json({
          username: "contador_a",
          name: "CONTADOR TESTE",
          role: "accountant",
          firm_id: "firm-1",
          firm_name: "ESC-1",
        });
      }
      if (path === `/api/v1/clients/${CLIENT_ID}`) {
        return Response.json({ id: CLIENT_ID, name: "CLIENTE SINTETICO 1", cnpj: "00000000000001", partners: [] });
      }
      if (path === `/api/v1/clients/${CLIENT_ID}/bank-accounts`) return Response.json([]);
      return api.fetch(request);
    });
    await screen.findByRole("heading", { name: "CLIENTE SINTETICO 1" });
    fireEvent.click(screen.getByRole("link", { name: "Revisar o mês" }));
    expect(await screen.findByText("Prontas (13)")).toBeTruthy();
    expect(router.state.location.pathname).toBe(ROUTE);
  });
});

describe("c2 accept only selected visible transactions in one request", () => {
  test("c2 filters selected ids, posts one batch and reloads the board", async () => {
    let reads = 0;
    const api = fakeApi({
      board: () => board(true, reads++ > 0 ? 13 : 0),
      post: async (request) => {
        expect(new URL(request.url).pathname).toBe(ACCEPT_PATH);
        return Response.json({ accepted: 13 });
      },
    });
    open(ROUTE, api.fetch);
    await screen.findByText("Prontas (14)");
    fireEvent.click(screen.getByRole("button", { name: "Selecionar visíveis" }));
    fireEvent.change(screen.getByLabelText("Filtrar por origem"), { target: { value: "regra" } });
    fireEvent.click(screen.getByRole("button", { name: "Aceitar selecionadas" }));
    expect(await screen.findByText("Revisadas 13 de 31")).toBeTruthy();
    const posts = api.calls.filter((call) => call.method === "POST");
    expect(posts).toHaveLength(1);
    expect(posts[0].path).toBe(ACCEPT_PATH);
    expect(posts[0].body).toEqual({
      transaction_ids: Array.from({ length: 13 }, (_, index) => `transaction-${index + 1}`),
    });
    expect(api.calls.filter((call) => call.path === REVIEW_PATH)).toHaveLength(2);
  });
});

describe("c3 change to analytic account and leave another transaction pending", () => {
  test("c3 posts both actions and reloads after each one", async () => {
    const api = fakeApi({ post: async () => Response.json(item(1, "regra", "4102")) });
    open(ROUTE, api.fetch);
    await screen.findByText("PAGTO ALUGUEL");
    fireEvent.click(within(row("PAGTO ALUGUEL")).getByRole("button", { name: "Trocar conta" }));
    const picker = screen.getByLabelText("Conta contábil") as HTMLSelectElement;
    expect(Array.from(picker.options, (option) => option.textContent)).toEqual([
      "Escolha uma conta analítica",
      "4101 Despesas bancárias",
      "4102 Aluguel",
    ]);
    fireEvent.change(picker, { target: { value: "4102" } });
    fireEvent.click(screen.getByRole("button", { name: "Confirmar troca" }));
    await waitFor(() => expect(api.calls.filter((call) => call.path === REVIEW_PATH)).toHaveLength(2));
    await waitFor(() =>
      expect(
        (within(row("MOVIMENTACAO SINTETICA 2")).getByRole("button", { name: "Deixar pendente" }) as HTMLButtonElement)
          .disabled,
      ).toBe(false),
    );
    fireEvent.click(within(row("MOVIMENTACAO SINTETICA 2")).getByRole("button", { name: "Deixar pendente" }));
    await waitFor(() => expect(api.calls.filter((call) => call.path === REVIEW_PATH)).toHaveLength(3));
    const posts = api.calls.filter((call) => call.method === "POST");
    expect(posts).toHaveLength(2);
    expect(posts[0]).toMatchObject({
      path: `/api/v1/clients/${CLIENT_ID}/transactions/${RENT_ID}/review`,
      body: { action: "trocar", account_code: "4102" },
    });
    expect(posts[1]).toMatchObject({
      path: `/api/v1/clients/${CLIENT_ID}/transactions/${OTHER_ID}/review`,
      body: { action: "pendente" },
    });
  });
});

describe("c4 classify a statement again", () => {
  test("c4 posts once, displays counts from the server and reloads", async () => {
    const api = fakeApi({ post: async () => Response.json({ regra: 14, historico: 0, ia: 16, nenhuma: 0 }) });
    open(ROUTE, api.fetch);
    await screen.findByText("Prontas (13)");
    fireEvent.click(screen.getByRole("button", { name: "Classificar de novo" }));
    expect(await screen.findByText("Classificação refeita: 16 pela IA, 0 sem sugestão.")).toBeTruthy();
    expect(api.calls.filter((call) => call.method === "POST")).toMatchObject([{ path: CLASSIFY_PATH }]);
    await waitFor(() => expect(api.calls.filter((call) => call.path === REVIEW_PATH)).toHaveLength(2));
  });
});

describe("c5 API and network errors in Portuguese", () => {
  test("c5 shows the server detail when a change is refused", async () => {
    const detail = "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente.";
    const api = fakeApi({ post: async () => problem(422, detail) });
    open(ROUTE, api.fetch);
    await screen.findByText("PAGTO ALUGUEL");
    fireEvent.click(within(row("PAGTO ALUGUEL")).getByRole("button", { name: "Trocar conta" }));
    fireEvent.change(screen.getByLabelText("Conta contábil"), { target: { value: "4102" } });
    fireEvent.click(screen.getByRole("button", { name: "Confirmar troca" }));
    expect(await screen.findByRole("alert")).toHaveProperty("textContent", detail);
  });

  test("c5 shows the access message on 403 without a board", async () => {
    open(ROUTE, fakeApi({ board: () => problem(403) }).fetch);
    expect(await screen.findByRole("alert")).toHaveProperty(
      "textContent",
      "Atribua este cliente a você para fazer isso.",
    );
    expect(screen.queryByText("Prontas (13)")).toBeNull();
  });

  test("c5 shows a connection message when accepting fails on the network", async () => {
    const api = fakeApi({
      post: async () => {
        throw new TypeError("Failed to fetch");
      },
    });
    open(ROUTE, api.fetch);
    await screen.findByText("Prontas (13)");
    fireEvent.click(screen.getByRole("button", { name: "Selecionar visíveis" }));
    fireEvent.click(screen.getByRole("button", { name: "Aceitar selecionadas" }));
    expect(await screen.findByRole("alert")).toHaveProperty(
      "textContent",
      "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo.",
    );
  });
});
