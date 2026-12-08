// @vitest-environment jsdom
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

const BASE = "/api/v1/clients/client-1";
const OPEN = "Mostrar contas";
const SAVED =
  "Conta salva. Vale para as próximas classificações. Para aplicar às respostas que o cliente já deu, use Classificar de novo na revisão.";
const NO_CHART = "Este cliente ainda não tem plano de contas. Carregue o plano para indicar as contas das regras.";
const NOT_SET = "Não indicada";
const REFUSED = "A conta 41 é um grupo. Escolha uma conta analítica do plano do cliente.";

const IDENTITY = {
  username: "contador_a",
  name: "Contador de teste",
  role: "accountant",
  firm_id: "firm-1",
  firm_name: "ESCRITORIO SINTETICO",
};
/** The eleven lines, in order: the nine rule types and the two directions of the partner. */
const LINES = [
  ["tarifa_bancaria", "Tarifas bancárias"],
  ["imposto", "Impostos (DARF, DAS, GPS, FGTS)"],
  ["iof", "IOF"],
  ["aplicacao", "Aplicações e resgates"],
  ["maquininha", "Vendas na maquininha de cartão"],
  ["transferencia", "Transferências entre contas da empresa"],
  ["receita", "Vendas e recebimentos de clientes"],
  ["despesa", "Despesas gerais (resposta do cliente)"],
  ["emprestimo", "Empréstimos e financiamentos"],
  ["entrada", "Entrada de dinheiro do sócio"],
  ["saida", "Retirada do sócio"],
] as const;
const KINDS = LINES.slice(0, 9).map(([kind]) => kind);
const CHART = [
  ["1", "Ativo", "S"],
  ["11", "Ativo circulante", "S"],
  ["1103", "Clientes a receber", "A"],
  ["4", "Despesas", "S"],
  ["41", "Despesas operacionais", "S"],
  ["4101", "Despesas bancárias", "A"],
  ["4104", "Pró-labore", "A"],
].map(([classification, name, kind]) => ({
  id: `account-${classification}`,
  classification,
  name,
  kind,
  parent_classification: null,
  reduced_code: null,
}));

type Rule = { kind: string; account_code: string | null; account_name: string | null; missing_code: string | null };
type Recorded = { method: string; path: string; body?: unknown };

function problem(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", title: "Dados inválidos", status, detail },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

function rules(overrides: Record<string, Partial<Rule>> = {}): Rule[] {
  return KINDS.map((kind) => ({
    kind,
    account_code: null,
    account_name: null,
    missing_code: null,
    ...overrides[kind],
  }));
}

/** Fake API: the screen reads the rules and the chart only after the section is opened. */
function openClient(options: { chart?: typeof CHART; rules?: Rule[]; refuse?: boolean } = {}) {
  const requests: Recorded[] = [];
  const chart = options.chart ?? CHART;
  const apiClient = createApiClient({
    baseUrl: "http://api.test",
    fetch: async (request) => {
      const path = new URL(request.url).pathname;
      const method = request.method;
      const body = method === "GET" || method === "DELETE" ? undefined : await request.json();
      requests.push({ method, path, body });
      if (path === "/api/v1/session") return Response.json(IDENTITY);
      if (method === "GET" && path === BASE)
        return Response.json({ id: "client-1", name: "CLIENTE SINTETICO", cnpj: "00000000000000", partners: [] });
      if (method === "GET" && path === `${BASE}/bank-accounts`) return Response.json([]);
      if (method === "GET" && path === `${BASE}/chart-of-accounts`) return Response.json(chart);
      if (method === "GET" && path === `${BASE}/transitory-account`) return Response.json({ account: null });
      if (method === "GET" && path === `${BASE}/rule-accounts`)
        return Response.json({
          rules: options.rules ?? rules(),
          partner_accounts: { inflow: null, outflow: null },
        });
      if (method === "PUT" && /\/(rule|partner)-accounts\//.test(path)) {
        if (options.refuse) return problem(422, REFUSED);
        const found = chart.find((account) => account.classification === body.account_code);
        return Response.json({ account_code: body.account_code, account_name: found?.name ?? "" });
      }
      return problem(404, "Sem rota no teste.");
    },
  });
  const history = createMemoryHistory({ initialEntries: ["/contador/clientes/client-1"] });
  render(<RouterProvider router={createAppRouter({ history, apiClient })} />);
  return { requests };
}

async function openSection() {
  fireEvent.click(await screen.findByRole("button", { name: OPEN }));
  await screen.findAllByRole("combobox");
}

function pickerOf(label: string): HTMLSelectElement {
  return screen.getByRole("combobox", { name: `Conta para ${label}` }) as HTMLSelectElement;
}

function saveOf(label: string): HTMLElement {
  const row = pickerOf(label).closest("tr");
  if (!row) throw new Error(`Line "${label}" is not in a table row`);
  return within(row).getByRole("button", { name: /^Salvar/ });
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("CAD-09 account screen", () => {
  test("c6 starts closed and calls nothing about the rules until opened", async () => {
    const { requests } = openClient();
    await screen.findByRole("button", { name: OPEN });

    expect(screen.queryAllByRole("combobox")).toHaveLength(0);
    expect(requests.some((request) => request.path.endsWith("/rule-accounts"))).toBe(false);
    expect(requests.some((request) => request.path.endsWith("/chart-of-accounts"))).toBe(false);
  });

  test("c6 shows the eleven lines with the account of each one or Não indicada", async () => {
    openClient({
      rules: rules({
        tarifa_bancaria: { account_code: "4101", account_name: "Despesas bancárias" },
        aplicacao: { missing_code: "8888" },
      }),
    });
    await openSection();

    expect(screen.getAllByRole("combobox")).toHaveLength(11);
    for (const [, label] of LINES) expect(pickerOf(label)).toBeTruthy();
    expect(pickerOf("Tarifas bancárias").value).toBe("4101");
    expect(pickerOf("IOF").value).toBe("");
    expect(screen.getByText("Não indicada (a conta 8888 saiu do plano)")).toBeTruthy();
    // 11 lines: one with an account, one that left the chart, nine "Não indicada".
    expect(screen.getAllByText(NOT_SET)).toHaveLength(9);
    // Only analytic accounts are offered; the groups of the chart are not.
    const options = within(pickerOf("IOF"))
      .getAllByRole("option")
      .map((option) => option.textContent);
    expect(options).toContain("1103 Clientes a receber");
    expect(options).toContain("4101 Despesas bancárias");
    expect(options.some((text) => text?.startsWith("41 "))).toBe(false);
    expect(options.some((text) => text?.startsWith("1 "))).toBe(false);
  });

  test("c6 choosing 1103 on the card machine sends the PUT and says it is saved", async () => {
    const { requests } = openClient();
    await openSection();
    const save = saveOf("Vendas na maquininha de cartão") as HTMLButtonElement;
    expect(save.disabled).toBe(true);

    fireEvent.change(pickerOf("Vendas na maquininha de cartão"), { target: { value: "1103" } });
    expect(save.disabled).toBe(false);
    fireEvent.click(save);

    expect(await screen.findByText(SAVED)).toBeTruthy();
    expect(requests).toContainEqual({
      method: "PUT",
      path: `${BASE}/rule-accounts/maquininha`,
      body: { account_code: "1103" },
    });
    expect(requests.filter((request) => request.method === "PUT")).toHaveLength(1);
    expect(pickerOf("Vendas na maquininha de cartão").value).toBe("1103");
  });

  test("c6 the two partner lines send the PUT of their direction", async () => {
    const { requests } = openClient();
    await openSection();

    fireEvent.change(pickerOf("Retirada do sócio"), { target: { value: "4104" } });
    fireEvent.click(saveOf("Retirada do sócio"));
    await waitFor(() =>
      expect(requests).toContainEqual({
        method: "PUT",
        path: `${BASE}/partner-accounts/saida`,
        body: { account_code: "4104" },
      }),
    );

    fireEvent.change(pickerOf("Entrada de dinheiro do sócio"), { target: { value: "1103" } });
    fireEvent.click(saveOf("Entrada de dinheiro do sócio"));
    await waitFor(() =>
      expect(requests).toContainEqual({
        method: "PUT",
        path: `${BASE}/partner-accounts/entrada`,
        body: { account_code: "1103" },
      }),
    );
  });

  test("c6 without a chart shows the warning and disables the selects", async () => {
    const { requests } = openClient({ chart: [] });
    fireEvent.click(await screen.findByRole("button", { name: OPEN }));

    expect(await screen.findByText(NO_CHART)).toBeTruthy();
    const pickers = screen.getAllByRole("combobox") as HTMLSelectElement[];
    expect(pickers).toHaveLength(11);
    expect(pickers.every((picker) => picker.disabled)).toBe(true);
    expect(requests.some((request) => request.method === "PUT")).toBe(false);
  });

  test("c6 a refusal of the API is shown as it came and the line is not marked as saved", async () => {
    openClient({ refuse: true });
    await openSection();

    fireEvent.change(pickerOf("IOF"), { target: { value: "4101" } });
    fireEvent.click(saveOf("IOF"));

    expect((await screen.findByRole("alert")).textContent).toContain(REFUSED);
    expect(screen.queryByText(SAVED)).toBeNull();
  });
});
