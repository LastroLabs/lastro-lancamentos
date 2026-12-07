// @vitest-environment jsdom
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

const CODE = "link-sintetico";
const BASE = `/api/v1/publico/${CODE}`;
const INCOME_ID = "11111111-1111-4111-8111-111111111111";
const EXPENSE_ID = "22222222-2222-4222-8222-222222222222";
const INCOME = "Venda ou recebimento de cliente";
const THANKS = "Respondido. Obrigado!";

const questions = {
  status: "pronto",
  questions: [
    {
      question_id: INCOME_ID,
      description: "PIX RECEBIDO EMPRESA SINTETICA",
      total_cents: 180000,
      lines: [
        {
          posted_on: "2026-10-01",
          amount_cents: 150000,
          description: "PIX RECEBIDO EMPRESA SINTETICA",
          bank_account_nickname: "Conta movimento",
        },
        {
          posted_on: "2026-10-02",
          amount_cents: 30000,
          description: "PIX RECEBIDO OUTRA EMPRESA",
          bank_account_nickname: "Conta movimento",
        },
      ],
      options: [
        { kind: "receita", label: INCOME },
        { kind: "socio", label: "Dinheiro que o sócio colocou na empresa" },
        { kind: "transferencia", label: "Transferência entre contas da própria empresa" },
        { kind: "emprestimo", label: "Empréstimo ou financiamento recebido" },
        { kind: "nao_sei", label: "Não sei" },
      ],
    },
    {
      question_id: EXPENSE_ID,
      description: "PAGTO FORNECEDOR SINTETICO",
      total_cents: -10000,
      lines: [
        {
          posted_on: "2026-10-03",
          amount_cents: -10000,
          description: "PAGTO FORNECEDOR SINTETICO",
          bank_account_nickname: "Conta movimento",
        },
      ],
      options: [
        { kind: "despesa", label: "Pagamento de fornecedor ou despesa da empresa" },
        { kind: "socio", label: "Dinheiro que o sócio retirou" },
        { kind: "transferencia", label: "Transferência entre contas da própria empresa" },
        { kind: "emprestimo", label: "Pagamento de empréstimo ou financiamento" },
        { kind: "nao_sei", label: "Não sei" },
      ],
    },
  ],
};

type Call = { method: string; path: string; body?: unknown };

function problem(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", title: "Pedido recusado", status, detail },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

function fakeApi(
  getQuestions: () => Response = () => Response.json(questions),
  postAnswer: (request: Request) => Promise<Response> = async () => Response.json({ updated: 2 }),
) {
  const calls: Call[] = [];
  const fetch = async (request: Request) => {
    const path = new URL(request.url).pathname;
    const call: Call = { method: request.method, path };
    if (request.method === "POST") call.body = await request.clone().json();
    calls.push(call);
    if (request.method === "GET" && path === BASE)
      return Response.json({
        client_name: "CLIENTE SINTETICO 1",
        period: "10/2026",
        expires_at: "2026-12-10T17:05:00Z",
      });
    if (request.method === "GET" && path === `${BASE}/bank-accounts`) return Response.json([]);
    if (request.method === "GET" && path === `${BASE}/questions`) return getQuestions();
    if (request.method === "POST" && path.endsWith("/answer")) return postAnswer(request);
    throw new Error(`Unexpected request ${request.method} ${path}`);
  };
  return { fetch, calls };
}

function open(fetch: (request: Request) => Promise<Response>) {
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch });
  const history = createMemoryHistory({ initialEntries: [`/enviar/${CODE}`] });
  const router = createAppRouter({ history, apiClient, now: new Date("2026-12-01T12:00:00Z") });
  render(<RouterProvider router={router} />);
}

afterEach(() => {
  vi.restoreAllMocks();
  cleanup();
});

describe("c7 client sees grouped lines and five options", () => {
  test("c7 shows both credit lines, the debit and five choices per group", async () => {
    const api = fakeApi();
    open(api.fetch);
    expect(await screen.findByText("R$ 1.500,00")).toBeTruthy();
    expect(screen.getByText("R$ 300,00")).toBeTruthy();
    expect(screen.getByText("PIX RECEBIDO OUTRA EMPRESA")).toBeTruthy();
    expect(screen.getAllByText("PAGTO FORNECEDOR SINTETICO").length).toBeGreaterThan(0);
    expect(screen.getAllByRole("button", { name: "Não sei" })).toHaveLength(2);
    expect(screen.getAllByRole("button", { name: INCOME })).toHaveLength(1);
    expect(screen.getAllByRole("button", { name: "Pagamento de fornecedor ou despesa da empresa" })).toHaveLength(1);
    expect(api.calls.some((call) => call.path === `${BASE}/questions`)).toBe(true);
    expect(document.body.textContent).not.toContain(CODE);
  });
});

describe("c8 client answers one question", () => {
  test("c8 posts the chosen kind once and thanks the client", async () => {
    let reads = 0;
    const api = fakeApi(
      () => Response.json(reads++ === 0 ? questions : { status: "pronto", questions: [] }),
      async () => Response.json({ updated: 2 }),
    );
    open(api.fetch);
    fireEvent.click(await screen.findByRole("button", { name: INCOME }));
    expect(await screen.findByText(THANKS)).toBeTruthy();
    expect(api.calls.filter((call) => call.method === "POST")).toEqual([
      { method: "POST", path: `${BASE}/questions/${INCOME_ID}/answer`, body: { kind: "receita" } },
    ]);
    expect(api.calls.filter((call) => call.path === `${BASE}/questions`)).toHaveLength(2);
  });
});

describe("c9 classification finishes without reloading the page", () => {
  test("c9 polls after three seconds and shows the new question", async () => {
    let reads = 0;
    const api = fakeApi(() => Response.json(reads++ === 0 ? { status: "classificando", questions: [] } : questions));
    // Fake clock: capture the timers the page schedules and fire the 3 s one by hand.
    const scheduled: { delay?: number; callback: () => void }[] = [];
    const realSetTimeout = globalThis.setTimeout;
    vi.spyOn(globalThis, "setTimeout").mockImplementation(((
      callback: () => void,
      delay?: number,
      ...args: unknown[]
    ) => {
      if (delay === 3000) {
        scheduled.push({ delay, callback });
        return 0 as unknown as ReturnType<typeof setTimeout>;
      }
      return realSetTimeout(callback, delay, ...args);
    }) as typeof setTimeout);
    open(api.fetch);
    expect(await screen.findByText(/classifica/i)).toBeTruthy();
    expect(api.calls.filter((call) => call.path === `${BASE}/questions`)).toHaveLength(1);
    const poll = scheduled.find((item) => item.delay === 3000);
    expect(poll).toBeTruthy();
    await act(async () => poll?.callback());
    await waitFor(() => expect(screen.getByText("R$ 1.500,00")).toBeTruthy());
    expect(api.calls.filter((call) => call.path === `${BASE}/questions`)).toHaveLength(2);
  });
});

describe("c10 refusal and no remaining questions", () => {
  test("c10 shows the API's 409 message", async () => {
    const message = "Esta pergunta já foi respondida. Obrigado!";
    const api = fakeApi(undefined, async () => problem(409, message));
    open(api.fetch);
    fireEvent.click(await screen.findByRole("button", { name: INCOME }));
    expect(await screen.findByText(message)).toBeTruthy();
  });

  test("c10 empty list thanks the client", async () => {
    const api = fakeApi(() => Response.json({ status: "pronto", questions: [] }));
    open(api.fetch);
    expect(await screen.findByText("Nenhuma pergunta por enquanto. Obrigado!")).toBeTruthy();
  });
});
