// @vitest-environment jsdom
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

const CLIENT = { id: "client-1", name: "CLIENTE SINTETICO 1", cnpj: "00000000000000", partners: [] };
const LINK = { id: "l1", code: "abc123", period: "10/2026", expires_at: "2026-12-10T17:05:00Z" };
type FakeFetch = (request: Request) => Promise<Response>;

function problem(status: number, detail: string) {
  return Response.json(
    { type: "about:blank", title: "Pedido recusado", status, detail },
    { status, headers: { "content-type": "application/problem+json" } },
  );
}

function open(fakeFetch: FakeFetch) {
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch: fakeFetch });
  const history = createMemoryHistory({ initialEntries: ["/contador/clientes/client-1"] });
  const router = createAppRouter({ history, apiClient, now: new Date("2026-12-01T12:00:00Z") });
  render(<RouterProvider router={router} />);
}

function baseFetch(onRequest: FakeFetch): FakeFetch {
  return async (request) => {
    const path = new URL(request.url).pathname;
    if (request.method === "GET" && path === "/api/v1/clients/client-1") return Response.json(CLIENT);
    if (request.method === "GET" && path === "/api/v1/clients/client-1/bank-accounts") return Response.json([]);
    return onRequest(request);
  };
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("WEB-03 monthly client link", () => {
  test("c6 defaults to previous month and refuses an invalid period without POST", async () => {
    const posts: unknown[] = [];
    open(
      baseFetch(async (request) => {
        if (request.method === "POST") {
          posts.push(await request.json());
          return Response.json(LINK);
        }
        throw new Error("Unexpected request");
      }),
    );
    const period = await screen.findByLabelText("Competência do link");
    expect(period).toHaveProperty("value", "11/2026");
    fireEvent.change(period, { target: { value: "10/2026" } });
    fireEvent.click(screen.getByRole("button", { name: "Gerar link do mês" }));
    await screen.findByText("Vale até 10/12/2026");
    expect(posts).toContainEqual({ period: "10/2026" });
    fireEvent.change(period, { target: { value: "13/2026" } });
    fireEvent.click(screen.getByRole("button", { name: "Gerar link do mês" }));
    expect(await screen.findByText("Escolha um mês válido.")).toBeTruthy();
    expect(posts).toHaveLength(1);
  });

  test("c7 shows the full URL and copies it", async () => {
    const writeText = vi.fn(async (_value: string) => {});
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    open(baseFetch(async () => Response.json(LINK)));
    await screen.findByLabelText("Competência do link");
    fireEvent.click(screen.getByRole("button", { name: "Gerar link do mês" }));
    const address = `${window.location.origin}/enviar/abc123`;
    expect(await screen.findByText(address)).toBeTruthy();
    expect(screen.getByText("Vale até 10/12/2026")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Copiar" }));
    expect(await screen.findByText("Link copiado.")).toBeTruthy();
    expect(writeText).toHaveBeenCalledWith(address);
  });

  test("c8 invalidation calls DELETE and removes the URL", async () => {
    const calls: string[] = [];
    open(
      baseFetch(async (request) => {
        calls.push(`${request.method} ${new URL(request.url).pathname}`);
        if (request.method === "POST") return Response.json(LINK);
        if (request.method === "DELETE") return new Response(null, { status: 204 });
        throw new Error("Unexpected request");
      }),
    );
    await screen.findByLabelText("Competência do link");
    fireEvent.click(screen.getByRole("button", { name: "Gerar link do mês" }));
    await screen.findByText(`${window.location.origin}/enviar/abc123`);
    fireEvent.click(screen.getByRole("button", { name: "Invalidar" }));
    expect(await screen.findByText("Link invalidado. Gere outro quando precisar.")).toBeTruthy();
    expect(screen.queryByText(`${window.location.origin}/enviar/abc123`)).toBeNull();
    expect(calls).toContain("DELETE /api/v1/clients/client-1/links/l1");
  });

  test.each([
    [403, "Atribua este cliente a você para fazer isso."],
    [422, "Informe a competência no formato MM/AAAA."],
  ])("c9 API %i shows its Portuguese detail", async (status, detail) => {
    open(baseFetch(async () => problem(status, detail)));
    await screen.findByLabelText("Competência do link");
    fireEvent.click(screen.getByRole("button", { name: "Gerar link do mês" }));
    expect(await screen.findByRole("alert")).toHaveProperty("textContent", detail);
  });

  test("c9 network failure shows a useful Portuguese message", async () => {
    open(
      baseFetch(async () => {
        throw new TypeError("Failed to fetch");
      }),
    );
    await screen.findByLabelText("Competência do link");
    fireEvent.click(screen.getByRole("button", { name: "Gerar link do mês" }));
    expect(await screen.findByRole("alert")).toHaveProperty(
      "textContent",
      "Não foi possível falar com o Lastro. Confira sua conexão e tente de novo.",
    );
  });
});
