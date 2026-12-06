// @vitest-environment jsdom
// PR #133 adjustments found by the WEB-06 diagnosis: proxy target (F7) and FastAPI 422 lists (F8).
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import { problemMessage } from "../src/api/problem";
import { copy } from "../src/copy";
import { createAppRouter } from "../src/router";

type FakeFetch = (request: Request) => Promise<Response>;

function open(path: string, fakeFetch: FakeFetch) {
  const apiClient = createApiClient({ baseUrl: "http://api.test", fetch: fakeFetch });
  const history = createMemoryHistory({ initialEntries: [path] });
  const router = createAppRouter({ history, apiClient });
  render(<RouterProvider router={router} />);
  return router;
}

/** A 422 as FastAPI sends it when the request body fails validation: `detail` is a list. */
function validationError() {
  return Response.json(
    {
      detail: [
        { loc: ["body", "username"], msg: "Field required", type: "missing", input: {} },
        { loc: ["body", "password"], msg: "Input should be a valid string", type: "string_type", input: 1 },
      ],
    },
    { status: 422 },
  );
}

async function proxyTarget(value: string | undefined): Promise<unknown> {
  vi.stubEnv("LASTRO_API_PROXY", value);
  vi.resetModules();
  const config = (await import("../vite.config")).default as { server?: { proxy?: Record<string, unknown> } };
  return config.server?.proxy?.["/api"];
}

async function signIn() {
  fireEvent.change(await screen.findByLabelText("Usuário"), { target: { value: "contador_a" } });
  fireEvent.change(screen.getByLabelText("Senha"), { target: { value: "senha-sintetica" } });
  fireEvent.click(screen.getByRole("button", { name: "Entrar" }));
}

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

describe("F7 dev server proxy target", () => {
  test("F7 uses LASTRO_API_PROXY when it is set", async () => {
    expect(await proxyTarget("http://api:8000")).toBe("http://api:8000");
  });

  test("F7 falls back to http://localhost:8000 when LASTRO_API_PROXY is not set", async () => {
    expect(await proxyTarget(undefined)).toBe("http://localhost:8000");
  });
});

describe("F8 FastAPI validation errors", () => {
  test("F8 problemMessage joins the msg of each item of a detail list", () => {
    const message = problemMessage(
      { detail: [{ msg: "Field required" }, { msg: "Input should be a valid string" }] },
      new Response(null, { status: 422 }),
    );
    expect(message).toContain("Field required");
    expect(message).toContain("Input should be a valid string");
    expect(message).not.toBe(copy.general.networkError);
  });

  test("F8 problemMessage keeps a text detail as it is", () => {
    const message = problemMessage(
      { detail: "Informe a competência no formato MM/AAAA." },
      new Response(null, { status: 422 }),
    );
    expect(message).toBe("Informe a competência no formato MM/AAAA.");
  });

  test("F8 sign in with a 422 detail list shows the validation message, not a connection failure", async () => {
    const router = open("/entrar", async () => validationError());
    await signIn();
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toContain("Field required");
    expect(alert.textContent).toContain("Input should be a valid string");
    expect(alert.textContent).not.toContain(copy.general.networkError);
    expect(router.state.location.pathname).toBe("/entrar");
  });

  test("F8 a real network failure still shows the connection message", async () => {
    open("/entrar", async () => {
      throw new TypeError("Failed to fetch");
    });
    await signIn();
    expect(await screen.findByRole("alert")).toHaveProperty("textContent", copy.general.networkError);
  });
});
