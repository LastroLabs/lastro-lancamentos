// @vitest-environment jsdom
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, test } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

const CLIENT_ID = "client-1";
const QUESTION_ID = "question-1";
const REVIEW_PATH = `/api/v1/clients/${CLIENT_ID}/review`;
const CANCEL_PATH = `/api/v1/clients/${CLIENT_ID}/questions/${QUESTION_ID}/cancel`;
const LABEL = "Venda ou recebimento de cliente";

function item(id: string, source: string, questionId: string | null = null) {
  return {
    transaction_id: id,
    posted_on: "2026-10-01",
    amount_cents: 150000,
    description: `PIX RECEBIDO SINTETICO ${id}`,
    bank_account_nickname: "Conta movimento",
    account_code: source === "nenhuma" ? null : "3101",
    account_name: source === "nenhuma" ? null : "Receita de vendas",
    source,
    confidence: source === "cliente" ? "media" : "alta",
    state: "a_revisar",
    client_answer: source === "cliente" ? { kind: "receita", label: LABEL, answered_at: "2026-10-02T10:00:00Z" } : null,
    open_question_id: questionId,
  };
}

function board(questionOpen = false) {
  const ready = [item("parecida", "parecidas")];
  const confirmed = [item("cliente", "cliente")];
  const pending = [item("pendente", "nenhuma", questionOpen ? QUESTION_ID : null)];
  return {
    period: "10/2026",
    statements: [
      {
        statement_id: "statement-1",
        bank_account_nickname: "Conta movimento",
        origin: "link",
        received_at: "2026-10-02T09:00:00Z",
        transaction_count: 3,
        closing_balance_cents: 180000,
        classification: "concluida",
        ai_enabled: false,
      },
    ],
    groups: {
      ready: { count: 1, items: ready },
      client_confirmed: { count: 1, items: confirmed },
      pending: { count: 1, items: pending },
    },
    accounts: [{ code: "3101", name: "Receita de vendas" }],
    reviewed_count: 0,
    total_count: 3,
    notices: [],
  };
}

type Call = { method: string; path: string };

function fakeApi(withQuestion = false) {
  const calls: Call[] = [];
  let questionOpen = withQuestion;
  const fetch = async (request: Request) => {
    const path = new URL(request.url).pathname;
    calls.push({ method: request.method, path });
    if (request.method === "GET" && path === "/api/v1/session")
      return Response.json({
        username: "contador_a",
        name: "CONTADOR TESTE",
        role: "accountant",
        firm_id: "firm-1",
        firm_name: "ESC-1",
      });
    if (request.method === "GET" && path === REVIEW_PATH) return Response.json(board(questionOpen));
    if (request.method === "POST" && path === CANCEL_PATH) {
      questionOpen = false;
      return new Response(null, { status: 204 });
    }
    throw new Error(`Unexpected request ${request.method} ${path}`);
  };
  return { fetch, calls };
}

function open(fetch: (request: Request) => Promise<Response>) {
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch });
  const history = createMemoryHistory({ initialEntries: [`/contador/clientes/${CLIENT_ID}/revisao/2026-10`] });
  const router = createAppRouter({ history, apiClient, now: new Date("2026-11-01T12:00:00Z") });
  render(<RouterProvider router={router} />);
}

afterEach(cleanup);

describe("c6 accountant sees client answer and source labels", () => {
  test("c6 shows what the client said, Parecida and Cliente", async () => {
    open(fakeApi().fetch);
    expect(await screen.findByText(`O cliente disse: ${LABEL}`)).toBeTruthy();
    expect(screen.getByText("Parecida")).toBeTruthy();
    expect(screen.getAllByText("Cliente").length).toBeGreaterThan(0);
    expect(screen.getByText("Confirmadas pelo cliente (1)")).toBeTruthy();
  });
});

describe("c12 accountant cancels an open question", () => {
  test("c12 sends the cancel request and reloads the board", async () => {
    const api = fakeApi(true);
    open(api.fetch);
    expect(await screen.findByText("Pergunta enviada ao cliente")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Cancelar pergunta" }));
    await waitFor(() =>
      expect(api.calls.filter((call) => call.method === "POST")).toEqual([{ method: "POST", path: CANCEL_PATH }]),
    );
    await waitFor(() => expect(api.calls.filter((call) => call.path === REVIEW_PATH)).toHaveLength(2));
    expect(screen.queryByText("Pergunta enviada ao cliente")).toBeNull();
  });
});
