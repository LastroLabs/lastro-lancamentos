// @vitest-environment jsdom
/**
 * ENV-06 c4: "Situação de 11/2026" column on the accountant and manager portfolios.
 * Uses only synthetic data and a fake HTTP client.
 */
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import type { components } from "../src/api/schema";
import { createAppRouter } from "../src/router";

type Client = components["schemas"]["ClientListItem"];

// 2026-12-07 13:15 UTC == 07/12/2026, 10:15 in Brasília; previous month is 11/2026.
const NOW = new Date("2026-12-07T13:15:00Z");
const EXPECTED_HEADER = "Situação de 11/2026";
const EXPECTED_PERIOD = "11/2026";

const ACCOUNTANT = {
  username: "contador_a",
  name: "Contador Teste A",
  role: "accountant",
  firm_id: "firm-1",
  firm_name: "ESCRITORIO SINTETICO",
};
const MANAGER = {
  username: "chefe_1",
  name: "Chefe Teste",
  role: "manager",
  firm_id: "firm-1",
  firm_name: "ESCRITORIO SINTETICO",
};

const C1: Client = {
  id: "client-1",
  name: "CLIENTE SINTETICO 1",
  cnpj: "11222333000100",
  responsible: { id: "member-2", name: "Contador Teste A", username: "contador_a" },
};
const C2: Client = {
  id: "client-2",
  name: "CLIENTE SINTETICO 2",
  cnpj: "22333444000100",
  responsible: { id: "member-1", name: "Chefe Teste", username: "chefe_1" },
};

interface SituationItem {
  client_id: string;
  month: string;
  stage: string;
  statements_received: number;
  bank_accounts: number;
  coverage_partial: boolean;
  open_questions: number;
  reviewed: number;
  total: number;
  exported_at: string | null;
  text: string;
  classification_failed: boolean;
}

interface Call {
  method: string;
  path: string;
  period: string | null;
}

function makeSituation(overrides: Partial<SituationItem> & Pick<SituationItem, "client_id" | "stage" | "text">) {
  return {
    month: EXPECTED_PERIOD,
    statements_received: 0,
    bank_accounts: 1,
    coverage_partial: false,
    open_questions: 0,
    reviewed: 0,
    total: 0,
    exported_at: null,
    classification_failed: false,
    ...overrides,
  };
}

function open(
  path: "/contador" | "/chefe",
  {
    identity = path === "/chefe" ? MANAGER : ACCOUNTANT,
    clients = [C1, C2],
    situationResponse,
  }: {
    identity?: object;
    clients?: Client[];
    situationResponse?: () => Promise<Response> | Response;
  } = {},
) {
  const calls: Call[] = [];
  const fetch = async (request: Request) => {
    const url = new URL(request.url);
    calls.push({ method: request.method, path: url.pathname, period: url.searchParams.get("period") });
    if (request.method === "GET" && url.pathname === "/api/v1/session") return Response.json(identity);
    if (request.method === "GET" && url.pathname === "/api/v1/clients") return Response.json(clients);
    if (request.method === "GET" && url.pathname === "/api/v1/portfolio/situation") {
      if (situationResponse) return situationResponse();
      return Response.json([]);
    }
    throw new Error(`Unexpected request: ${request.method} ${url.pathname}`);
  };
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch });
  const history = createMemoryHistory({ initialEntries: [path] });
  const router = createAppRouter({ history, apiClient, now: NOW });
  render(<RouterProvider router={router} />);
  return { calls, router };
}

const rowOf = (name: string) => screen.getByRole("link", { name }).closest("tr") as HTMLTableRowElement;

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("c4 coluna de situação do mês na carteira", () => {
  test("accountant portfolio shows 'Situação de 11/2026', stage texts and keeps search working", async () => {
    const situations = [
      makeSituation({
        client_id: C1.id,
        stage: "exportado",
        statements_received: 1,
        reviewed: 30,
        total: 30,
        exported_at: "2026-12-07T13:15:00Z",
        text: "Exportado em 07/12, 10:15",
      }),
      makeSituation({
        client_id: C2.id,
        stage: "sem_link",
        text: "Link do mês não gerado",
      }),
    ];
    const { calls } = open("/contador", {
      situationResponse: () => Response.json(situations),
    });

    const table = await screen.findByRole("table");
    expect(
      within(table)
        .getAllByRole("columnheader")
        .map((th) => th.textContent),
    ).toEqual(["Cliente", EXPECTED_HEADER]);

    const exportedChip = await within(rowOf(C1.name)).findByText("Exportado em 07/12, 10:15");
    const noLinkChip = await within(rowOf(C2.name)).findByText("Link do mês não gerado");
    expect(exportedChip.closest(".state-chip")?.getAttribute("data-state")).toBeTruthy();
    expect(noLinkChip.closest(".state-chip")?.getAttribute("data-state")).toBeTruthy();

    expect(
      calls.some(
        (call) =>
          call.method === "GET" && call.path === "/api/v1/portfolio/situation" && call.period === EXPECTED_PERIOD,
      ),
    ).toBe(true);

    // Client search keeps filtering the table rows.
    fireEvent.change(screen.getByLabelText("Buscar cliente"), { target: { value: "SINTETICO 2" } });
    expect(screen.queryByRole("link", { name: C1.name })).toBeNull();
    expect(screen.getByRole("link", { name: C2.name })).toBeTruthy();
    expect(within(rowOf(C2.name)).getByText("Link do mês não gerado")).toBeTruthy();
  });

  test("manager portfolio shows 'Situação de 11/2026' before Ação with stage chips", async () => {
    const situations = [
      makeSituation({
        client_id: C1.id,
        stage: "em_revisao",
        statements_received: 1,
        bank_accounts: 2,
        coverage_partial: true,
        open_questions: 2,
        reviewed: 26,
        total: 30,
        text: "Em revisão: 26 de 30 · 2 perguntas abertas · extrato parcial · 1 de 2 contas",
      }),
      makeSituation({
        client_id: C2.id,
        stage: "em_revisao",
        statements_received: 1,
        reviewed: 0,
        total: 10,
        classification_failed: true,
        text: "Em revisão: 0 de 10 · classificação não terminou",
      }),
    ];
    const { calls } = open("/chefe", {
      situationResponse: () => Response.json(situations),
    });

    const table = await screen.findByRole("table", { name: "Clientes do escritório" });
    await screen.findByRole("button", { name: "Cadastrar cliente" });
    expect(
      within(table)
        .getAllByRole("columnheader")
        .map((th) => th.textContent),
    ).toEqual(["Cliente", "CNPJ", "Responsável", EXPECTED_HEADER, "Ação"]);

    const reviewText = await within(rowOf(C1.name)).findByText(
      "Em revisão: 26 de 30 · 2 perguntas abertas · extrato parcial · 1 de 2 contas",
    );
    const failedText = await within(rowOf(C2.name)).findByText("Em revisão: 0 de 10 · classificação não terminou");
    const reviewState = reviewText.closest(".state-chip")?.getAttribute("data-state");
    const failedState = failedText.closest(".state-chip")?.getAttribute("data-state");
    expect(reviewState).toBeTruthy();
    expect(failedState).toBeTruthy();
    expect(failedState).not.toBe(reviewState);

    expect(
      calls.some(
        (call) =>
          call.method === "GET" && call.path === "/api/v1/portfolio/situation" && call.period === EXPECTED_PERIOD,
      ),
    ).toBe(true);
  });

  test("network failure on /portfolio/situation keeps the client list visible with fallback", async () => {
    open("/contador", {
      situationResponse: () => Promise.reject(new TypeError("offline")),
    });

    const table = await screen.findByRole("table");
    expect(within(table).getByRole("columnheader", { name: EXPECTED_HEADER })).toBeTruthy();
    expect(within(rowOf(C1.name)).getByText("—")).toBeTruthy();
    expect(within(rowOf(C2.name)).getByText("—")).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  test("empty portfolio keeps rendering no table", async () => {
    open("/contador", { clients: [] });
    expect(await screen.findByText(/Nenhum cliente/)).toBeTruthy();
    expect(screen.queryByRole("table")).toBeNull();
  });
});
