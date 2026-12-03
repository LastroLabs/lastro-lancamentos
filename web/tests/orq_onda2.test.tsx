// @vitest-environment jsdom
/**
 * ORQ-TELAS, wave 2: the team tab and the accountant invitation. Each `describe` is one criterion
 * of planos/ORQ-TELAS/onda-2/plan.md. Fake API and synthetic data only.
 */
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import type { components } from "../src/api/schema";
import { createAppRouter } from "../src/router";

type Person = components["schemas"]["PersonResponse"];

const CHEFE = {
  username: "chefe_1",
  name: "Chefe Teste",
  role: "manager",
  firm_id: "firm-1",
  firm_name: "ESCRITORIO SINTETICO",
};
const CONTADOR = { ...CHEFE, username: "contador_a", name: "Contador Teste A", role: "accountant" };

function person(id: string, name: string, username: string, status: Person["status"]): Person {
  const role = id === "member-1" ? "manager" : "accountant";
  return { id, name, username, role, status };
}

const BOSS = person("member-1", "Chefe Teste", "chefe_1", "ativo");
const A = person("member-2", "Contador Teste A", "contador_a", "ativo");
const B = person("member-3", "Contador Teste B", "contador_b", "convite_pendente");
const C = person("member-4", "Contador Teste C", "contador_c", "convite_vencido");
const D = person("member-5", "Contador Teste D", "contador_d", "sem_convite");
const E = person("member-6", "Contador Teste E", "contador_e", "convite_pendente");
const TEAM = [BOSS, A, B, C, D];

const SECRET = "codigo-teste";
const INVITE = { invitation_code: SECRET, invitation_path: `/convite/${SECRET}`, expires_at: "2026-12-05T17:30:00Z" };
const ADDRESS = () => `${window.location.origin}/convite/${SECRET}`;

const TABLE = "Equipe do escritório";
const LOADING = "Carregando a equipe…";
const ONLY_BOSS = "Nenhum contador ainda. Cadastre um contador para dividir os clientes.";
const NETWORK = "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo.";
const EXPIRED = "Sua sessão terminou. Entre de novo.";
const ONLY_MANAGER = "Só o chefe do escritório pode fazer isso.";
const ONCE = "Copie o link agora. Ele não aparece de novo.";
const REPLACED = "Um link anterior desta pessoa não vale mais.";
const COPY_FAILED = "Não foi possível copiar o link. Selecione o endereço e copie manualmente.";
const CANCELLED = "Convite cancelado. O link não vale mais.";
const NOT_FOUND = "Contador não encontrado no seu escritório.";
const ALREADY = "Este contador já criou a senha.";
const MISMATCH = "As duas senhas não são iguais. Digite de novo.";
const DEAD = "Este convite não vale mais. Peça um novo ao chefe do escritório.";
const RETRY = "Se você digitou o usuário errado, abra o link do convite de novo.";
const CREATED_PASSWORD = "Senha criada. Agora é só entrar.";

interface Call {
  method: string;
  path: string;
  body?: unknown;
}
interface State {
  people: Person[];
}
type Handle = (call: Call, state: State) => Response | Promise<Response> | undefined;
interface Options {
  at?: string;
  identity?: object;
  people?: Person[];
  handle?: Handle;
}

function open({ at = "/chefe/equipe", identity = CHEFE, people = TEAM, handle }: Options = {}) {
  const state: State = { people: structuredClone(people) };
  const calls: Call[] = [];
  const fetch = async (request: Request) => {
    const path = new URL(request.url).pathname;
    const call: Call = { method: request.method, path };
    const text = await request.text();
    if (text) call.body = JSON.parse(text);
    calls.push(call);
    const forced = handle?.(call, state);
    if (forced) return forced;
    if (call.method === "GET" && path === "/api/v1/session") return Response.json(identity);
    if (call.method === "GET" && path === "/api/v1/clients") return Response.json([]);
    if (call.method === "GET" && path === "/api/v1/accountants") return Response.json(state.people);
    throw new Error(`Unexpected request: ${call.method} ${path}`);
  };
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch });
  const history = createMemoryHistory({ initialEntries: [at] });
  const router = createAppRouter({ history, apiClient });
  render(<RouterProvider router={router} />);
  const sent = (method: string, path: string) => calls.filter((c) => c.method === method && c.path === path);
  const writes = () => calls.filter((c) => c.method !== "GET");
  const loads = () => sent("GET", "/api/v1/accountants").length;
  return { router, history, calls, sent, writes, loads, state };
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

/** The successful API of the team: registration, new invitation and cancellation, keeping state. */
const api: Handle = (call, state) => {
  if (call.method === "POST" && call.path === "/api/v1/accountants") {
    state.people = [...state.people, E];
    return Response.json({ ...E, ...INVITE }, { status: 201 });
  }
  const match = /^\/api\/v1\/accountants\/([^/]+)\/invitation$/.exec(call.path);
  if (!match) return undefined;
  const target = state.people.find((p) => p.id === match[1]);
  if (!target) return problem(404, NOT_FOUND);
  const status = call.method === "POST" ? "convite_pendente" : "sem_convite";
  state.people = state.people.map((p) => (p.id === target.id ? { ...p, status } : p));
  if (call.method === "DELETE") return new Response(null, { status: 204 });
  return Response.json({ ...target, status, ...INVITE }, { status: 201 });
};

const button = (name: string) => screen.getByRole("button", { name }) as HTMLButtonElement;
const findButton = async (name: string) => (await screen.findByRole("button", { name })) as HTMLButtonElement;
const findTable = () => screen.findByRole("table", { name: TABLE });
const rowOf = (username: string) =>
  within(screen.getByRole("table", { name: TABLE }))
    .getByText(username)
    .closest("tr") as HTMLTableRowElement;
const panelOf = (name: string) => screen.findByRole("region", { name: `Convite de ${name}` });
const panels = () => screen.queryAllByRole("region", { name: /^Convite de / });
const dialogNamed = (name: string) => screen.getByRole("dialog", { name });
const inDialog = (dialog: HTMLElement, name: string) =>
  within(dialog).getByRole("button", { name }) as HTMLButtonElement;
const input = (scope: HTMLElement, label: string) => within(scope).getByLabelText(label) as HTMLInputElement;
const type = (scope: HTMLElement, label: string, value: string) =>
  fireEvent.change(input(scope, label), { target: { value } });
const statusWith = (scope: HTMLElement, text: string) =>
  within(scope)
    .queryAllByRole("status")
    .find((el) => el.textContent === text);

async function openNewAccountant() {
  fireEvent.click(await findButton("Cadastrar contador"));
  return dialogNamed("Cadastrar contador");
}

function register(dialog: HTMLElement, name = E.name, username = E.username) {
  type(dialog, "Nome do contador", name);
  type(dialog, "Usuário de entrada", username);
  fireEvent.click(inDialog(dialog, "Salvar e gerar convite"));
}

async function registerAndGetPanel() {
  register(await openNewAccountant());
  return panelOf(E.name);
}

/** Every place where the secret must not be: storage and the address and state of the history. */
function expectNoSecretOutsideScreen(router: ReturnType<typeof open>["router"]) {
  expect(JSON.stringify({ ...localStorage })).not.toContain(SECRET);
  expect(JSON.stringify({ ...sessionStorage })).not.toContain(SECRET);
  const { href, state } = router.state.location;
  expect(JSON.stringify({ href, state })).not.toContain(SECRET);
}

function expectNoSecretOnScreen() {
  expect(document.body.textContent).not.toContain(SECRET);
  for (const field of Array.from(document.querySelectorAll("input"))) expect(field.value).not.toContain(SECRET);
  expect(document.body.innerHTML).not.toContain(SECRET);
}

function setClipboard(value: unknown) {
  Object.defineProperty(navigator, "clipboard", { configurable: true, value });
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  Reflect.deleteProperty(navigator, "clipboard");
});

describe("c1 o chefe vê a equipe com a situação e as ações de cada pessoa", () => {
  test("from /chefe, the Equipe tab shows the loading text and then the table", async () => {
    const pending = deferred();
    const { router } = open({
      at: "/chefe",
      handle: (call) => (call.path === "/api/v1/accountants" ? pending.promise : undefined),
    });
    fireEvent.click(await screen.findByRole("link", { name: "Equipe" }));
    expect((await screen.findByText(LOADING)).getAttribute("role")).toBe("status");
    expect(router.state.location.pathname).toBe("/chefe/equipe");
    pending.resolve(Response.json(TEAM));
    const table = await findTable();
    expect(screen.queryByText(LOADING)).toBeNull();
    await findButton("Cadastrar contador");
    expect(screen.getByRole("link", { name: "Equipe" }).getAttribute("aria-current")).toBe("page");
    expect(screen.getByRole("link", { name: "Clientes do escritório" }).getAttribute("aria-current")).toBeNull();
    expect(screen.getByRole("link", { name: "Seus clientes" }).getAttribute("aria-current")).toBeNull();
    expect(screen.getByRole("heading", { level: 1, name: "Área do chefe" })).toBeTruthy();
    expect(
      within(table)
        .getAllByRole("columnheader")
        .map((th) => th.textContent),
    ).toEqual(["Nome", "Usuário", "Papel", "Situação", "Ação"]);
  });

  test("each row with name, username, role, status in words and its own actions", async () => {
    const { writes } = open();
    await findButton("Cadastrar contador");
    await findTable();
    const cells = (username: string) =>
      Array.from(rowOf(username).querySelectorAll("td"))
        .slice(0, 4)
        .map((td) => td.textContent);
    const actions = (username: string) =>
      within(rowOf(username))
        .queryAllByRole("button")
        .map((b) => [b.getAttribute("aria-label"), b.textContent]);

    await vi.waitFor(() => expect(cells("chefe_1")).toEqual(["Chefe Teste (você)", "chefe_1", "Chefe", "Ativo"]));
    expect(actions("chefe_1")).toEqual([]);
    expect(cells("contador_a")).toEqual(["Contador Teste A", "contador_a", "Contador", "Ativo"]);
    expect(actions("contador_a")).toEqual([]);
    expect(cells("contador_b")).toEqual(["Contador Teste B", "contador_b", "Contador", "Convite pendente"]);
    expect(actions("contador_b")).toEqual([
      ["Gerar novo convite: Contador Teste B", "Gerar novo convite"],
      ["Cancelar convite: Contador Teste B", "Cancelar convite"],
    ]);
    expect(cells("contador_c")[3]).toBe("Convite vencido");
    expect(actions("contador_c")).toEqual([["Gerar novo convite: Contador Teste C", "Gerar novo convite"]]);
    expect(cells("contador_d")[3]).toBe("Sem convite");
    expect(actions("contador_d")).toEqual([["Gerar novo convite: Contador Teste D", "Gerar novo convite"]]);
    expect(panels()).toHaveLength(0);
    expect(screen.queryByText(ONLY_BOSS)).toBeNull();
    expect(writes()).toHaveLength(0);
  });

  test("only the manager in the team: the row and the sentence", async () => {
    open({ people: [BOSS] });
    await findTable();
    expect(screen.getByText(ONLY_BOSS)).toBeTruthy();
    expect(rowOf("chefe_1")).toBeTruthy();
  });

  test("network failure: the message, no loading text and no table", async () => {
    open({
      handle: (call) => {
        if (call.path === "/api/v1/accountants") throw new TypeError("offline");
        return undefined;
      },
    });
    expect((await screen.findByRole("alert")).textContent).toBe(NETWORK);
    expect(screen.queryByText(LOADING)).toBeNull();
    expect(screen.queryByRole("table")).toBeNull();
  });
});

describe("c2 o cadastro mostra o link do convite uma única vez, com validade e Copiar", () => {
  test("dialog, POST with the exact body, panel with the whole content and the new row", async () => {
    const log = vi.spyOn(console, "log");
    const error = vi.spyOn(console, "error");
    const { router, sent, loads } = open({ handle: api });
    const dialog = await openNewAccountant();
    expect(document.activeElement).toBe(input(dialog, "Nome do contador"));
    expect(input(dialog, "Usuário de entrada").value).toBe("");
    for (const name of ["Salvar e gerar convite", "Cancelar", "Fechar"]) expect(inDialog(dialog, name)).toBeTruthy();
    await findTable();
    const before = loads();

    register(dialog);
    const panel = await panelOf(E.name);
    expect(sent("POST", "/api/v1/accountants")).toEqual([
      { method: "POST", path: "/api/v1/accountants", body: { name: E.name, username: E.username } },
    ]);
    expect(screen.queryByRole("dialog")).toBeNull();
    await vi.waitFor(() => expect(document.activeElement).toBe(panel));
    expect(panels()).toHaveLength(1);
    expect(statusWith(panel, ONCE)).toBeTruthy();
    expect(within(panel).getByText("Usuário de entrada: contador_e")).toBeTruthy();
    expect(within(panel).getByText("Mande para a pessoa o link e o usuário de entrada.")).toBeTruthy();
    const link = input(panel, "Link do convite");
    expect(link.readOnly).toBe(true);
    expect(link.value).toBe(ADDRESS());
    expect(within(panel).getByText("Vale até 05/12/2026 às 14:30")).toBeTruthy();
    expect(within(panel).getByRole("button", { name: "Copiar" })).toBeTruthy();
    expect(within(panel).getByRole("button", { name: "Ocultar link" })).toBeTruthy();
    expect(screen.queryByText(REPLACED)).toBeNull();
    await vi.waitFor(() => expect(loads()).toBe(before + 1));
    await vi.waitFor(() => expect(within(rowOf(E.username)).getByText("Convite pendente")).toBeTruthy());

    expectNoSecretOutsideScreen(router);
    expect(JSON.stringify([...log.mock.calls, ...error.mock.calls])).not.toContain(SECRET);
  });

  test("Copiar sends the whole address and says it was copied", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    setClipboard({ writeText });
    open({ handle: api });
    const panel = await registerAndGetPanel();
    fireEvent.click(within(panel).getByRole("button", { name: "Copiar" }));
    await vi.waitFor(() => expect(statusWith(panel, "Link copiado.")).toBeTruthy());
    expect(writeText).toHaveBeenCalledExactlyOnceWith(ADDRESS());
  });

  test("without a clipboard: the failure message and the address stays", async () => {
    setClipboard(undefined);
    open({ handle: api });
    const panel = await registerAndGetPanel();
    fireEvent.click(within(panel).getByRole("button", { name: "Copiar" }));
    expect((await within(panel).findByRole("alert")).textContent).toBe(COPY_FAILED);
    expect(input(panel, "Link do convite").value).toBe(ADDRESS());
    expect(screen.queryByText("Link copiado.")).toBeNull();
  });

  test("a new invitation forgets the result of the previous copy and keeps a single panel", async () => {
    setClipboard({ writeText: vi.fn().mockResolvedValue(undefined) });
    open({ handle: api });
    const first = await registerAndGetPanel();
    fireEvent.click(within(first).getByRole("button", { name: "Copiar" }));
    await vi.waitFor(() => expect(statusWith(first, "Link copiado.")).toBeTruthy());
    fireEvent.click(button("Gerar novo convite: Contador Teste C"));
    const second = await panelOf(C.name);
    expect(panels()).toHaveLength(1);
    expect(screen.queryByText("Link copiado.")).toBeNull();
    await vi.waitFor(() => expect(document.activeElement).toBe(second));
  });

  test("Ocultar link removes the code from the screen and focuses the register button", async () => {
    const { router } = open({ handle: api });
    const panel = await registerAndGetPanel();
    fireEvent.click(within(panel).getByRole("button", { name: "Ocultar link" }));
    expect(panels()).toHaveLength(0);
    expectNoSecretOnScreen();
    expectNoSecretOutsideScreen(router);
    await vi.waitFor(() => expect(document.activeElement).toBe(button("Cadastrar contador")));
  });

  test("leaving the tab and coming back: no panel and no code", async () => {
    const { router } = open({ handle: api });
    await registerAndGetPanel();
    fireEvent.click(screen.getByRole("link", { name: "Clientes do escritório" }));
    await vi.waitFor(() => expect(router.state.location.pathname).toBe("/chefe"));
    await vi.waitFor(() => expect(panels()).toHaveLength(0));
    expectNoSecretOnScreen();
    fireEvent.click(screen.getByRole("link", { name: "Equipe" }));
    await findTable();
    expect(panels()).toHaveLength(0);
    expectNoSecretOnScreen();
    expectNoSecretOutsideScreen(router);
  });

  test("opening a dialog and giving up keeps the panel (plan D4)", async () => {
    open({ handle: api });
    await registerAndGetPanel();
    const dialog = await openNewAccountant();
    fireEvent.click(inDialog(dialog, "Cancelar"));
    expect(panels()).toHaveLength(1);
  });

  test("while saving: one POST only and the dialog does not close", async () => {
    const pending = deferred();
    const { sent } = open({ handle: (call) => (call.method === "POST" ? pending.promise : undefined) });
    const dialog = await openNewAccountant();
    register(dialog);
    await vi.waitFor(() => expect(sent("POST", "/api/v1/accountants")).toHaveLength(1));
    fireEvent.click(inDialog(dialog, "Salvar e gerar convite"));
    fireEvent.submit(dialog.querySelector("form") as HTMLFormElement);
    fireEvent.keyDown(input(dialog, "Nome do contador"), { key: "Escape" });
    fireEvent.click(inDialog(dialog, "Cancelar"));
    fireEvent.click(inDialog(dialog, "Fechar"));
    fireEvent.click(dialog);
    await settle();
    expect(screen.queryByRole("dialog")).toBeTruthy();
    expect(sent("POST", "/api/v1/accountants")).toHaveLength(1);
    pending.resolve(Response.json({ ...E, ...INVITE }, { status: 201 }));
    await panelOf(E.name);
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

describe("c3 a recusa do cadastro aparece no diálogo, sem validação no front", () => {
  test.each([
    [409, "Este usuário já existe. Escolha outro.", E.name, "contador_a"],
    [422, "Informe o nome do contador.", "", ""],
    [422, "Informe o usuário de entrada do contador.", E.name, ""],
    [403, ONLY_MANAGER, E.name, E.username],
  ])("%i %s", async (status, detail, name, username) => {
    const { sent } = open({ handle: (call) => (call.method === "POST" ? problem(status, detail) : undefined) });
    const dialog = await openNewAccountant();
    register(dialog, name, username);
    expect((await within(dialog).findByRole("alert")).textContent).toBe(detail);
    expect(screen.getByRole("dialog", { name: "Cadastrar contador" })).toBe(dialog);
    expect(input(dialog, "Nome do contador").value).toBe(name);
    expect(input(dialog, "Usuário de entrada").value).toBe(username);
    expect(panels()).toHaveLength(0);
    expect(sent("POST", "/api/v1/accountants")[0]?.body).toEqual({ name, username });
  });

  test("the username goes as typed, without lower casing or trimming (D13)", async () => {
    const { sent } = open({ handle: (call) => (call.method === "POST" ? problem(409, "x") : undefined) });
    const dialog = await openNewAccountant();
    register(dialog, "  Contador Teste E ", "Contador_E");
    await within(dialog).findByRole("alert");
    expect(sent("POST", "/api/v1/accountants")[0]?.body).toEqual({
      name: "  Contador Teste E ",
      username: "Contador_E",
    });
  });

  test("network failure stays in the dialog", async () => {
    open({
      handle: (call) => {
        if (call.method === "POST") throw new TypeError("offline");
        return undefined;
      },
    });
    const dialog = await openNewAccountant();
    register(dialog);
    expect((await within(dialog).findByRole("alert")).textContent).toBe(NETWORK);
  });

  test("Esc closes without POST, focus goes back, and it reopens empty and clean", async () => {
    const { sent } = open({ handle: (call) => (call.method === "POST" ? problem(409, "x") : undefined) });
    const dialog = await openNewAccountant();
    register(dialog);
    await within(dialog).findByRole("alert");
    fireEvent.keyDown(input(dialog, "Usuário de entrada"), { key: "Escape" });
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(sent("POST", "/api/v1/accountants")).toHaveLength(1);
    await vi.waitFor(() => expect(document.activeElement).toBe(button("Cadastrar contador")));
    const again = await openNewAccountant();
    expect(input(again, "Nome do contador").value).toBe("");
    expect(input(again, "Usuário de entrada").value).toBe("");
    expect(within(again).queryByRole("alert")).toBeNull();
  });
});

describe("c4 novo convite e cancelamento com confirmação", () => {
  test("new invitation: no dialog, no body, panel with the replaced notice and a reload", async () => {
    const { sent, loads, router } = open({ handle: api });
    const renew = await findButton("Gerar novo convite: Contador Teste C");
    const before = loads();
    fireEvent.click(renew);
    expect(screen.queryByRole("dialog")).toBeNull();
    const panel = await panelOf(C.name);
    expect(sent("POST", "/api/v1/accountants/member-4/invitation")).toEqual([
      { method: "POST", path: "/api/v1/accountants/member-4/invitation" },
    ]);
    expect(within(panel).getByText(REPLACED)).toBeTruthy();
    expect(statusWith(panel, ONCE)).toBeTruthy();
    expect(within(panel).getByText("Usuário de entrada: contador_c")).toBeTruthy();
    expect(input(panel, "Link do convite").value).toBe(ADDRESS());
    expect(within(panel).getByText("Vale até 05/12/2026 às 14:30")).toBeTruthy();
    await vi.waitFor(() => expect(loads()).toBe(before + 1));
    await vi.waitFor(() => expect(within(rowOf(C.username)).getByText("Convite pendente")).toBeTruthy());
    await vi.waitFor(() => expect(document.activeElement).toBe(panel));
    expectNoSecretOutsideScreen(router);
  });

  test("while generating, the invitation buttons and the register button are disabled (D12)", async () => {
    const pending = deferred();
    const { writes } = open({ handle: (call) => (call.method === "POST" ? pending.promise : undefined) });
    const renew = await findButton("Gerar novo convite: Contador Teste C");
    await findButton("Cadastrar contador");
    fireEvent.click(renew);
    for (const name of [
      "Cadastrar contador",
      "Gerar novo convite: Contador Teste B",
      "Cancelar convite: Contador Teste B",
      "Gerar novo convite: Contador Teste C",
      "Gerar novo convite: Contador Teste D",
    ]) {
      expect(button(name).disabled).toBe(true);
      fireEvent.click(button(name));
    }
    await settle();
    expect(writes()).toHaveLength(1);
    expect(screen.queryByRole("dialog")).toBeNull();
    pending.resolve(Response.json({ ...C, status: "convite_pendente", ...INVITE }, { status: 201 }));
    await panelOf(C.name);
    await vi.waitFor(() => expect(button("Cadastrar contador").disabled).toBe(false));
    expect(button("Gerar novo convite: Contador Teste D").disabled).toBe(false);
  });

  test.each([
    [409, ALREADY],
    [404, NOT_FOUND],
  ])("new invitation refused with %i: alert, no panel, reload, alert stays", async (status, detail) => {
    const { loads } = open({
      handle: (call, state) => {
        if (call.method !== "POST") return undefined;
        state.people = state.people.map((p) => (p.id === C.id ? { ...p, name: "Contador Teste C2" } : p));
        return problem(status, detail);
      },
    });
    const renew = await findButton("Gerar novo convite: Contador Teste C");
    const before = loads();
    fireEvent.click(renew);
    await vi.waitFor(() => expect(loads()).toBe(before + 1));
    await findButton("Gerar novo convite: Contador Teste C2");
    expect(screen.getByRole("alert").textContent).toBe(detail);
    expect(panels()).toHaveLength(0);
    await vi.waitFor(() => expect(button("Cadastrar contador").disabled).toBe(false));
    // design.md section 9: the focus goes back to the clicked button.
    await vi.waitFor(() => expect(document.activeElement).toBe(button("Gerar novo convite: Contador Teste C2")));
  });

  test("confirmation texts, no DELETE before it, Manter convite and Esc give the focus back", async () => {
    const { writes } = open({ handle: api });
    const trigger = await findButton("Cancelar convite: Contador Teste B");
    for (const close of [
      (dialog: HTMLElement) => fireEvent.click(inDialog(dialog, "Manter convite")),
      (dialog: HTMLElement) => fireEvent.keyDown(dialog, { key: "Escape" }),
    ]) {
      trigger.focus();
      fireEvent.click(trigger);
      const dialog = dialogNamed("Cancelar convite");
      for (const line of [
        "Contador: Contador Teste B",
        "O link enviado para esta pessoa deixa de valer.",
        "Para convidar de novo, gere um novo convite.",
      ]) {
        expect(within(dialog).getByText(line)).toBeTruthy();
      }
      expect(inDialog(dialog, "Sim, cancelar o convite")).toBeTruthy();
      expect(inDialog(dialog, "Fechar")).toBeTruthy();
      // A repeated Enter must not confirm.
      expect(document.activeElement).not.toBe(inDialog(dialog, "Sim, cancelar o convite"));
      close(dialog);
      expect(screen.queryByRole("dialog")).toBeNull();
      await vi.waitFor(() => expect(document.activeElement).toBe(trigger));
    }
    expect(writes()).toHaveLength(0);
  });

  test("confirming: DELETE, notice, row without invitation, own panel removed", async () => {
    const { writes } = open({ handle: api });
    fireEvent.click(await findButton("Gerar novo convite: Contador Teste B"));
    await panelOf(B.name);
    await vi.waitFor(() => expect(button("Cancelar convite: Contador Teste B").disabled).toBe(false));
    fireEvent.click(button("Cancelar convite: Contador Teste B"));
    fireEvent.click(inDialog(dialogNamed("Cancelar convite"), "Sim, cancelar o convite"));

    await vi.waitFor(() => expect(statusWith(document.body, CANCELLED)).toBeTruthy());
    expect(writes().at(-1)).toEqual({ method: "DELETE", path: "/api/v1/accountants/member-3/invitation" });
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(panels()).toHaveLength(0);
    expectNoSecretOnScreen();
    await vi.waitFor(() => expect(within(rowOf(B.username)).getByText("Sem convite")).toBeTruthy());
    expect(screen.queryByRole("button", { name: "Cancelar convite: Contador Teste B" })).toBeNull();
    await vi.waitFor(() => expect(document.activeElement).toBe(button("Cadastrar contador")));
  });

  test("cancelling another person keeps the open panel", async () => {
    open({ handle: api });
    fireEvent.click(await findButton("Gerar novo convite: Contador Teste C"));
    await panelOf(C.name);
    await vi.waitFor(() => expect(button("Cancelar convite: Contador Teste B").disabled).toBe(false));
    fireEvent.click(button("Cancelar convite: Contador Teste B"));
    fireEvent.click(inDialog(dialogNamed("Cancelar convite"), "Sim, cancelar o convite"));
    await vi.waitFor(() => expect(statusWith(document.body, CANCELLED)).toBeTruthy());
    expect(panels()).toHaveLength(1);
    expect(await panelOf(C.name)).toBeTruthy();
  });

  test.each([
    [404, NOT_FOUND, true],
    [403, ONLY_MANAGER, false],
  ])("cancellation refused with %i stays in the dialog", async (status, detail, reloads) => {
    const { loads } = open({ handle: (call) => (call.method === "DELETE" ? problem(status, detail) : undefined) });
    fireEvent.click(await findButton("Cancelar convite: Contador Teste B"));
    const dialog = dialogNamed("Cancelar convite");
    const before = loads();
    fireEvent.click(inDialog(dialog, "Sim, cancelar o convite"));
    expect((await within(dialog).findByRole("alert")).textContent).toBe(detail);
    expect(screen.getByRole("dialog", { name: "Cancelar convite" })).toBe(dialog);
    expect(screen.queryByText(CANCELLED)).toBeNull();
    await settle();
    expect(loads()).toBe(before + (reloads ? 1 : 0));
  });

  test("while cancelling: one DELETE only and the dialog does not close", async () => {
    const pending = deferred();
    const { writes } = open({ handle: (call) => (call.method === "DELETE" ? pending.promise : undefined) });
    fireEvent.click(await findButton("Cancelar convite: Contador Teste B"));
    const dialog = dialogNamed("Cancelar convite");
    const confirm = inDialog(dialog, "Sim, cancelar o convite");
    fireEvent.click(confirm);
    fireEvent.click(confirm);
    fireEvent.keyDown(dialog, { key: "Escape" });
    fireEvent.click(inDialog(dialog, "Manter convite"));
    fireEvent.click(inDialog(dialog, "Fechar"));
    fireEvent.click(dialog);
    await settle();
    expect(screen.queryByRole("dialog")).toBeTruthy();
    expect(writes()).toHaveLength(1);
    pending.resolve(new Response(null, { status: 204 }));
    await vi.waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });
});

describe("c5 o contador cria a senha pela tela pública do convite", () => {
  const INVITE_ADDRESS = `/convite/${SECRET}`;
  const accepted: Handle = (call) =>
    call.path === "/api/v1/invitations/accept" ? Response.json({ message: CREATED_PASSWORD }) : undefined;

  function fill(username: string, password: string, repeat = password) {
    type(document.body, "Usuário", username);
    type(document.body, "Senha", password);
    type(document.body, "Repita a senha", repeat);
    fireEvent.click(button("Criar senha"));
  }

  const values = () => ["Usuário", "Senha", "Repita a senha"].map((label) => input(document.body, label).value);

  async function openInvite(handle?: Handle) {
    const app = open({ at: INVITE_ADDRESS, handle });
    await screen.findByRole("heading", { level: 1, name: "Criar sua senha" });
    return app;
  }

  test("the form, and no request at all on opening", async () => {
    const { calls } = await openInvite();
    expect(screen.getByText("Use o convite que o chefe do escritório mandou para você.")).toBeTruthy();
    expect(input(document.body, "Usuário").autocomplete).toBe("username");
    expect(input(document.body, "Senha").type).toBe("password");
    expect(input(document.body, "Repita a senha").type).toBe("password");
    expect(button("Criar senha")).toBeTruthy();
    await settle();
    expect(calls).toHaveLength(0);
  });

  test("different passwords: the message and no request", async () => {
    const { calls } = await openInvite();
    fill("contador_e", "senha-teste", "senha-outra");
    expect((await screen.findByRole("alert")).textContent).toBe(MISMATCH);
    await settle();
    expect(calls).toHaveLength(0);
  });

  test("short password: the API message, and the form keeps the values", async () => {
    const detail = "A senha precisa ter pelo menos 8 caracteres.";
    const { writes } = await openInvite((call) => (call.method === "POST" ? problem(422, detail) : undefined));
    fill("contador_e", "curta");
    expect((await screen.findByRole("alert")).textContent).toBe(detail);
    expect(values()).toEqual(["contador_e", "curta", "curta"]);
    expect(writes()).toHaveLength(1);
  });

  test("success: exact body, goes to /entrar with the notice and drops the code from history", async () => {
    const { sent, router, history } = await openInvite(accepted);
    fill("contador_e", "senha-teste");
    await vi.waitFor(() => expect(router.state.location.pathname).toBe("/entrar"));
    expect(sent("POST", "/api/v1/invitations/accept")).toEqual([
      {
        method: "POST",
        path: "/api/v1/invitations/accept",
        body: { invitation_code: SECRET, username: "contador_e", password: "senha-teste" },
      },
    ]);
    expect(await screen.findByRole("heading", { name: "Entrar" })).toBeTruthy();
    await vi.waitFor(() => expect(statusWith(document.body, CREATED_PASSWORD)).toBeTruthy());
    expect(history.length).toBe(1);
    expectNoSecretOutsideScreen(router);
    expectNoSecretOnScreen();
    const stored = JSON.stringify([{ ...localStorage }, { ...sessionStorage }, router.state.location.state]);
    expect(stored).not.toContain("senha-teste");
    expect(input(document.body, "Senha").value).toBe("");
  });

  test("dead invitation: the message, no form, the hint and the link to sign in", async () => {
    await openInvite((call) => (call.method === "POST" ? problem(404, DEAD) : undefined));
    fill("contador_e", "senha-teste");
    expect((await screen.findByRole("alert")).textContent).toBe(DEAD);
    for (const label of ["Usuário", "Senha", "Repita a senha"]) expect(screen.queryByLabelText(label)).toBeNull();
    expect(screen.queryByRole("button", { name: "Criar senha" })).toBeNull();
    expect(screen.getByText(RETRY)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Ir para a entrada" }).getAttribute("href")).toBe("/entrar");
    expect(document.body.innerHTML).not.toContain("senha-teste");
    // design.md section 9: the focus goes to the block that replaced the form.
    await vi.waitFor(() => expect(document.activeElement?.textContent).toContain(RETRY));
    expect(document.activeElement).not.toBe(document.body);
  });

  test("network failure: the message and the form stays", async () => {
    await openInvite((call) => {
      if (call.method === "POST") throw new TypeError("offline");
      return undefined;
    });
    fill("contador_e", "senha-teste");
    expect((await screen.findByRole("alert")).textContent).toBe(NETWORK);
    expect(values()).toEqual(["contador_e", "senha-teste", "senha-teste"]);
    expect(button("Criar senha").disabled).toBe(false);
  });

  test("while sending: one POST only", async () => {
    const pending = deferred();
    const { writes } = await openInvite((call) => (call.method === "POST" ? pending.promise : undefined));
    fill("contador_e", "senha-teste");
    await vi.waitFor(() => expect(writes()).toHaveLength(1));
    expect(button("Criar senha").disabled).toBe(true);
    fireEvent.click(button("Criar senha"));
    fireEvent.submit(document.querySelector("form") as HTMLFormElement);
    await settle();
    expect(writes()).toHaveLength(1);
    pending.resolve(Response.json({ message: CREATED_PASSWORD }));
    await screen.findByRole("heading", { name: "Entrar" });
  });
});

describe("c6 quem não é chefe e sessão vencida", () => {
  test("an accountant gets the 403 message, with no table, button or loading text", async () => {
    const { sent, writes } = open({
      identity: CONTADOR,
      handle: (call) => (call.path === "/api/v1/accountants" ? problem(403, ONLY_MANAGER) : undefined),
    });
    expect((await screen.findByRole("alert")).textContent).toBe(ONLY_MANAGER);
    await vi.waitFor(() => expect(sent("GET", "/api/v1/session")).toHaveLength(1));
    await settle();
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.queryByRole("button", { name: "Cadastrar contador" })).toBeNull();
    expect(screen.queryByText(LOADING)).toBeNull();
    expect(writes()).toHaveLength(0);
  });

  test("an accountant never gets an action, even if the list came", async () => {
    const { sent } = open({ identity: CONTADOR });
    await findTable();
    await vi.waitFor(() => expect(sent("GET", "/api/v1/session")).toHaveLength(1));
    await settle();
    expect(screen.queryByRole("button", { name: /convite|Cadastrar contador/ })).toBeNull();
    expect(screen.queryByRole("columnheader", { name: "Ação" })).toBeNull();
  });

  async function expectSignIn(router: ReturnType<typeof open>["router"]) {
    await vi.waitFor(() => expect(router.state.location.pathname).toBe("/entrar"));
    expect(await screen.findByText(EXPIRED)).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
    expectNoSecretOnScreen();
  }

  test("session over when loading the team", async () => {
    const { router } = open({
      handle: (call) => (call.path === "/api/v1/accountants" ? problem(401, EXPIRED) : undefined),
    });
    await expectSignIn(router);
  });

  test("session over when registering", async () => {
    const { router } = open({ handle: (call) => (call.method === "POST" ? problem(401, EXPIRED) : undefined) });
    register(await openNewAccountant());
    await expectSignIn(router);
  });

  test("session over when generating a new invitation", async () => {
    const { router } = open({ handle: (call) => (call.method === "POST" ? problem(401, EXPIRED) : undefined) });
    fireEvent.click(await findButton("Gerar novo convite: Contador Teste C"));
    await expectSignIn(router);
  });

  test("session over when cancelling", async () => {
    const { router } = open({ handle: (call) => (call.method === "DELETE" ? problem(401, EXPIRED) : undefined) });
    fireEvent.click(await findButton("Cancelar convite: Contador Teste B"));
    fireEvent.click(inDialog(dialogNamed("Cancelar convite"), "Sim, cancelar o convite"));
    await expectSignIn(router);
  });
});
