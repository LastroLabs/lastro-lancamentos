// @vitest-environment jsdom
/**
 * ORQ-TELAS, wave 1: the firm's clients on `/chefe` (registration and assignment). Each `describe`
 * is one criterion of planos/ORQ-TELAS/onda-1/plan.md. Fake API and synthetic data only.
 */
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import type { components } from "../src/api/schema";
import { createAppRouter } from "../src/router";

type Client = components["schemas"]["ClientListItem"];

const CHEFE = {
  username: "chefe_1",
  name: "Chefe Teste",
  role: "manager",
  firm_id: "firm-1",
  firm_name: "ESCRITORIO SINTETICO",
};
const CONTADOR = { ...CHEFE, username: "contador_a", name: "Contador Teste A", role: "accountant" };
const PESSOAS = [
  { id: "member-1", name: "Chefe Teste", username: "chefe_1", role: "manager", status: "ativo" },
  { id: "member-2", name: "Contador Teste A", username: "contador_a", role: "accountant", status: "ativo" },
  { id: "member-3", name: "Contador Teste B", username: "contador_b", role: "accountant", status: "convite_pendente" },
];
const A = { id: "member-2", name: "Contador Teste A", username: "contador_a" };
const B = { id: "member-3", name: "Contador Teste B", username: "contador_b" };
const BOSS = { id: "member-1", name: "Chefe Teste", username: "chefe_1" };
const C1: Client = { id: "client-1", name: "CLIENTE SINTETICO 1", cnpj: "11222333000100", responsible: A };
const C2: Client = { id: "client-2", name: "CLIENTE SINTETICO 2", cnpj: "00000000000000", responsible: null };
const C3: Client = { id: "client-3", name: "CLIENTE SINTETICO 3", cnpj: "00000000000000", responsible: BOSS };
const CREATED = { id: "client-4", name: "CLIENTE SINTETICO 4", cnpj: "11222333000100" };
const TYPED_CNPJ = "11.222.333/0001-00";

const EMPTY = "Nenhum cliente cadastrado ainda. Cadastre um cliente para começar.";
const LOADING = "Carregando os clientes…";
const NETWORK = "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo.";
const EXPIRED = "Sua sessão terminou. Entre de novo.";
const ONLY_MANAGER = "Só o chefe do escritório pode fazer isso.";
const CREATED_NOTICE = "Cliente cadastrado. Ele ainda não tem responsável.";
const CHOOSE = "Escolha uma pessoa";

interface Call {
  method: string;
  path: string;
  body?: unknown;
}
interface State {
  clients: Client[];
}
type Handle = (call: Call, state: State) => Response | Promise<Response> | undefined;
interface Options {
  identity?: object;
  clients?: Client[];
  handle?: Handle;
}

function open({ identity = CHEFE, clients = [C1, C2], handle }: Options = {}) {
  const state: State = { clients: structuredClone(clients) };
  const calls: Call[] = [];
  const fetch = async (request: Request) => {
    const path = new URL(request.url).pathname;
    const call: Call = { method: request.method, path };
    if (request.method === "POST" || request.method === "PUT") call.body = await request.json();
    calls.push(call);
    const forced = handle?.(call, state);
    if (forced) return forced;
    if (call.method === "GET" && path === "/api/v1/session") return Response.json(identity);
    if (call.method === "GET" && path === "/api/v1/clients") return Response.json(state.clients);
    if (call.method === "GET" && path === "/api/v1/accountants") return Response.json(PESSOAS);
    throw new Error(`Unexpected request: ${call.method} ${path}`);
  };
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch });
  const history = createMemoryHistory({ initialEntries: ["/chefe"] });
  const router = createAppRouter({ history, apiClient });
  render(<RouterProvider router={router} />);
  const sent = (method: string, path: string) => calls.filter((c) => c.method === method && c.path === path);
  return { router, calls, sent, state };
}

function problem(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", title: "Pedido recusado", status, detail },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

function deferred() {
  let resolve!: (response: Response) => void;
  const promise = new Promise<Response>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

const settle = () => new Promise((done) => setTimeout(done, 30));

/** The API of a successful registration, keeping the new client in the list. */
const registers: Handle = (call, state) => {
  if (call.method !== "POST" || call.path !== "/api/v1/clients") return undefined;
  state.clients = [...state.clients, { ...CREATED, responsible: null }];
  return Response.json(CREATED, { status: 201 });
};

/** The API of a successful assignment (POST) or change (PUT). */
const assigns: Handle = (call, state) => {
  const match = /^\/api\/v1\/clients\/([^/]+)\/assignment$/.exec(call.path);
  if (!match) return undefined;
  const memberId = (call.body as { member_id: string }).member_id;
  const person = [BOSS, A, B].find((p) => p.id === memberId) ?? null;
  state.clients = state.clients.map((c) => (c.id === match[1] ? { ...c, responsible: person } : c));
  return Response.json({ responsible: person }, { status: call.method === "POST" ? 201 : 200 });
};

const both: Handle = (call, state) => registers(call, state) ?? assigns(call, state);

const button = (name: string) => screen.getByRole("button", { name });
const findButton = (name: string) => screen.findByRole("button", { name });
const findTable = () => screen.findByRole("table", { name: "Clientes do escritório" });
const dialogNamed = (name: string) => screen.getByRole("dialog", { name });
const rowOf = (name: string) => screen.getByRole("link", { name }).closest("tr") as HTMLTableRowElement;
const assignmentCalls = (calls: Call[]) => calls.filter((c) => c.path.endsWith("/assignment"));
const pageStatus = (text: string) =>
  screen.queryAllByRole("status").find((el) => !el.closest("dialog") && el.textContent?.includes(text));

async function findPageStatus(text: string) {
  await vi.waitFor(() => expect(pageStatus(text)).toBeTruthy());
  return pageStatus(text) as HTMLElement;
}

async function openNewClient() {
  fireEvent.click(await findButton("Cadastrar cliente"));
  return dialogNamed("Cadastrar cliente");
}

function typeClient(dialog: HTMLElement, name: string, cnpj: string) {
  fireEvent.change(within(dialog).getByLabelText("Nome do cliente"), { target: { value: name } });
  fireEvent.change(within(dialog).getByLabelText("CNPJ"), { target: { value: cnpj } });
}

function save(dialog: HTMLElement) {
  fireEvent.click(within(dialog).getByRole("button", { name: "Salvar cliente" }));
}

const fieldValue = (dialog: HTMLElement, label: string) =>
  (within(dialog).getByLabelText(label) as HTMLInputElement).value;

async function findSelect(dialog: HTMLElement, label: string) {
  return (await within(dialog).findByRole("combobox", { name: label })) as HTMLSelectElement;
}

const optionTexts = (select: HTMLSelectElement) => Array.from(select.options, (o) => o.textContent);

function choose(select: HTMLSelectElement, text: string) {
  const option = Array.from(select.options).find((o) => o.textContent === text);
  if (!option) throw new Error(`No option ${text}`);
  fireEvent.change(select, { target: { value: option.value } });
}

const dialogButton = (dialog: HTMLElement, name: string) =>
  within(dialog).getByRole("button", { name }) as HTMLButtonElement;

/** Opens the change dialog of a client and picks a person. */
async function startChange(clientName: string, personText: string) {
  fireEvent.click(await findButton(`Trocar responsável: ${clientName}`));
  const dialog = dialogNamed("Trocar responsável");
  const select = await findSelect(dialog, "Novo responsável");
  choose(select, personText);
  fireEvent.click(dialogButton(dialog, "Continuar"));
  return dialog;
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("c1 lista do chefe com CNPJ, responsável e ação", () => {
  test("loading, then the table with one action per row and no people request", async () => {
    const pending = deferred();
    const { sent } = open({
      handle: (call) => (call.path === "/api/v1/clients" ? pending.promise : undefined),
    });
    expect((await screen.findByRole("status")).textContent).toBe(LOADING);
    pending.resolve(Response.json([C1, C2, C3]));

    const table = await findTable();
    await findButton("Cadastrar cliente");
    expect(screen.queryByText(LOADING)).toBeNull();
    expect(
      within(table)
        .getAllByRole("columnheader")
        .map((th) => th.textContent),
    ).toEqual(["Cliente", "CNPJ", "Responsável", expect.stringMatching(/^Situação de \d{2}\/\d{4}$/), "Ação"]);

    const first = rowOf(C1.name);
    expect(screen.getByRole("link", { name: C1.name }).getAttribute("href")).toBe("/contador/clientes/client-1");
    expect(within(first).getByText("11.222.333/0001-00")).toBeTruthy();
    expect(within(first).getByText("Contador Teste A")).toBeTruthy();
    const change = within(first).getByRole("button", { name: "Trocar responsável: CLIENTE SINTETICO 1" });
    expect(change.textContent).toBe("Trocar responsável");

    const second = rowOf(C2.name);
    expect(within(second).getByText("00.000.000/0000-00")).toBeTruthy();
    expect(within(second).getByText("Sem responsável")).toBeTruthy();
    const assign = within(second).getByRole("button", { name: "Atribuir: CLIENTE SINTETICO 2" });
    expect(assign.textContent).toBe("Atribuir");

    expect(within(rowOf(C3.name)).getByText("Chefe Teste (você)")).toBeTruthy();
    expect(sent("GET", "/api/v1/accountants")).toHaveLength(0);
  });

  test("empty list: the sentence, one registration button and no table", async () => {
    open({ clients: [] });
    expect(await screen.findByText(EMPTY)).toBeTruthy();
    await findButton("Cadastrar cliente");
    expect(screen.getAllByRole("button", { name: "Cadastrar cliente" })).toHaveLength(1);
    expect(screen.queryByRole("table")).toBeNull();
  });

  test("network failure: the message and no loading text", async () => {
    open({
      handle: (call) => {
        if (call.path === "/api/v1/clients") throw new TypeError("offline");
        return undefined;
      },
    });
    expect((await screen.findByRole("alert")).textContent).toBe(NETWORK);
    expect(screen.queryByText(LOADING)).toBeNull();
  });
});

describe("c2 cadastro sem atribuir, com Atribuir agora", () => {
  test("saves name and CNPJ as typed and offers to assign", async () => {
    const { calls, sent } = open({ clients: [], handle: registers });
    const dialog = await openNewClient();
    const name = within(dialog).getByLabelText("Nome do cliente");
    expect(document.activeElement).toBe(name);
    expect(within(dialog).getAllByRole("textbox")).toHaveLength(2);
    expect(within(dialog).getByRole("textbox", { name: "CNPJ" })).toBeTruthy();
    expect(within(dialog).queryByRole("combobox")).toBeNull();
    for (const label of ["Salvar cliente", "Cancelar", "Fechar"]) expect(dialogButton(dialog, label)).toBeTruthy();

    typeClient(dialog, CREATED.name, TYPED_CNPJ);
    save(dialog);

    const notice = await findPageStatus(CREATED_NOTICE);
    expect(within(notice).getByRole("button", { name: "Atribuir agora" })).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(sent("POST", "/api/v1/clients")).toEqual([
      { method: "POST", path: "/api/v1/clients", body: { name: CREATED.name, cnpj: TYPED_CNPJ } },
    ]);
    await screen.findByRole("link", { name: CREATED.name });
    expect(within(rowOf(CREATED.name)).getByText("Sem responsável")).toBeTruthy();
    expect(calls.filter((c) => c.path.includes("/accountants") || c.path.includes("/assignment"))).toHaveLength(0);
  });

  test("Esc closes without saving and the focus goes back to the button", async () => {
    const { sent } = open({ clients: [] });
    const dialog = await openNewClient();
    fireEvent.keyDown(within(dialog).getByLabelText("CNPJ"), { key: "Escape" });
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(sent("POST", "/api/v1/clients")).toHaveLength(0);
    await vi.waitFor(() => expect(document.activeElement).toBe(button("Cadastrar cliente")));
  });

  test("Cancelar, Fechar and a click outside close it, and it reopens empty", async () => {
    const { sent } = open({ clients: [] });
    const closers: Array<(dialog: HTMLElement) => void> = [
      (dialog) => fireEvent.click(dialogButton(dialog, "Cancelar")),
      (dialog) => fireEvent.click(dialogButton(dialog, "Fechar")),
      (dialog) => fireEvent.click(dialog),
    ];
    for (const close of closers) {
      const dialog = await openNewClient();
      expect(fieldValue(dialog, "Nome do cliente")).toBe("");
      expect(fieldValue(dialog, "CNPJ")).toBe("");
      typeClient(dialog, CREATED.name, TYPED_CNPJ);
      close(dialog);
      expect(screen.queryByRole("dialog")).toBeNull();
    }
    const dialog = await openNewClient();
    expect(fieldValue(dialog, "Nome do cliente")).toBe("");
    expect(sent("POST", "/api/v1/clients")).toHaveLength(0);
  });

  test("while saving it stays open and does not send twice", async () => {
    const pending = deferred();
    const { sent } = open({
      clients: [],
      handle: (call) => (call.method === "POST" ? pending.promise : undefined),
    });
    const dialog = await openNewClient();
    typeClient(dialog, CREATED.name, TYPED_CNPJ);
    save(dialog);
    await vi.waitFor(() => expect(sent("POST", "/api/v1/clients")).toHaveLength(1));
    save(dialog);
    fireEvent.submit(dialog.querySelector("form") as HTMLFormElement);
    fireEvent.keyDown(within(dialog).getByLabelText("CNPJ"), { key: "Escape" });
    fireEvent.click(dialogButton(dialog, "Cancelar"));
    fireEvent.click(dialogButton(dialog, "Fechar"));
    fireEvent.click(dialog);
    await settle();
    expect(screen.queryByRole("dialog")).toBeTruthy();
    expect(sent("POST", "/api/v1/clients")).toHaveLength(1);
    pending.resolve(Response.json(CREATED, { status: 201 }));
    await findPageStatus(CREATED_NOTICE);
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

describe("c3 recusa do cadastro como a API mandou, sem validação no front", () => {
  test.each([
    [422, "O CNPJ informado não é válido. Confira os números."],
    [409, "Este CNPJ já está cadastrado no seu escritório."],
    [403, ONLY_MANAGER],
  ])("%i keeps the dialog, the fields and shows the detail", async (status, detail) => {
    open({ clients: [], handle: (call) => (call.method === "POST" ? problem(status, detail) : undefined) });
    const dialog = await openNewClient();
    typeClient(dialog, CREATED.name, TYPED_CNPJ);
    save(dialog);
    expect((await within(dialog).findByRole("alert")).textContent).toBe(detail);
    expect(screen.getByRole("dialog", { name: "Cadastrar cliente" })).toBe(dialog);
    expect(fieldValue(dialog, "Nome do cliente")).toBe(CREATED.name);
    expect(fieldValue(dialog, "CNPJ")).toBe(TYPED_CNPJ);
    expect(pageStatus(CREATED_NOTICE)).toBeUndefined();
  });

  test("empty form is sent as it is and the API message is shown", async () => {
    const { sent } = open({
      clients: [],
      handle: (call) => (call.method === "POST" ? problem(422, "Informe o nome do cliente.") : undefined),
    });
    const dialog = await openNewClient();
    save(dialog);
    expect((await within(dialog).findByRole("alert")).textContent).toBe("Informe o nome do cliente.");
    expect(sent("POST", "/api/v1/clients")[0]?.body).toEqual({ name: "", cnpj: "" });
  });

  test("network failure is shown inside the dialog and saving can be tried again", async () => {
    let attempts = 0;
    open({
      clients: [],
      handle: (call, state) => {
        if (call.method !== "POST") return undefined;
        attempts += 1;
        if (attempts === 1) throw new TypeError("offline");
        return registers(call, state);
      },
    });
    const dialog = await openNewClient();
    typeClient(dialog, CREATED.name, TYPED_CNPJ);
    save(dialog);
    expect((await within(dialog).findByRole("alert")).textContent).toBe(NETWORK);
    save(dialog);
    await findPageStatus(CREATED_NOTICE);
    expect(screen.queryByRole("alert")).toBeNull();
  });
});

describe("c4 atribuição, com as pessoas buscadas só ao abrir o diálogo", () => {
  test("lists the people in the API order and assigns with POST", async () => {
    const { calls, sent } = open({ handle: assigns });
    const trigger = await findButton("Atribuir: CLIENTE SINTETICO 2");
    expect(sent("GET", "/api/v1/accountants")).toHaveLength(0);
    fireEvent.click(trigger);
    const dialog = dialogNamed("Atribuir responsável");
    expect(within(dialog).getByText("Cliente: CLIENTE SINTETICO 2")).toBeTruthy();
    const select = await findSelect(dialog, "Responsável");
    expect(sent("GET", "/api/v1/accountants")).toHaveLength(1);
    expect(optionTexts(select)).toEqual([
      CHOOSE,
      "Chefe Teste (você)",
      "Contador Teste A",
      "Contador Teste B · convite pendente",
    ]);
    const main = dialogButton(dialog, "Atribuir responsável");
    expect(main.disabled).toBe(true);
    choose(select, "Contador Teste A");
    expect(main.disabled).toBe(false);
    fireEvent.click(main);

    const notice = await findPageStatus("Responsável atribuído.");
    expect(notice.textContent).toBe("Responsável atribuído.");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(assignmentCalls(calls)).toEqual([
      { method: "POST", path: "/api/v1/clients/client-2/assignment", body: { member_id: "member-2" } },
    ]);
    const change = await findButton("Trocar responsável: CLIENTE SINTETICO 2");
    expect(within(rowOf(C2.name)).getByText("Contador Teste A")).toBeTruthy();
    expect(sent("GET", "/api/v1/accountants")).toHaveLength(1);
    await vi.waitFor(() => expect(document.activeElement).toBe(change));
  });

  test("Atribuir agora opens the dialog for the new client and drops the notice", async () => {
    const { calls } = open({ clients: [], handle: both });
    const form = await openNewClient();
    typeClient(form, CREATED.name, TYPED_CNPJ);
    save(form);
    fireEvent.click(await findButton("Atribuir agora"));
    const dialog = dialogNamed("Atribuir responsável");
    expect(within(dialog).getByText("Cliente: CLIENTE SINTETICO 4")).toBeTruthy();
    expect(screen.queryByText(CREATED_NOTICE)).toBeNull();
    choose(await findSelect(dialog, "Responsável"), "Contador Teste A");
    fireEvent.click(dialogButton(dialog, "Atribuir responsável"));
    await findPageStatus("Responsável atribuído.");
    expect(assignmentCalls(calls)).toEqual([
      { method: "POST", path: "/api/v1/clients/client-4/assignment", body: { member_id: "member-2" } },
    ]);
    await vi.waitFor(() => expect(document.activeElement).toBe(button("Cadastrar cliente")));
  });

  test("expired and missing invitations are named after the person", async () => {
    const people = [
      { ...PESSOAS[1], status: "convite_vencido" },
      { ...PESSOAS[2], status: "sem_convite" },
    ];
    open({ handle: (call) => (call.path === "/api/v1/accountants" ? Response.json(people) : undefined) });
    fireEvent.click(await findButton("Atribuir: CLIENTE SINTETICO 2"));
    const select = await findSelect(dialogNamed("Atribuir responsável"), "Responsável");
    expect(optionTexts(select)).toEqual([
      CHOOSE,
      "Contador Teste A · convite vencido",
      "Contador Teste B · sem convite",
    ]);
  });

  test("an answer about people that arrives after closing is ignored", async () => {
    const pending = deferred();
    const { router } = open({
      handle: (call) => (call.path === "/api/v1/accountants" ? pending.promise : undefined),
    });
    fireEvent.click(await findButton("Atribuir: CLIENTE SINTETICO 2"));
    const dialog = dialogNamed("Atribuir responsável");
    expect(within(dialog).getByRole("status").textContent).toBe("Carregando as pessoas do escritório…");
    fireEvent.click(dialogButton(dialog, "Cancelar"));
    pending.resolve(problem(401, EXPIRED));
    await settle();
    expect(router.state.location.pathname).toBe("/chefe");
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  test("after saving, the old list stays while the new one is on the way", async () => {
    const reload = deferred();
    let loads = 0;
    open({
      handle: (call, state) => {
        if (call.method === "GET" && call.path === "/api/v1/clients") {
          loads += 1;
          return loads === 2 ? reload.promise : undefined;
        }
        return assigns(call, state);
      },
    });
    fireEvent.click(await findButton("Atribuir: CLIENTE SINTETICO 2"));
    const dialog = dialogNamed("Atribuir responsável");
    choose(await findSelect(dialog, "Responsável"), "Contador Teste A");
    fireEvent.click(dialogButton(dialog, "Atribuir responsável"));
    await findPageStatus("Responsável atribuído.");
    await vi.waitFor(() => expect(loads).toBe(2));
    expect(screen.getByRole("table")).toBeTruthy();
    expect(screen.queryByText(LOADING)).toBeNull();
    reload.resolve(Response.json([C1, { ...C2, responsible: A }]));
    expect(await findButton("Trocar responsável: CLIENTE SINTETICO 2")).toBeTruthy();
  });
});

describe("c5 troca em dois passos, afirmando só o que a ACE-04 prova", () => {
  test("choose, confirm, go back and confirm with PUT", async () => {
    const { calls } = open({ handle: assigns });
    fireEvent.click(await findButton("Trocar responsável: CLIENTE SINTETICO 1"));
    const dialog = dialogNamed("Trocar responsável");
    expect(within(dialog).getByText("Cliente: CLIENTE SINTETICO 1")).toBeTruthy();
    expect(within(dialog).getByText("Responsável atual: Contador Teste A")).toBeTruthy();
    const select = await findSelect(dialog, "Novo responsável");
    expect(optionTexts(select)).toEqual([CHOOSE, "Chefe Teste (você)", "Contador Teste B · convite pendente"]);
    expect(dialogButton(dialog, "Continuar").disabled).toBe(true);

    choose(select, "Contador Teste B · convite pendente");
    fireEvent.click(dialogButton(dialog, "Continuar"));
    expect(assignmentCalls(calls)).toHaveLength(0);
    for (const line of [
      "Confira antes de confirmar.",
      "Novo responsável: Contador Teste B",
      "Contador Teste A perde o acesso a este cliente na hora, mesmo que já esteja no sistema.",
      "Contador Teste B passa a ter acesso a este cliente na hora.",
      "O nome e o CNPJ do cliente não mudam.",
    ]) {
      expect(within(dialog).getByText(line)).toBeTruthy();
    }
    expect(dialogButton(dialog, "Confirmar a troca")).toBeTruthy();
    // A second Enter must not confirm: the focus is not on the confirm button.
    expect(document.activeElement).not.toBe(dialogButton(dialog, "Confirmar a troca"));
    expect(dialog.contains(document.activeElement)).toBe(true);

    fireEvent.click(dialogButton(dialog, "Voltar"));
    const again = await findSelect(dialog, "Novo responsável");
    expect(again.value).toBe("member-3");
    expect(assignmentCalls(calls)).toHaveLength(0);

    fireEvent.click(dialogButton(dialog, "Continuar"));
    fireEvent.click(dialogButton(dialog, "Confirmar a troca"));
    const notice = await findPageStatus("Responsável trocado.");
    expect(notice.textContent).toBe("Responsável trocado.");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(assignmentCalls(calls)).toEqual([
      { method: "PUT", path: "/api/v1/clients/client-1/assignment", body: { member_id: "member-3" } },
    ]);
    await vi.waitFor(() => expect(within(rowOf(C1.name)).getByText("Contador Teste B")).toBeTruthy());
  });

  test("the manager taking over is told they gain access", async () => {
    open();
    const dialog = await startChange(C1.name, "Chefe Teste (você)");
    expect(within(dialog).getByText("Novo responsável: Chefe Teste (você)")).toBeTruthy();
    expect(within(dialog).getByText("Você passa a ter acesso a este cliente na hora.")).toBeTruthy();
  });

  test("the manager handing over is told they stop opening the client", async () => {
    open({ clients: [C3] });
    const dialog = await startChange(C3.name, "Contador Teste A");
    expect(
      within(dialog).getByText("Você deixa de abrir este cliente na hora. Ele continua na lista do escritório."),
    ).toBeTruthy();
  });

  test("with nobody else to choose, it says so and cannot continue", async () => {
    open({
      clients: [C3],
      handle: (call) => (call.path === "/api/v1/accountants" ? Response.json([PESSOAS[0]]) : undefined),
    });
    fireEvent.click(await findButton("Trocar responsável: CLIENTE SINTETICO 3"));
    const dialog = dialogNamed("Trocar responsável");
    expect(
      await within(dialog).findByText(
        "Não há outra pessoa para escolher. Cadastre um contador antes de trocar o responsável.",
      ),
    ).toBeTruthy();
    expect(within(dialog).queryByRole("combobox")).toBeNull();
    expect(dialogButton(dialog, "Continuar").disabled).toBe(true);
  });

  test("while confirming it stays open and sends one PUT", async () => {
    const pending = deferred();
    const { calls } = open({ handle: (call) => (call.method === "PUT" ? pending.promise : undefined) });
    const dialog = await startChange(C1.name, "Chefe Teste (você)");
    const confirm = dialogButton(dialog, "Confirmar a troca");
    fireEvent.click(confirm);
    fireEvent.click(confirm);
    await vi.waitFor(() => expect(assignmentCalls(calls)).toHaveLength(1));
    fireEvent.keyDown(dialog, { key: "Escape" });
    fireEvent.click(dialogButton(dialog, "Fechar"));
    fireEvent.click(dialog);
    await settle();
    expect(screen.queryByRole("dialog")).toBeTruthy();
    expect(assignmentCalls(calls)).toHaveLength(1);
    pending.resolve(Response.json({ responsible: BOSS }));
    await findPageStatus("Responsável trocado.");
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

describe("c6 papel, recusas da atribuição e sessão vencida", () => {
  test("an accountant sees the list without any action", async () => {
    const { sent } = open({ identity: CONTADOR, clients: [C1] });
    // "(você)" only appears after GET /session answered.
    expect(await screen.findByText("Contador Teste A (você)")).toBeTruthy();
    expect(screen.getByRole("link", { name: C1.name })).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Cadastrar cliente" })).toBeNull();
    expect(screen.queryByRole("button", { name: /^Atribuir/ })).toBeNull();
    expect(screen.queryByRole("button", { name: /^Trocar responsável/ })).toBeNull();
    expect(screen.queryByRole("columnheader", { name: "Ação" })).toBeNull();
    expect(sent("GET", "/api/v1/accountants")).toHaveLength(0);
  });

  test("without knowing the role, no action is offered", async () => {
    const { sent } = open({
      handle: (call) => (call.path === "/api/v1/session" ? problem(500, "Erro sintético.") : undefined),
    });
    await findTable();
    await vi.waitFor(() => expect(sent("GET", "/api/v1/session")).toHaveLength(1));
    await settle();
    expect(screen.queryByRole("button", { name: "Cadastrar cliente" })).toBeNull();
    expect(screen.queryByRole("button", { name: /^(Atribuir|Trocar)/ })).toBeNull();
    expect(screen.queryByRole("columnheader", { name: "Ação" })).toBeNull();
  });

  test.each([
    [409, "Este cliente já tem um responsável. Use a reatribuição.", true],
    [404, "Você não tem acesso a este cliente.", true],
    [404, "Responsável não encontrado no seu escritório.", true],
    [403, ONLY_MANAGER, false],
  ])("assignment refused with %i: %s", async (status, detail, reloads) => {
    const { sent } = open({ handle: (call) => (call.method === "POST" ? problem(status, detail) : undefined) });
    fireEvent.click(await findButton("Atribuir: CLIENTE SINTETICO 2"));
    const dialog = dialogNamed("Atribuir responsável");
    choose(await findSelect(dialog, "Responsável"), "Contador Teste A");
    const loads = sent("GET", "/api/v1/clients").length;
    fireEvent.click(dialogButton(dialog, "Atribuir responsável"));
    expect((await within(dialog).findByRole("alert")).textContent).toBe(detail);
    expect(screen.getByRole("dialog", { name: "Atribuir responsável" })).toBe(dialog);
    expect(screen.queryByText("Responsável atribuído.")).toBeNull();
    if (reloads) await vi.waitFor(() => expect(sent("GET", "/api/v1/clients")).toHaveLength(loads + 1));
  });

  test("change refused with 409 stays on the dialog and reloads the list", async () => {
    const detail = "Este cliente ainda não tem responsável. Faça a primeira atribuição.";
    const { sent } = open({ handle: (call) => (call.method === "PUT" ? problem(409, detail) : undefined) });
    const dialog = await startChange(C1.name, "Chefe Teste (você)");
    const loads = sent("GET", "/api/v1/clients").length;
    fireEvent.click(dialogButton(dialog, "Confirmar a troca"));
    expect((await within(dialog).findByRole("alert")).textContent).toBe(detail);
    expect(screen.queryByText("Responsável trocado.")).toBeNull();
    await vi.waitFor(() => expect(sent("GET", "/api/v1/clients")).toHaveLength(loads + 1));
  });

  test("people refused with 403: the message and no field", async () => {
    open({ handle: (call) => (call.path === "/api/v1/accountants" ? problem(403, ONLY_MANAGER) : undefined) });
    fireEvent.click(await findButton("Atribuir: CLIENTE SINTETICO 2"));
    const dialog = dialogNamed("Atribuir responsável");
    expect((await within(dialog).findByRole("alert")).textContent).toBe(ONLY_MANAGER);
    expect(within(dialog).queryByRole("combobox")).toBeNull();
    expect(within(dialog).queryByRole("status")).toBeNull();
  });

  async function expectSignIn(router: ReturnType<typeof open>["router"]) {
    await vi.waitFor(() => expect(router.state.location.pathname).toBe("/entrar"));
    expect(await screen.findByText(EXPIRED)).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
  }

  test("session over when loading the list", async () => {
    const { router } = open({
      handle: (call) => (call.path === "/api/v1/clients" ? problem(401, EXPIRED) : undefined),
    });
    await expectSignIn(router);
  });

  test("session over when registering", async () => {
    const { router } = open({ handle: (call) => (call.method === "POST" ? problem(401, EXPIRED) : undefined) });
    const dialog = await openNewClient();
    save(dialog);
    await expectSignIn(router);
  });

  test("session over when fetching the people", async () => {
    const { router } = open({
      handle: (call) => (call.path === "/api/v1/accountants" ? problem(401, EXPIRED) : undefined),
    });
    fireEvent.click(await findButton("Atribuir: CLIENTE SINTETICO 2"));
    await expectSignIn(router);
  });

  test("session over when assigning", async () => {
    const { router } = open({ handle: (call) => (call.method === "POST" ? problem(401, EXPIRED) : undefined) });
    fireEvent.click(await findButton("Atribuir: CLIENTE SINTETICO 2"));
    const dialog = dialogNamed("Atribuir responsável");
    choose(await findSelect(dialog, "Responsável"), "Contador Teste A");
    fireEvent.click(dialogButton(dialog, "Atribuir responsável"));
    await expectSignIn(router);
  });

  test("session over when confirming a change", async () => {
    const { router } = open({ handle: (call) => (call.method === "PUT" ? problem(401, EXPIRED) : undefined) });
    const dialog = await startChange(C1.name, "Chefe Teste (você)");
    fireEvent.click(dialogButton(dialog, "Confirmar a troca"));
    await expectSignIn(router);
  });
});
