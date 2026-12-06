// @vitest-environment jsdom
import { File as NodeFile } from "node:buffer";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

const questionsProps: Array<Record<string, unknown>> = [];

vi.mock("../src/pages/client/ClientQuestions", async (importOriginal) => {
  const actual = await importOriginal<typeof import("../src/pages/client/ClientQuestions")>();
  return {
    ...actual,
    ClientQuestions: (props: Record<string, unknown>) => {
      questionsProps.push(props);
      const original = actual.ClientQuestions as unknown as (received: Record<string, unknown>) => ReactNode;
      return original(props);
    },
  };
});

// Synthetic data only. Files come from node:buffer: jsdom's File is refused by Node's FormData.
const CODE = "abc123";
const BASE = `/api/v1/publico/${CODE}`;
const LINK = { client_name: "CLIENTE SINTETICO 1", period: "10/2026", expires_at: "2026-12-10T17:05:00Z" };
const MOVIMENTO = "11111111-1111-4111-8111-111111111111";
const RESERVA = "22222222-2222-4222-8222-222222222222";
const ACCOUNTS = [
  { bank_account_id: MOVIMENTO, nickname: "Conta movimento", bank_code: "001", bank_name: "Banco do Brasil S.A." },
  { bank_account_id: RESERVA, nickname: "Conta reserva", bank_code: "077", bank_name: "Banco Inter S.A." },
];
const RECEIVED = "Recebemos o extrato da Conta movimento de 10/2026: 30 movimentações. Obrigado!";
const DEAD = "Este link não vale mais. Peça um novo ao seu contador.";
const LOADING = "Abrindo o link…";
const FILE_HINT = "Envie o extrato em OFX ou o PDF do extrato mensal do banco.";
const PHONE_SHELL_SELECTOR = ".phone-wrap, .phone, .phone-head, .phone-main, .phone-foot, .phone-notice";

type FakeFetch = (request: Request) => Promise<Response>;
type Call = { method: string; path: string; request: Request };

function problem(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", title: "Pedido recusado", status, detail },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

function file(name: string) {
  return new NodeFile(["SYNTHETIC-STATEMENT-BYTES"], name) as unknown as File;
}

function publicApi(
  onPost: FakeFetch,
  options: { link?: FakeFetch; accounts?: FakeFetch } = {},
): { fetch: FakeFetch; calls: Call[] } {
  const calls: Call[] = [];
  const fetch: FakeFetch = async (request) => {
    const path = new URL(request.url).pathname;
    calls.push({ method: request.method, path, request: request.clone() });
    if (request.method === "GET" && path === BASE) return options.link ? options.link(request) : Response.json(LINK);
    if (request.method === "GET" && path === `${BASE}/bank-accounts`) {
      return options.accounts ? options.accounts(request) : Response.json(ACCOUNTS);
    }
    if (request.method === "POST" && path === `${BASE}/statements`) return onPost(request);
    throw new Error(`Unexpected request ${request.method} ${path}`);
  };
  return { fetch, calls };
}

function open(fakeFetch: FakeFetch) {
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch: fakeFetch });
  const history = createMemoryHistory({ initialEntries: [`/enviar/${CODE}`] });
  const router = createAppRouter({ history, apiClient, now: new Date("2026-12-01T12:00:00Z") });
  render(<RouterProvider router={router} />);
}

async function form() {
  const account = (await screen.findByLabelText("Conta bancária")) as HTMLSelectElement;
  const input = screen.getByLabelText("Arquivo OFX") as HTMLInputElement;
  const send = screen.getByRole("button", { name: "Enviar extrato" }) as HTMLButtonElement;
  return { account, input, send };
}

async function sendFile(accountId: string, name: string) {
  const { account, input, send } = await form();
  fireEvent.change(account, { target: { value: accountId } });
  fireEvent.change(input, { target: { files: [file(name)] } });
  fireEvent.click(send);
}

afterEach(() => {
  cleanup();
  questionsProps.length = 0;
  vi.restoreAllMocks();
});

describe("WEB-06 responsive client page", () => {
  test("c1 renders valid link page without any PhoneShell elements", async () => {
    open(publicApi(async () => problem(500, "unused")).fetch);
    expect(await screen.findByRole("heading", { name: "Envio do extrato" })).toBeTruthy();
    await screen.findByRole("button", { name: "Enviar extrato" });
    expect(screen.getByText("CLIENTE SINTETICO 1 · Extrato de 10/2026")).toBeTruthy();
    expect(screen.getByRole("main")).toBeTruthy();
    expect(document.querySelector(PHONE_SHELL_SELECTOR)).toBeNull();
  });

  test("c1 renders invalid link page without any PhoneShell elements", async () => {
    open(publicApi(async () => problem(500, "unused"), { link: async () => problem(404, DEAD) }).fetch);
    expect(await screen.findByText(DEAD)).toBeTruthy();
    expect(document.querySelector(PHONE_SHELL_SELECTOR)).toBeNull();
  });

  test("c2 accepts OFX and PDF, shows visible format help and submits a PDF file", async () => {
    const api = publicApi(async () =>
      Response.json({ result: "recebido", message: RECEIVED, transaction_count: 30, warnings: [] }, { status: 201 }),
    );
    open(api.fetch);
    const { account, input, send } = await form();
    expect(input.getAttribute("accept")).toBe(".ofx,.pdf");

    const hint = screen.getByText(FILE_HINT);
    expect(hint).toBeTruthy();
    expect(hint.hasAttribute("hidden")).toBe(false);

    const appended = vi.spyOn(FormData.prototype, "append");
    const pdfFile = file("extrato.pdf");
    fireEvent.change(account, { target: { value: MOVIMENTO } });
    fireEvent.change(input, { target: { files: [pdfFile] } });
    fireEvent.click(send);
    expect(await screen.findByText(RECEIVED)).toBeTruthy();

    const posts = api.calls.filter((call) => call.method === "POST");
    expect(posts).toHaveLength(1);
    expect(await posts[0].request.text()).toContain('name="file"');
    // jsdom's FormData stringifies node:buffer File as "[object File]", so check the appended File directly.
    const fileCall = appended.mock.calls.find(([field]) => field === "file");
    expect(fileCall?.[1]).toBe(pdfFile);
    expect((fileCall?.[1] as File | undefined)?.name).toBe("extrato.pdf");
  });

  test("c3 shows success banner followed by server warnings in order", async () => {
    const firstWarningText = "Este extrato cobre só parte do mês.";
    const secondWarningText = "Há uma lacuna entre 10/10 e 12/10.";
    open(
      publicApi(async () =>
        Response.json(
          {
            result: "recebido",
            message: RECEIVED,
            transaction_count: 30,
            warnings: [firstWarningText, secondWarningText],
          },
          { status: 201 },
        ),
      ).fetch,
    );
    await sendFile(MOVIMENTO, "extrato.ofx");

    const success = await screen.findByText(RECEIVED);
    const firstWarning = screen.getByText(firstWarningText);
    const secondWarning = screen.getByText(secondWarningText);

    expect(success.closest(".ban.success")).toBeTruthy();
    expect(firstWarning.closest(".ban.warning")).toBeTruthy();
    expect(firstWarning.closest('[role="status"]')).toBeTruthy();
    expect(secondWarning.closest(".ban.warning")).toBeTruthy();
    expect(Boolean(success.compareDocumentPosition(firstWarning) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);
    expect(Boolean(firstWarning.compareDocumentPosition(secondWarning) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);
  });

  test("c3 clears previous warnings when sending another statement without warnings", async () => {
    const warningText = "Este extrato cobre só parte do mês.";
    const answers = [
      () =>
        Response.json(
          { result: "recebido", message: RECEIVED, transaction_count: 30, warnings: [warningText] },
          { status: 201 },
        ),
      () =>
        Response.json({ result: "recebido", message: RECEIVED, transaction_count: 30, warnings: [] }, { status: 201 }),
    ];
    open(publicApi(async () => (answers.shift() as () => Response)()).fetch);

    await sendFile(MOVIMENTO, "extrato-1.ofx");
    expect(await screen.findByText(warningText)).toBeTruthy();

    fireEvent.click(screen.getByRole("button", { name: "Enviar outro extrato" }));
    expect(screen.queryByText(warningText)).toBeNull();

    await sendFile(RESERVA, "extrato-2.ofx");
    expect(await screen.findByText(RECEIVED)).toBeTruthy();
    expect(screen.queryByText(warningText)).toBeNull();
    expect(document.querySelector(".ban.warning")).toBeNull();
  });

  test("c4 mounts ClientQuestions with apiClient, code and refreshKey on open and increments refreshKey after upload", async () => {
    open(
      publicApi(async () =>
        Response.json({ result: "recebido", message: RECEIVED, transaction_count: 30, warnings: [] }, { status: 201 }),
      ).fetch,
    );

    const { send } = await form();
    const questionsBefore = screen.getByRole("heading", { name: "Perguntas" });
    expect(questionsBefore).toBeTruthy();
    expect(Boolean(send.compareDocumentPosition(questionsBefore) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);

    const propsBefore = questionsProps.at(-1);
    expect(propsBefore).toBeDefined();
    expect(propsBefore?.apiClient).toBeTruthy();
    expect(propsBefore?.code).toBe(CODE);
    expect(typeof propsBefore?.refreshKey).toBe("number");

    await sendFile(MOVIMENTO, "extrato.ofx");
    const success = await screen.findByText(RECEIVED);
    const questionsAfter = screen.getByRole("heading", { name: "Perguntas" });
    expect(questionsAfter).toBeTruthy();
    expect(Boolean(success.compareDocumentPosition(questionsAfter) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);

    const propsAfter = questionsProps.at(-1);
    expect(propsAfter?.apiClient).toBeTruthy();
    expect(propsAfter?.code).toBe(CODE);
    expect(typeof propsAfter?.refreshKey).toBe("number");
    expect(Number(propsAfter?.refreshKey)).toBeGreaterThan(Number(propsBefore?.refreshKey));
  });

  test("c4 does not mount ClientQuestions while loading or on an invalid link", async () => {
    open(publicApi(async () => problem(500, "unused"), { link: () => new Promise<Response>(() => {}) }).fetch);
    expect(await screen.findByText(LOADING)).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Perguntas" })).toBeNull();

    cleanup();
    open(publicApi(async () => problem(500, "unused"), { link: async () => problem(404, DEAD) }).fetch);
    expect(await screen.findByText(DEAD)).toBeTruthy();
    expect(screen.queryByRole("heading", { name: "Perguntas" })).toBeNull();
  });
});
