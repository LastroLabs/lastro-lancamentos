// @vitest-environment jsdom
// @vitest-environment-options { "url": "http://localhost:5173/" }
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import { createApiClient } from "../src/api/client";
import type { components } from "../src/api/schema";
import { InvitationPanel } from "../src/components/InvitationPanel";
import { createAppRouter } from "../src/router";

// Synthetic data only.
const CLIENT = { id: "client-1", name: "CLIENTE SINTETICO 1", cnpj: "00000000000000", partners: [] };
const LINK = { id: "l1", code: "abc123", period: "10/2026", expires_at: "2026-12-10T17:05:00Z" };
const IDENTITY = {
  username: "contador_a",
  name: "CONTADOR SINTETICO",
  role: "accountant" as const,
  firm_id: "firm-1",
  firm_name: "ESCRITORIO SINTETICO",
};
const INVITATION: components["schemas"]["InvitationResponse"] = {
  id: "inv-1",
  name: "CONTADOR SINTETICO",
  username: "contador_teste",
  role: "accountant",
  status: "convite_pendente",
  invitation_code: "codigo-teste",
  invitation_path: "/convite/codigo-teste",
  expires_at: "2026-12-10T17:05:00Z",
};

function openClientDetails() {
  const apiClient = createApiClient({
    baseUrl: "http://api.test",
    fetch: async (request) => {
      const path = new URL(request.url).pathname;
      if (request.method === "GET" && path === "/api/v1/session") return Response.json(IDENTITY);
      if (request.method === "GET" && path === "/api/v1/clients/client-1") return Response.json(CLIENT);
      if (request.method === "GET" && path === "/api/v1/clients/client-1/bank-accounts") return Response.json([]);
      if (request.method === "POST" && path === "/api/v1/clients/client-1/links") return Response.json(LINK);
      return Response.json(
        { type: "about:blank", title: "Não encontrado", status: 404, detail: "Sem dado." },
        { status: 404, headers: { "content-type": "application/problem+json" } },
      );
    },
  });
  const history = createMemoryHistory({ initialEntries: ["/contador/clientes/client-1"] });
  const router = createAppRouter({ history, apiClient, now: new Date("2026-12-01T12:00:00Z") });
  render(<RouterProvider router={router} />);
}

async function generateClientLink() {
  openClientDetails();
  await screen.findByLabelText("Competência do link");
  fireEvent.click(screen.getByRole("button", { name: "Gerar link do mês" }));
}

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

async function loadBuildPublicUrl(): Promise<(path: string) => string> {
  const modulePath = "../src/format/publicUrl";
  const loaded = (await import(/* @vite-ignore */ modulePath)) as { buildPublicUrl: (path: string) => string };
  return loaded.buildPublicUrl;
}

describe("WEB-06 public link URL", () => {
  test("c5 without VITE_PUBLIC_APP_URL buildPublicUrl, client link and invitation keep window.location.origin", async () => {
    vi.stubEnv("VITE_PUBLIC_APP_URL", "");
    const writeText = vi.fn(async (_value: string) => {});
    vi.stubGlobal("navigator", { clipboard: { writeText } });
    expect(window.location.origin).toBe("http://localhost:5173");

    const buildPublicUrl = await loadBuildPublicUrl();
    expect(buildPublicUrl("/enviar/abc123")).toBe("http://localhost:5173/enviar/abc123");
    expect(buildPublicUrl("/convite/codigo-teste")).toBe("http://localhost:5173/convite/codigo-teste");

    await generateClientLink();
    const expectedClientUrl = "http://localhost:5173/enviar/abc123";
    expect(await screen.findByText(expectedClientUrl)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Copiar" }));
    expect(await screen.findByText("Link copiado.")).toBeTruthy();
    expect(writeText).toHaveBeenCalledWith(expectedClientUrl);

    cleanup();
    render(<InvitationPanel invitation={INVITATION} replaced={false} onHide={vi.fn()} />);
    const expectedInviteUrl = "http://localhost:5173/convite/codigo-teste";
    const inviteInput = screen.getByLabelText("Link do convite") as HTMLInputElement;
    expect(inviteInput.value).toBe(expectedInviteUrl);
    fireEvent.click(screen.getByRole("button", { name: "Copiar" }));
    expect(await screen.findByText("Link copiado.")).toBeTruthy();
    expect(writeText).toHaveBeenCalledWith(expectedInviteUrl);
  });

  test("c5 whitespace-only VITE_PUBLIC_APP_URL falls back to window.location.origin", async () => {
    vi.stubEnv("VITE_PUBLIC_APP_URL", "   ");

    const buildPublicUrl = await loadBuildPublicUrl();
    expect(buildPublicUrl("/enviar/abc123")).toBe("http://localhost:5173/enviar/abc123");

    await generateClientLink();
    expect(await screen.findByText("http://localhost:5173/enviar/abc123")).toBeTruthy();

    cleanup();
    render(<InvitationPanel invitation={INVITATION} replaced={false} onHide={vi.fn()} />);
    const inviteInput = screen.getByLabelText("Link do convite") as HTMLInputElement;
    expect(inviteInput.value).toBe("http://localhost:5173/convite/codigo-teste");
  });

  test("c6 configured VITE_PUBLIC_APP_URL applies to client link and invitation without double slash", async () => {
    vi.stubEnv("VITE_PUBLIC_APP_URL", "https://exemplo.trycloudflare.com/");
    const writeText = vi.fn(async (_value: string) => {});
    vi.stubGlobal("navigator", { clipboard: { writeText } });

    await generateClientLink();
    const expectedClientUrl = "https://exemplo.trycloudflare.com/enviar/abc123";
    expect(await screen.findByText(expectedClientUrl)).toBeTruthy();
    expect(screen.queryByText(/\/\/enviar\//)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Copiar" }));
    expect(await screen.findByText("Link copiado.")).toBeTruthy();
    expect(writeText).toHaveBeenCalledWith(expectedClientUrl);

    cleanup();
    render(<InvitationPanel invitation={INVITATION} replaced={false} onHide={vi.fn()} />);
    const expectedInviteUrl = "https://exemplo.trycloudflare.com/convite/codigo-teste";
    const inviteInput = screen.getByLabelText("Link do convite") as HTMLInputElement;
    expect(inviteInput.value).toBe(expectedInviteUrl);
    fireEvent.click(screen.getByRole("button", { name: "Copiar" }));
    expect(await screen.findByText("Link copiado.")).toBeTruthy();
    expect(writeText).toHaveBeenCalledWith(expectedInviteUrl);
  });

  test("c6 trims whitespace and strips multiple trailing slashes from VITE_PUBLIC_APP_URL", async () => {
    vi.stubEnv("VITE_PUBLIC_APP_URL", "  https://exemplo.trycloudflare.com///  ");

    await generateClientLink();
    expect(await screen.findByText("https://exemplo.trycloudflare.com/enviar/abc123")).toBeTruthy();

    cleanup();
    render(<InvitationPanel invitation={INVITATION} replaced={false} onHide={vi.fn()} />);
    const inviteInput = screen.getByLabelText("Link do convite") as HTMLInputElement;
    expect(inviteInput.value).toBe("https://exemplo.trycloudflare.com/convite/codigo-teste");
  });
});
