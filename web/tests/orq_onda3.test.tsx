// @vitest-environment jsdom
/**
 * ORQ-TELAS, wave 3: the chart of accounts panel of the client page. Each `describe` is one
 * criterion of planos/ORQ-TELAS/onda-3/plan.md. Fake API and synthetic data only.
 *
 * In this environment the Request body keeps neither the file name nor its content (FormData is
 * the jsdom one), so the file is proved by the arguments given to FormData.append.
 */
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import type { components } from "../src/api/schema";
import { createAppRouter } from "../src/router";

type Account = components["schemas"]["LedgerAccountResponse"];

const CHEFE = {
  username: "chefe_1",
  name: "Chefe Teste",
  role: "manager",
  firm_id: "firm-1",
  firm_name: "ESCRITORIO SINTETICO",
};
const CONTADOR = { ...CHEFE, username: "contador_a", name: "Contador Teste A", role: "accountant" };

const PADRAO = { id: "client-1", name: "CLIENTE SINTETICO 1", cnpj: "00000000000000", partners: [] };
const OUTRO = { ...PADRAO, id: "client-2", name: "CLIENTE SINTETICO 2" };

function account(
  id: string,
  reduced: string | null,
  classification: string,
  name: string,
  kind: "S" | "A",
  parent: string | null,
): Account {
  return { id, reduced_code: reduced, classification, name, kind, parent_classification: parent };
}

const PLANO: Account[] = [
  account("acc-1", "0000001", "1", "ATIVO SINTETICO", "S", null),
  account("acc-2", "0000002", "11", "DISPONIVEL SINTETICO", "S", "1"),
  account("acc-3", "0000003", "11001", "CAIXA SINTETICO", "A", "11"),
  account("acc-4", null, "11002", "TRANSITORIA SINTETICA", "A", "11"),
];
const TRANSITORIA = { account: { id: "acc-4", classification: "11002", name: "TRANSITORIA SINTETICA" } };
const SEM_TRANSITORIA = { account: null };
const SAVED_ACCOUNT = { id: "acc-3", classification: "11001", name: "CAIXA SINTETICO" };

const PANEL = "Plano de contas";
const SHOW = "Mostrar plano de contas";
const HIDE = "Ocultar plano de contas";
const LOADING = "Carregando o plano de contas…";
const EMPTY = "Este cliente ainda não tem plano de contas. Carregue o arquivo .txt para começar.";
const FILE = "Arquivo do plano de contas (.txt)";
const UPLOAD = "Carregar plano";
const TABLE = "Contas do plano";
const SAVE = "Salvar conta transitória";
const PICKER = "Conta contábil";
const NONE = "Nenhuma conta transitória escolhida.";
const REPLACE = "Um novo arquivo substitui o plano atual. Confira a conta transitória depois de carregar.";
const LOADED_4 = "Plano de contas carregado. Contas antes: 0. Contas agora: 4.";
const SKIPPED = "Linha 7: falta o nome da conta.";
const WARNING = "Linha 9: a conta sintética 2 não tem contas abaixo dela.";
const REFUSAL =
  "Linha 3: a conta 11001 não tem conta superior no arquivo. Corrija essa linha e envie o arquivo de novo.";
const GROUP_REFUSAL = "A conta 11001 é um grupo. Escolha uma conta analítica.";
const NETWORK = "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo.";
const NOT_ASSIGNED = "Atribua este cliente a você para fazer isso.";
const EXPIRED = "Sua sessão terminou. Entre de novo.";

const BASE = "/api/v1/clients/client-1";
const CHART = `${BASE}/chart-of-accounts`;
const TRANSITORY = `${BASE}/transitory-account`;

interface Call {
  method: string;
  path: string;
  request: Request;
}
type Handle = (call: Call) => Response | Promise<Response> | undefined;
interface Options {
  identity?: object;
  /** Answers of successive GETs of the chart; the last one repeats. */
  plans?: Account[][];
  /** Same, for the transitory account. */
  transitory?: object[];
  handle?: Handle;
}

function open({ identity = CONTADOR, plans = [PLANO], transitory = [TRANSITORIA], handle }: Options = {}) {
  const calls: Call[] = [];
  let planReads = 0;
  let transitoryReads = 0;
  const fetch = async (request: Request) => {
    const path = new URL(request.url).pathname;
    const call: Call = { method: request.method, path, request: request.clone() };
    calls.push(call);
    const forced = handle?.(call);
    if (forced) return forced;
    if (call.method === "GET") {
      if (path === "/api/v1/session") return Response.json(identity);
      if (path === BASE) return Response.json(PADRAO);
      if (path === "/api/v1/clients/client-2") return Response.json(OUTRO);
      if (/^\/api\/v1\/clients\/client-[12]\/bank-accounts$/.test(path)) return Response.json([]);
      if (path === CHART) return Response.json(plans[Math.min(planReads++, plans.length - 1)]);
      if (path === TRANSITORY) return Response.json(transitory[Math.min(transitoryReads++, transitory.length - 1)]);
    }
    throw new Error(`Unexpected request: ${call.method} ${path}`);
  };
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch });
  const history = createMemoryHistory({ initialEntries: ["/contador/clientes/client-1"] });
  const router = createAppRouter({ history, apiClient });
  render(<RouterProvider router={router} />);
  const sent = (method: string, path: string) => calls.filter((c) => c.method === method && c.path === path);
  const chartCalls = () => calls.filter((c) => /chart-of-accounts|transitory-account/.test(c.path));
  const goTo = (clientId: string) =>
    act(async () => {
      await router.navigate({ to: "/contador/clientes/$clientId", params: { clientId } });
    });
  return { router, calls, sent, chartCalls, goTo };
}

function problem(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", title: "Pedido recusado", status, detail },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

function loadResult(previous: number, current: number, errors: string[] = [], warnings: string[] = []) {
  return Response.json({ previous_count: previous, current_count: current, errors, warnings }, { status: 201 });
}

function deferred() {
  let resolve!: (response: Response) => void;
  const promise = new Promise<Response>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

const settle = () => act(() => new Promise<void>((done) => setTimeout(done, 40)));

const on =
  (method: string, path: string, answer: () => Response | Promise<Response>): Handle =>
  (call) =>
    call.method === method && call.path === path ? answer() : undefined;

const region = () => screen.getByRole("region", { name: PANEL });
const panel = () => within(region());
const button = (name: string) => panel().getByRole("button", { name }) as HTMLButtonElement;
const fileInput = () => panel().getByLabelText(FILE) as HTMLInputElement;
const picker = () => panel().getByRole("combobox", { name: PICKER }) as HTMLSelectElement;
const alerts = () => panel().queryAllByRole("alert");
const statuses = () => panel().queryAllByRole("status");
const options = () => Array.from(picker().options).map((option) => option.textContent);
const bodyRows = () =>
  within(panel().getByRole("table", { name: TABLE }))
    .getAllByRole("row")
    .slice(1) as HTMLTableRowElement[];
const cellsOf = (row: HTMLTableRowElement) => Array.from(row.cells).map((cell) => cell.textContent);

async function openPanel() {
  const found = await screen.findByRole("region", { name: PANEL });
  fireEvent.click(within(found).getByRole("button", { name: SHOW }));
}

/** Opens the panel and waits for the upload block, which only exists after the reading. */
async function openReady() {
  await openPanel();
  await panel().findByLabelText(FILE);
}

function choose(name = "plano.txt") {
  const file = new File(["conteudo sintetico"], name);
  fireEvent.change(fileInput(), { target: { files: [file] } });
  return file;
}

function upload(name?: string) {
  choose(name);
  fireEvent.click(button(UPLOAD));
}

function save(classification: string) {
  fireEvent.change(picker(), { target: { value: classification } });
  fireEvent.click(button(SAVE));
}

function expectNothingButAlert(text: string) {
  expect(alerts().map((el) => el.textContent)).toEqual([text]);
  expect(panel().queryByLabelText(FILE)).toBeNull();
  expect(panel().queryByRole("table")).toBeNull();
  expect(panel().queryByRole("combobox")).toBeNull();
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("c1 o painel começa fechado e, sem plano, diz o que fazer", () => {
  test("c1 starts closed and calls nothing", async () => {
    const { chartCalls } = open();
    await screen.findByRole("region", { name: PANEL });
    expect(button(SHOW).getAttribute("aria-expanded")).toBe("false");
    expect(panel().queryByLabelText(FILE)).toBeNull();
    await settle();
    expect(chartCalls()).toHaveLength(0);
  });

  test("c1 loading, then the empty chart with the upload form and no transitory request", async () => {
    const pending = deferred();
    const { sent } = open({ handle: on("GET", CHART, () => pending.promise) });
    await openPanel();
    expect((await panel().findByRole("status")).textContent).toBe(LOADING);
    expect(button(HIDE).getAttribute("aria-expanded")).toBe("true");
    pending.resolve(Response.json([]));
    expect(await panel().findByText(EMPTY)).toBeTruthy();
    expect(panel().queryByRole("table")).toBeNull();
    expect(panel().queryByRole("combobox")).toBeNull();
    expect(statuses()).toHaveLength(0);
    expect(alerts()).toHaveLength(0);
    expect(fileInput().getAttribute("accept")).toBe(".txt");
    expect(button(UPLOAD).disabled).toBe(true);
    choose();
    expect(button(UPLOAD).disabled).toBe(false);
    await settle();
    expect(sent("GET", CHART)).toHaveLength(1);
    expect(sent("GET", TRANSITORY)).toHaveLength(0);
  });

  test("c1 hiding removes the content, and opening again reads again", async () => {
    const { sent } = open({ plans: [[]] });
    await openReady();
    fireEvent.click(button(HIDE));
    expect(panel().queryByLabelText(FILE)).toBeNull();
    expect(button(SHOW).getAttribute("aria-expanded")).toBe("false");
    await openReady();
    expect(sent("GET", CHART)).toHaveLength(2);
  });

  test("c1 hiding during the reading ignores the late answer", async () => {
    const pending = deferred();
    const { sent } = open({ handle: on("GET", CHART, () => pending.promise) });
    await openPanel();
    await waitFor(() => expect(sent("GET", CHART)).toHaveLength(1));
    fireEvent.click(button(HIDE));
    pending.resolve(Response.json(PLANO));
    await settle();
    expect(panel().queryByRole("table")).toBeNull();
    expect(sent("GET", TRANSITORY)).toHaveLength(0);
  });

  test("c1 a late 401 of a hidden panel does not leave the page", async () => {
    const pending = deferred();
    const { router, sent } = open({ handle: on("GET", CHART, () => pending.promise) });
    await openPanel();
    await waitFor(() => expect(sent("GET", CHART)).toHaveLength(1));
    fireEvent.click(button(HIDE));
    pending.resolve(problem(401, EXPIRED));
    await settle();
    expect(router.state.location.pathname).toBe("/contador/clientes/client-1");
  });
});

describe("c2 a lista mostra hierarquia, tipo, código reduzido e a conta transitória", () => {
  test("c2 total, table, rows in the API order and depth", async () => {
    const { sent } = open();
    await openReady();
    expect(panel().getByText("Contas no plano: 4")).toBeTruthy();
    const table = panel().getByRole("table", { name: TABLE });
    expect(
      within(table)
        .getAllByRole("columnheader")
        .map((th) => th.textContent),
    ).toEqual(["Classificação", "Conta", "Tipo", "Código reduzido"]);
    const rows = bodyRows();
    expect(rows.map(cellsOf)).toEqual([
      ["1", "ATIVO SINTETICO", "Grupo", "0000001"],
      ["11", "DISPONIVEL SINTETICO", "Grupo", "0000002"],
      ["11001", "CAIXA SINTETICO", "Analítica", "0000003"],
      ["11002", "TRANSITORIA SINTETICA", "Analítica", "Sem código"],
    ]);
    expect(rows.map((row) => row.cells[1].getAttribute("data-depth"))).toEqual(["0", "1", "2", "2"]);
    expect(sent("GET", CHART)).toHaveLength(1);
    expect(sent("GET", TRANSITORY)).toHaveLength(1);
  });

  test("c2 the transitory block offers only analytic accounts", async () => {
    open();
    await openReady();
    expect(panel().getByRole("heading", { name: "Conta transitória" })).toBeTruthy();
    expect(panel().getByText("Conta atual: 11002 TRANSITORIA SINTETICA")).toBeTruthy();
    expect(options()).toEqual(["Escolha uma conta analítica", "11001 CAIXA SINTETICO", "11002 TRANSITORIA SINTETICA"]);
    expect(picker().value).toBe("11002");
    expect(button(SAVE).disabled).toBe(true);
    expect(panel().getByText(REPLACE)).toBeTruthy();
    expect(panel().queryByText(EMPTY)).toBeNull();
  });

  test("c2 the transitory account is asked only after the chart answered", async () => {
    const pending = deferred();
    const { sent } = open({ handle: on("GET", CHART, () => pending.promise) });
    await openPanel();
    await settle();
    expect(sent("GET", TRANSITORY)).toHaveLength(0);
    pending.resolve(Response.json(PLANO));
    await panel().findByRole("table", { name: TABLE });
    expect(sent("GET", TRANSITORY)).toHaveLength(1);
  });

  test.each([
    ["chart", CHART],
    ["transitory account", TRANSITORY],
  ])("c2 a failed reading of the %s shows only the alert", async (_what, path) => {
    open({
      handle: on("GET", path, () => {
        throw new TypeError("offline");
      }),
    });
    await openPanel();
    await panel().findByRole("alert");
    expectNothingButAlert(NETWORK);
  });
});

describe("c3 a carga mostra a contagem, as linhas de fora e os avisos, e atualiza a lista", () => {
  test("c3 one multipart POST, result, lists, new reading and empty file field", async () => {
    const pending = deferred();
    const { sent, chartCalls } = open({
      plans: [[], PLANO],
      transitory: [SEM_TRANSITORIA],
      handle: on("POST", CHART, () => pending.promise),
    });
    await openReady();
    const firstInput = fileInput();
    const appended = vi.spyOn(FormData.prototype, "append");
    const chosen = choose();
    fireEvent.click(button(UPLOAD));
    await waitFor(() => expect(button(UPLOAD).disabled).toBe(true));
    expect(button(HIDE).disabled).toBe(true);
    fireEvent.click(button(UPLOAD));
    fireEvent.click(button(HIDE));
    await settle();
    expect(sent("POST", CHART)).toHaveLength(1);

    const { request } = sent("POST", CHART)[0];
    expect(request.headers.get("content-type")).toMatch(/^multipart\/form-data; boundary=/);
    const body = await request.text();
    expect(body).toContain('name="file"');
    expect(appended.mock.calls).toHaveLength(1);
    expect(appended.mock.calls[0][0]).toBe("file");
    expect(appended.mock.calls[0][1]).toBe(chosen);
    expect(chosen.name).toBe("plano.txt");

    pending.resolve(loadResult(0, 4, [SKIPPED], [WARNING]));
    await panel().findByRole("table", { name: TABLE });
    expect(statuses().map((el) => el.textContent)).toEqual([LOADED_4]);
    expect(alerts()).toHaveLength(0);
    const skipped = within(panel().getByRole("list", { name: "Linhas deixadas de fora" }));
    expect(skipped.getAllByRole("listitem").map((li) => li.textContent)).toEqual([SKIPPED]);
    const warnings = within(panel().getByRole("list", { name: "Avisos" }));
    expect(warnings.getAllByRole("listitem").map((li) => li.textContent)).toEqual([WARNING]);
    expect(panel().getByText(NONE)).toBeTruthy();
    expect(bodyRows()).toHaveLength(4);
    expect(chartCalls().map((c) => `${c.method} ${c.path}`)).toEqual([
      `GET ${CHART}`,
      `POST ${CHART}`,
      `GET ${CHART}`,
      `GET ${TRANSITORY}`,
    ]);
    expect(fileInput()).not.toBe(firstInput);
    expect(fileInput().files?.length ?? 0).toBe(0);
    expect(button(UPLOAD).disabled).toBe(true);
    expect(button(HIDE).disabled).toBe(false);
  });

  test("c3 without skipped lines or warnings only the status shows", async () => {
    open({ plans: [[], PLANO], handle: on("POST", CHART, () => loadResult(0, 4)) });
    await openReady();
    upload();
    await panel().findByRole("table", { name: TABLE });
    expect(statuses().map((el) => el.textContent)).toEqual([LOADED_4]);
    expect(panel().queryByRole("list")).toBeNull();
    expect(alerts()).toHaveLength(0);
  });

  test("c3 the reading after the load keeps the screen, without the loading text", async () => {
    const pending = deferred();
    let reads = 0;
    open({
      handle: (call) => {
        if (call.method === "POST") return loadResult(4, 4);
        if (call.method === "GET" && call.path === CHART && ++reads > 1) return pending.promise;
        return undefined;
      },
    });
    await openReady();
    upload();
    await panel().findByText("Plano de contas carregado. Contas antes: 4. Contas agora: 4.");
    expect(panel().queryByText(LOADING)).toBeNull();
    expect(bodyRows()).toHaveLength(4);
    fireEvent.change(picker(), { target: { value: "11001" } });
    expect(button(SAVE).disabled).toBe(true);
  });

  test("c3 a failed reading after the load keeps the result and drops the old list", async () => {
    let reads = 0;
    open({
      handle: (call) => {
        if (call.method === "POST") return loadResult(4, 4);
        if (call.method === "GET" && call.path === CHART && ++reads > 1) return problem(403, NOT_ASSIGNED);
        return undefined;
      },
    });
    await openReady();
    upload();
    await panel().findByRole("alert");
    expect(alerts().map((el) => el.textContent)).toEqual([NOT_ASSIGNED]);
    expect(statuses()).toHaveLength(1);
    expect(panel().queryByRole("table")).toBeNull();
    expect(panel().queryByRole("combobox")).toBeNull();
  });

  test("c3 a second clean load never keeps the alert of an older, slower reading", async () => {
    const firstReread = deferred();
    const secondPost = deferred();
    let reads = 0;
    let posts = 0;
    open({
      handle: (call) => {
        if (call.method === "POST") return ++posts === 1 ? loadResult(0, 4) : secondPost.promise;
        if (call.method === "GET" && call.path === CHART && ++reads === 2) return firstReread.promise;
        return undefined;
      },
    });
    await openReady();
    upload();
    await panel().findByText(LOADED_4);
    // The first reading after the load is still in flight; the person sends another file.
    upload("outro.txt");
    await settle();
    firstReread.resolve(problem(503, "Serviço indisponível."));
    await settle();
    // If the button let the second file go, answer it. If it was held, send it now.
    if (posts === 1) fireEvent.click(button(UPLOAD));
    await waitFor(() => expect(posts).toBe(2));
    secondPost.resolve(loadResult(4, 4));
    await panel().findByText("Plano de contas carregado. Contas antes: 4. Contas agora: 4.");
    await panel().findByRole("table", { name: TABLE });
    await settle();
    expect(alerts().map((el) => el.textContent)).toEqual([]);
  });

  test("c3 hiding during the reading after the load ignores it and forgets the result", async () => {
    const pending = deferred();
    let reads = 0;
    const { sent } = open({
      handle: (call) => {
        if (call.method === "POST") return loadResult(4, 4);
        if (call.method === "GET" && call.path === CHART && ++reads === 2) return pending.promise;
        return undefined;
      },
    });
    await openReady();
    upload();
    await panel().findByRole("status");
    fireEvent.click(button(HIDE));
    pending.resolve(Response.json(PLANO));
    await settle();
    expect(sent("GET", TRANSITORY)).toHaveLength(1);
    await openReady();
    expect(statuses()).toHaveLength(0);
    expect(button(UPLOAD).disabled).toBe(true);
  });

  test("c3 changing client with the POST in flight leaves nothing on the other client", async () => {
    const pending = deferred();
    const { sent, goTo, chartCalls } = open({ handle: on("POST", CHART, () => pending.promise) });
    await openReady();
    upload();
    await waitFor(() => expect(sent("POST", CHART)).toHaveLength(1));
    await goTo("client-2");
    await screen.findByRole("heading", { name: OUTRO.name });
    const before = chartCalls().length;
    pending.resolve(loadResult(4, 4, [SKIPPED]));
    await settle();
    expect(button(SHOW).disabled).toBe(false);
    expect(statuses()).toHaveLength(0);
    expect(panel().queryByText(SKIPPED)).toBeNull();
    expect(chartCalls()).toHaveLength(before);
  });

  test("c3 changing client with the reading in flight does not show the other chart", async () => {
    const pending = deferred();
    const { sent, goTo } = open({ handle: on("GET", CHART, () => pending.promise) });
    await openPanel();
    await waitFor(() => expect(sent("GET", CHART)).toHaveLength(1));
    await goTo("client-2");
    await screen.findByRole("heading", { name: OUTRO.name });
    pending.resolve(Response.json(PLANO));
    await settle();
    expect(button(SHOW).getAttribute("aria-expanded")).toBe("false");
    expect(panel().queryByRole("table")).toBeNull();
    expect(sent("GET", TRANSITORY)).toHaveLength(0);
  });
});

describe("c4 a recusa aparece como veio e nada muda", () => {
  test("c4 a 422 shows the detail, keeps the table and does not read again", async () => {
    const { sent } = open({ handle: on("POST", CHART, () => problem(422, REFUSAL)) });
    await openReady();
    upload();
    await panel().findByRole("alert");
    expect(alerts().map((el) => el.textContent)).toEqual([REFUSAL]);
    expect(statuses()).toHaveLength(0);
    expect(panel().queryByRole("list")).toBeNull();
    expect(bodyRows()).toHaveLength(4);
    expect(button(UPLOAD).disabled).toBe(false);
    expect(button(HIDE).disabled).toBe(false);
    await settle();
    expect(sent("GET", CHART)).toHaveLength(1);
    expect(sent("GET", TRANSITORY)).toHaveLength(1);
  });

  test("c4 a network failure shows the network message", async () => {
    open({
      handle: on("POST", CHART, () => {
        throw new TypeError("offline");
      }),
    });
    await openReady();
    upload();
    expect((await panel().findByRole("alert")).textContent).toBe(NETWORK);
    expect(button(UPLOAD).disabled).toBe(false);
  });

  test("c4 a refusal replaces the result of the previous load", async () => {
    let posts = 0;
    open({
      handle: (call) => {
        if (call.method !== "POST") return undefined;
        return ++posts === 1 ? loadResult(4, 4, [SKIPPED], [WARNING]) : problem(422, REFUSAL);
      },
    });
    await openReady();
    upload();
    await panel().findByRole("status");
    await settle();
    upload();
    await panel().findByRole("alert");
    expect(statuses()).toHaveLength(0);
    expect(panel().queryByRole("list")).toBeNull();
  });

  test.each([
    [403, NOT_ASSIGNED],
    [404, "Você não tem acesso a este cliente."],
  ])("c4 a %i on sending shows the detail in the panel", async (status, detail) => {
    const { router } = open({ handle: on("POST", CHART, () => problem(status, detail)) });
    await openReady();
    upload();
    expect((await panel().findByRole("alert")).textContent).toBe(detail);
    expect(router.state.location.pathname).toBe("/contador/clientes/client-1");
  });
});

describe("c5 a conta transitória é escolhida entre as analíticas e salva", () => {
  test("c5 saves the chosen account without reading again", async () => {
    const pending = deferred();
    const { sent, chartCalls } = open({
      transitory: [SEM_TRANSITORIA],
      handle: on("PUT", TRANSITORY, () => pending.promise),
    });
    await openReady();
    expect(panel().getByText(NONE)).toBeTruthy();
    expect(picker().value).toBe("");
    expect(button(SAVE).disabled).toBe(true);
    save("11001");
    await waitFor(() => expect(button(SAVE).disabled).toBe(true));
    expect(button(HIDE).disabled).toBe(true);
    choose();
    expect(button(UPLOAD).disabled).toBe(true);
    fireEvent.click(button(SAVE));
    await settle();
    expect(sent("PUT", TRANSITORY)).toHaveLength(1);
    expect(JSON.parse(await sent("PUT", TRANSITORY)[0].request.text())).toEqual({ classification: "11001" });
    pending.resolve(Response.json(SAVED_ACCOUNT));
    await panel().findByText("Conta transitória salva.");
    expect(statuses().map((el) => el.textContent)).toEqual(["Conta transitória salva."]);
    expect(alerts()).toHaveLength(0);
    expect(panel().getByText("Conta atual: 11001 CAIXA SINTETICO")).toBeTruthy();
    expect(button(SAVE).disabled).toBe(true);
    expect(button(HIDE).disabled).toBe(false);
    await settle();
    expect(chartCalls()).toHaveLength(3);
  });

  test("c5 a refusal shows the detail and keeps the current account", async () => {
    open({ handle: on("PUT", TRANSITORY, () => problem(422, GROUP_REFUSAL)) });
    await openReady();
    save("11001");
    await panel().findByRole("alert");
    expect(alerts().map((el) => el.textContent)).toEqual([GROUP_REFUSAL]);
    expect(statuses()).toHaveLength(0);
    expect(panel().getByText("Conta atual: 11002 TRANSITORIA SINTETICA")).toBeTruthy();
    expect(button(HIDE).disabled).toBe(false);
  });

  test("c5 a network failure shows the network message", async () => {
    open({
      handle: on("PUT", TRANSITORY, () => {
        throw new TypeError("offline");
      }),
    });
    await openReady();
    save("11001");
    expect((await panel().findByRole("alert")).textContent).toBe(NETWORK);
    expect(statuses()).toHaveLength(0);
  });

  test("c5 saving clears the load result, and loading clears the saved notice", async () => {
    open({
      handle: (call) => {
        if (call.method === "POST") return loadResult(4, 4, [SKIPPED]);
        if (call.method === "PUT") return Response.json(SAVED_ACCOUNT);
        return undefined;
      },
    });
    await openReady();
    upload();
    await panel().findByText(SKIPPED);
    await settle();
    save("11001");
    await panel().findByText("Conta transitória salva.");
    expect(statuses()).toHaveLength(1);
    expect(panel().queryByText(SKIPPED)).toBeNull();
    upload();
    await panel().findByText(SKIPPED);
    expect(statuses()).toHaveLength(1);
    expect(panel().queryByText("Conta transitória salva.")).toBeNull();
  });
});

describe("c6 o servidor decide o acesso", () => {
  test("c6 a manager without the assignment sees the text and no panel", async () => {
    const { chartCalls } = open({
      identity: CHEFE,
      handle: (call) =>
        call.path === BASE || call.path === `${BASE}/bank-accounts` ? problem(403, NOT_ASSIGNED) : undefined,
    });
    expect((await screen.findByRole("alert")).textContent).toBe(NOT_ASSIGNED);
    await settle();
    expect(screen.queryByRole("region", { name: PANEL })).toBeNull();
    expect(chartCalls()).toHaveLength(0);
  });

  test("c6 going from a loaded client to a refused one shows no panel", async () => {
    const { goTo } = open({
      identity: CHEFE,
      handle: (call) => (call.path.startsWith("/api/v1/clients/client-2") ? problem(403, NOT_ASSIGNED) : undefined),
    });
    await screen.findByRole("region", { name: PANEL });
    await goTo("client-2");
    await screen.findByText(NOT_ASSIGNED);
    await settle();
    expect(screen.queryByRole("region", { name: PANEL })).toBeNull();
  });

  test("c6 access lost with the page open shows only the alert", async () => {
    const { sent } = open({ handle: on("GET", CHART, () => problem(403, NOT_ASSIGNED)) });
    await openPanel();
    await panel().findByRole("alert");
    expectNothingButAlert(NOT_ASSIGNED);
    await settle();
    expect(sent("GET", TRANSITORY)).toHaveLength(0);
  });

  test.each([
    ["GET of the chart", "GET", CHART],
    ["GET of the transitory account", "GET", TRANSITORY],
    ["POST", "POST", CHART],
    ["PUT", "PUT", TRANSITORY],
  ])("c6 a 401 on the %s goes to the sign-in page with the message", async (_what, method, path) => {
    const { router } = open({ handle: on(method, path, () => problem(401, EXPIRED)) });
    if (method === "GET") await openPanel();
    else await openReady();
    if (method === "POST") upload();
    if (method === "PUT") save("11001");
    await waitFor(() => expect(router.state.location.pathname).toBe("/entrar"));
    expect(await screen.findByText(EXPIRED)).toBeTruthy();
  });

  test("c6 a 401 on the reading after the load goes to the sign-in page", async () => {
    let reads = 0;
    const { router } = open({
      handle: (call) => {
        if (call.method === "POST") return loadResult(4, 4);
        if (call.method === "GET" && call.path === CHART && ++reads > 1) return problem(401, EXPIRED);
        return undefined;
      },
    });
    await openReady();
    upload();
    await waitFor(() => expect(router.state.location.pathname).toBe("/entrar"));
    expect(await screen.findByText(EXPIRED)).toBeTruthy();
  });
});
