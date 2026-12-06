// @vitest-environment jsdom

import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

const CLIENT_ID = "client-synthetic-1";
const ROUTE = `/contador/clientes/${CLIENT_ID}/exportacao/2026-10`;
const BASE = `/api/v1/clients/${CLIENT_ID}`;
const READINESS = `${BASE}/exports/readiness`;
const EXPORTS = `${BASE}/exports`;
const CHART = `${BASE}/chart-of-accounts`;
const BANK = `${BASE}/bank-accounts/bank-synthetic-1/ledger-account`;
const FILE = `${EXPORTS}/export-synthetic-1/file`;

type Call = { method: string; path: string; query: string; body?: unknown };
type FakeFetch = (request: Request) => Promise<Response>;

const bank = (accountCode: string | null) => ({
  bank_account_id: "bank-synthetic-1",
  nickname: "Conta movimento",
  account_code: accountCode,
});

const readiness = (ready: boolean, missing: string[] = [], accountCode: string | null = "1101") => ({
  ready,
  to_review: ready ? 0 : 2,
  missing,
  bank_accounts: [bank(accountCode)],
});

const chart = [
  {
    id: "ledger-group",
    classification: "11",
    kind: "S",
    name: "Bancos",
    reduced_code: null,
    parent_classification: null,
  },
  {
    id: "ledger-1",
    classification: "1101",
    kind: "A",
    name: "Banco conta movimento",
    reduced_code: "0000001",
    parent_classification: "11",
  },
];

const summary = {
  export_id: "export-synthetic-1",
  month: "2026-10-01",
  format: "planilha_dominio",
  filename: "lancamentos_2026-10.xlsx",
  lines: 30,
  transitory_lines: 4,
  inflow_cents: 150000,
  outflow_cents: 48626,
  sha256: "synthetic-hash",
  generated_at: "2026-12-06T12:00:00Z",
  generated_by_name: "Contador Teste",
};

function fakeApi(handlers: Partial<Record<string, (request: Request) => Promise<Response> | Response>>) {
  const calls: Call[] = [];
  const fetch: FakeFetch = async (request) => {
    const url = new URL(request.url);
    const call: Call = { method: request.method, path: url.pathname, query: url.search };
    if (request.method !== "GET")
      call.body = await request
        .clone()
        .json()
        .catch(() => undefined);
    calls.push(call);
    if (url.pathname === "/api/v1/session")
      return Response.json({ name: "Contador Teste", role: "accountant", firm_name: "Escritório Sintético" });
    const handler = handlers[`${request.method} ${url.pathname}`];
    if (!handler) throw new Error(`Unexpected request ${request.method} ${url.pathname}`);
    return handler(request);
  };
  return { fetch, calls };
}

function open(fakeFetch: FakeFetch) {
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch: fakeFetch });
  const history = createMemoryHistory({ initialEntries: [ROUTE] });
  const router = createAppRouter({ history, apiClient, now: new Date("2026-12-06T12:00:00Z") });
  render(<RouterProvider router={router} />);
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

test("c1 mostra faltas e impede gerar antes da revisão", async () => {
  const missing = ["Revise 2 movimentações antes de exportar.", "Indique a conta transitória do cliente."];
  const api = fakeApi({
    [`GET ${READINESS}`]: () => Response.json(readiness(false, missing)),
    [`GET ${EXPORTS}`]: () => Response.json([]),
  });
  open(api.fetch);

  expect(await screen.findByText(missing[0])).toBeTruthy();
  expect(screen.getByText(missing[1])).toBeTruthy();
  expect((screen.getByRole("button", { name: "Gerar planilha do mês" }) as HTMLButtonElement).disabled).toBe(true);
  expect(screen.getByRole("link", { name: "Voltar à revisão" })).toBeTruthy();
  expect(api.calls.some((call) => call.path === READINESS && call.query === "?period=10%2F2026")).toBe(true);
  expect(api.calls.some((call) => call.method === "POST" && call.path === EXPORTS)).toBe(false);
});

test("c2 salva a conta analítica do banco e confere a prontidão de novo", async () => {
  let selected = false;
  const api = fakeApi({
    [`GET ${READINESS}`]: () =>
      Response.json(readiness(selected, selected ? [] : ["Indique a conta do banco."], selected ? "1101" : null)),
    [`GET ${EXPORTS}`]: () => Response.json([]),
    [`GET ${CHART}`]: () => Response.json(chart),
    [`PUT ${BANK}`]: () => {
      selected = true;
      return Response.json({ account_code: "1101", account_name: "Banco conta movimento" });
    },
  });
  open(api.fetch);

  const picker = await screen.findByRole("combobox", { name: "Conta contábil de Conta movimento" });
  expect(within(picker).queryByRole("option", { name: "11 Bancos" })).toBeNull();
  fireEvent.change(picker, { target: { value: "1101" } });
  fireEvent.click(screen.getByRole("button", { name: "Salvar" }));

  await waitFor(() => expect(api.calls.some((call) => call.method === "PUT" && call.path === BANK)).toBe(true));
  expect(api.calls.find((call) => call.method === "PUT" && call.path === BANK)?.body).toEqual({ account_code: "1101" });
  await waitFor(() => expect(api.calls.filter((call) => call.path === READINESS).length).toBe(2));
  await waitFor(() =>
    expect((screen.getByRole("button", { name: "Gerar planilha do mês" }) as HTMLButtonElement).disabled).toBe(false),
  );
});

test("c3 gera a planilha, mostra os totais e baixa pelo endereço autenticado", async () => {
  let generated = false;
  const api = fakeApi({
    [`GET ${READINESS}`]: () => Response.json(readiness(true)),
    [`GET ${EXPORTS}`]: () => Response.json(generated ? [summary] : []),
    [`POST ${EXPORTS}`]: () => {
      generated = true;
      return Response.json(summary, { status: 201 });
    },
    [`GET ${FILE}`]: () =>
      new Response("synthetic xlsx bytes", { headers: { "content-type": "application/octet-stream" } }),
  });
  const createObjectURL = vi.fn((_blob: Blob) => "blob:synthetic-export");
  Object.defineProperty(URL, "createObjectURL", { configurable: true, value: createObjectURL });
  Object.defineProperty(URL, "revokeObjectURL", { configurable: true, value: vi.fn() });
  let downloadedName = "";
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(function (this: HTMLAnchorElement) {
    downloadedName = this.download;
  });
  open(api.fetch);

  fireEvent.click(await screen.findByRole("button", { name: "Gerar planilha do mês" }));
  expect(await screen.findByText(/30 lançamentos, 4 na transitória/)).toBeTruthy();
  expect(screen.getByText(/Entradas R\$ 1\.500,00/)).toBeTruthy();
  expect(screen.getByText(/Saídas R\$ 486,26/)).toBeTruthy();
  expect(api.calls.find((call) => call.method === "POST" && call.path === EXPORTS)?.body).toEqual({
    period: "10/2026",
  });
  fireEvent.click(screen.getByRole("button", { name: "Baixar" }));
  await waitFor(() => expect(api.calls.some((call) => call.path === FILE)).toBe(true));
  await waitFor(() => expect(downloadedName).toBe(summary.filename));
  expect(createObjectURL).toHaveBeenCalledOnce();
  expect(createObjectURL.mock.calls[0]?.[0]).toBeInstanceOf(Blob);
});

test("c4 mostra a recusa 409, atualiza as faltas e usa a mensagem padrão para rede", async () => {
  let refused = false;
  const api = fakeApi({
    [`GET ${READINESS}`]: () => Response.json(refused ? readiness(false, ["Revise mais uma linha."]) : readiness(true)),
    [`GET ${EXPORTS}`]: () => Response.json([]),
    [`POST ${EXPORTS}`]: () => {
      refused = true;
      return Response.json({ detail: "Ainda falta revisar o mês. Abra a revisão." }, { status: 409 });
    },
  });
  open(api.fetch);

  fireEvent.click(await screen.findByRole("button", { name: "Gerar planilha do mês" }));
  expect(await screen.findByRole("alert")).toHaveProperty("textContent", "Ainda falta revisar o mês. Abra a revisão.");
  expect(await screen.findByText("Revise mais uma linha.")).toBeTruthy();
  expect((screen.getByRole("button", { name: "Gerar planilha do mês" }) as HTMLButtonElement).disabled).toBe(true);

  cleanup();
  const offline = fakeApi({
    [`GET ${READINESS}`]: () => Promise.reject(new Error("offline")),
    [`GET ${EXPORTS}`]: () => Response.json([]),
  });
  open(offline.fetch);
  expect(
    await screen.findByText("Não foi possível falar com o Lastro. Confira sua conexão e tente de novo."),
  ).toBeTruthy();
});
