// @vitest-environment jsdom
import { File as NodeFile } from "node:buffer";
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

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
const DEAD = "Este link não vale mais. Peça um novo ao seu contador.";
const PDF = "Ainda não lemos PDF. Envie o extrato em OFX, que o banco oferece no internet banking.";
const RECEIVED = "Recebemos o extrato da Conta movimento de 10/2026: 30 movimentações. Obrigado!";
const NETWORK = "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo.";
const NO_ACCOUNTS =
  "Ainda não há conta bancária cadastrada para este envio. Peça ao seu contador para cadastrar a conta.";
const LOADING = "Abrindo o link…";

type FakeFetch = (request: Request) => Promise<Response>;
type Call = { method: string; path: string; request: Request };

function problem(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", title: "Pedido recusado", status, detail },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

function file(name: string) {
  return new NodeFile(["OFXHEADER:100"], name) as unknown as File;
}

/** Fake public API: the link and the accounts answer by default; POSTs go to `onPost`. */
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

/** Goes through the welcome screen, if it is showing, and returns the account and file fields. */
async function form() {
  if (!screen.queryByLabelText("Conta bancária"))
    fireEvent.click(await screen.findByRole("button", { name: "Começar" }));
  const account = (await screen.findByLabelText("Conta bancária")) as HTMLSelectElement;
  const input = screen.getByLabelText("Arquivo do extrato (PDF ou OFX)") as HTMLInputElement;
  return { account, input };
}

/** The send button shows up only after a file is chosen. */
async function sendButton(name = "Enviar 1 arquivo") {
  return (await screen.findByRole("button", { name })) as HTMLButtonElement;
}

async function sendFile(accountId: string, name: string) {
  const { account, input } = await form();
  fireEvent.change(account, { target: { value: accountId } });
  fireEvent.change(input, { target: { files: [file(name)] } });
  fireEvent.click(await sendButton());
}

function expectNoForm() {
  expect(screen.queryByLabelText("Arquivo do extrato (PDF ou OFX)")).toBeNull();
  expect(screen.queryByLabelText("Conta bancária")).toBeNull();
  expect(screen.queryByRole("button", { name: "Começar" })).toBeNull();
  expect(screen.queryByRole("button", { name: /^Enviar \d+ arquivo/ })).toBeNull();
}

afterEach(cleanup);

describe("c1 link page shows client, period, validity and accounts", () => {
  test("c1 shows the client, the period, the validity and the account options", async () => {
    open(publicApi(async () => problem(500, "unused")).fetch);
    expect(await screen.findByRole("heading", { name: "Envie o extrato de outubro" })).toBeTruthy();
    expect(screen.getByText("CLIENTE SINTETICO 1")).toBeTruthy();
    expect(screen.getByText("Extrato de outubro de 2026")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Começar" }));
    expect(await screen.findByText("Passo 1 de 3 · Enviar")).toBeTruthy();
    expect(await screen.findByRole("option", { name: "Conta movimento · Banco do Brasil S.A." })).toBeTruthy();
    expect(screen.getByRole("option", { name: "Conta reserva · Banco Inter S.A." })).toBeTruthy();
    const { input } = await form();
    expect(input.getAttribute("accept")).toBe(".ofx,.pdf");
  });

  test("c1 shows the title and a loading message before the API answers", async () => {
    open(publicApi(async () => problem(500, "unused"), { link: () => new Promise<Response>(() => {}) }).fetch);
    expect(await screen.findByText(LOADING)).toBeTruthy();
    expectNoForm();
  });

  test("c1 without accounts says what to do and shows no form", async () => {
    open(publicApi(async () => problem(500, "unused"), { accounts: async () => Response.json([]) }).fetch);
    expect(await screen.findByText(NO_ACCOUNTS)).toBeTruthy();
    expect(screen.getByText("Extrato de outubro de 2026")).toBeTruthy();
    expectNoForm();
  });
});

describe("c2 link that is no longer valid shows what to do and no form", () => {
  test("c2 404 on opening shows the server message and no form", async () => {
    open(publicApi(async () => problem(500, "unused"), { link: async () => problem(404, DEAD) }).fetch);
    expect(await screen.findByText(DEAD)).toBeTruthy();
    expectNoForm();
  });

  test("c2 404 on opening shows the invalid link at once, even if the account list never answers", async () => {
    open(
      publicApi(async () => problem(500, "unused"), {
        link: async () => problem(404, DEAD),
        accounts: () => new Promise<Response>(() => {}),
      }).fetch,
    );
    expect(await screen.findByText(DEAD)).toBeTruthy();
    expect(screen.queryByText(LOADING)).toBeNull();
    expectNoForm();
  });

  test("c2 invalid link never asks for the account list", async () => {
    const api = publicApi(async () => problem(500, "unused"), { link: async () => problem(404, DEAD) });
    open(api.fetch);
    expect(await screen.findByText(DEAD)).toBeTruthy();
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(api.calls.filter((call) => call.path === `${BASE}/bank-accounts`)).toHaveLength(0);
    expect(api.calls.filter((call) => call.path === BASE)).toHaveLength(1);
  });

  test("c2 404 on the account list shows the server message and no form", async () => {
    open(publicApi(async () => problem(500, "unused"), { accounts: async () => problem(404, DEAD) }).fetch);
    expect(await screen.findByText(DEAD)).toBeTruthy();
    expectNoForm();
  });

  test("c2 link that dies before sending turns into the invalid link message", async () => {
    open(publicApi(async () => problem(404, DEAD)).fetch);
    await sendFile(MOVIMENTO, "extrato.ofx");
    expect(await screen.findByText(DEAD)).toBeTruthy();
    expectNoForm();
  });

  test("c2 network failure on opening shows the connection message and no form", async () => {
    open(
      publicApi(async () => problem(500, "unused"), {
        link: async () => {
          throw new TypeError("Failed to fetch");
        },
      }).fetch,
    );
    expect(await screen.findByText(NETWORK)).toBeTruthy();
    expectNoForm();
  });
});

describe("c3 sending shows the server message and allows trying again with the same account", () => {
  test("c3 refusal keeps the account, success offers sending another", async () => {
    const answers = [
      () => problem(422, PDF),
      () => Response.json({ result: "recebido", message: RECEIVED, transaction_count: 30 }, { status: 201 }),
    ];
    open(publicApi(async () => (answers.shift() as () => Response)()).fetch);
    await sendFile(MOVIMENTO, "extrato.pdf");
    expect(await screen.findByText(PDF)).toBeTruthy();
    const again = await form();
    expect(again.account.value).toBe(MOVIMENTO);
    // The refused file stays in the list; the client removes it and picks another.
    fireEvent.click(screen.getByRole("button", { name: "Remover arquivo extrato.pdf" }));
    fireEvent.change(again.input, { target: { files: [file("extrato.ofx")] } });
    fireEvent.click(await sendButton());
    expect(await screen.findByRole("heading", { name: "Extrato recebido" })).toBeTruthy();
    expect(screen.queryByText(PDF)).toBeNull();
    expectNoForm();
    fireEvent.click(screen.getByRole("button", { name: "Concluir" }));
    fireEvent.click(await screen.findByRole("button", { name: "Enviar outro extrato" }));
    const clean = await form();
    expect(clean.account.value).toBe(MOVIMENTO);
    expect(screen.queryByRole("heading", { name: "Extrato recebido" })).toBeNull();
  });

  test("c3 409 shows the server message and the form again", async () => {
    const duplicate = "Este arquivo já foi recebido em 01/12/2026 às 09:00. Nada foi duplicado.";
    open(publicApi(async () => problem(409, duplicate)).fetch);
    await sendFile(RESERVA, "extrato.ofx");
    expect(await screen.findByText(duplicate)).toBeTruthy();
    expect((await form()).account.value).toBe(RESERVA);
  });

  test("c3 the send button is disabled while sending, so nothing is sent twice", async () => {
    let finish: (response: Response) => void = () => {};
    const api = publicApi(() => new Promise<Response>((resolve) => (finish = resolve)));
    open(api.fetch);
    await sendFile(MOVIMENTO, "extrato.ofx");
    // While sending, the page shows the checking screen: there is no send button to click twice.
    expect(await screen.findByRole("heading", { name: "Conferindo o seu extrato…" })).toBeTruthy();
    expect(screen.queryByRole("button", { name: /^Enviar \d+ arquivo/ })).toBeNull();
    expect(api.calls.filter((call) => call.method === "POST")).toHaveLength(1);
    finish(Response.json({ result: "recebido", message: RECEIVED, transaction_count: 30 }, { status: 201 }));
    expect(await screen.findByRole("heading", { name: "Extrato recebido" })).toBeTruthy();
  });
});

describe("c4 account and file are required, and each server refusal shows as it came", () => {
  test("c4 requires the account, linked to its field, without calling the API", async () => {
    const api = publicApi(async () => problem(500, "unused"));
    open(api.fetch);
    const { account, input } = await form();
    fireEvent.change(input, { target: { files: [file("extrato.ofx")] } });
    fireEvent.click(await sendButton());
    const noAccount = await screen.findByText("Escolha a conta bancária.");
    expect(account.getAttribute("aria-invalid")).toBe("true");
    expect(account.getAttribute("aria-describedby")).toBe(noAccount.id);
    expect(api.calls.filter((call) => call.method === "POST")).toHaveLength(0);
  });

  test.each([
    [422, "Este extrato é do banco 077, mas a conta escolhida é do banco 001. Escolha a conta certa."],
    [413, "O arquivo passa de 20 MB. Exporte um período menor."],
    [422, "Escolha uma das contas bancárias da lista."],
  ])("c4 API %i shows its message as it came", async (status, detail) => {
    open(publicApi(async () => problem(status, detail)).fetch);
    await sendFile(MOVIMENTO, "extrato.ofx");
    expect(await screen.findByText(detail)).toBeTruthy();
    expect((await form()).account.value).toBe(MOVIMENTO);
  });

  test("c4 FastAPI validation 422 with a detail list shows its messages", async () => {
    open(
      publicApi(async () =>
        Response.json(
          { detail: [{ loc: ["body", "file"], msg: "Envie o arquivo.", type: "missing" }] },
          { status: 422 },
        ),
      ).fetch,
    );
    await sendFile(MOVIMENTO, "extrato.ofx");
    expect(await screen.findByText("Envie o arquivo.")).toBeTruthy();
  });

  test("c4 network failure while sending shows the connection message and keeps the form", async () => {
    open(
      publicApi(async () => {
        throw new TypeError("Failed to fetch");
      }).fetch,
    );
    await sendFile(MOVIMENTO, "extrato.ofx");
    expect(await screen.findByText(NETWORK)).toBeTruthy();
    expect((await form()).account.value).toBe(MOVIMENTO);
  });
});

describe("c5 client page uses no session and calls only the link routes", () => {
  test("c5 only /api/v1/publico/abc123 paths, no session, multipart with bank_account_id and file", async () => {
    const answers = [
      () => problem(422, PDF),
      () => Response.json({ result: "recebido", message: RECEIVED, transaction_count: 30 }, { status: 201 }),
    ];
    const api = publicApi(async () => (answers.shift() as () => Response)());
    open(api.fetch);
    await screen.findByRole("heading", { name: "Envie o extrato de outubro" });
    await sendFile(MOVIMENTO, "extrato.pdf");
    await screen.findByText(PDF);
    fireEvent.click(screen.getByRole("button", { name: "Remover arquivo extrato.pdf" }));
    fireEvent.change((await form()).input, { target: { files: [file("extrato.ofx")] } });
    fireEvent.click(await sendButton());
    await screen.findByRole("heading", { name: "Extrato recebido" });

    expect(api.calls.length).toBeGreaterThanOrEqual(4);
    for (const call of api.calls) {
      expect(call.path.startsWith(BASE)).toBe(true);
      expect(call.path).not.toContain("/session");
    }
    const posts = api.calls.filter((call) => call.method === "POST");
    expect(posts).toHaveLength(2);
    for (const post of posts) {
      expect(post.path).toBe(`${BASE}/statements`);
      expect(post.request.headers.get("content-type") ?? "").toMatch(/^multipart\/form-data; boundary=/);
      const body = await post.request.text();
      expect(body).toContain(`name="bank_account_id"\r\n\r\n${MOVIMENTO}\r\n`);
      expect(body).toContain('name="file"');
    }
    expect(document.body.textContent ?? "").not.toContain(CODE);
  });
});
