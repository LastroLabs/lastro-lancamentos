// @vitest-environment jsdom
import { createMemoryHistory, RouterProvider } from "@tanstack/react-router";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test } from "vitest";
import { createApiClient } from "../src/api/client";
import { createAppRouter } from "../src/router";

const CODE = "codigo-sintetico";
const CLIENT = "client-1";

function open(path: string) {
  const apiClient = createApiClient({
    baseUrl: "http://api.test",
    fetch: async (request) => {
      const route = new URL(request.url).pathname;
      if (route === "/api/v1/session")
        return Response.json({
          username: "contador_teste",
          name: "CONTADOR_TESTE",
          role: "accountant",
          firm_id: "firm-1",
          firm_name: "ESCRITORIO_TESTE",
        });
      if (route === `/api/v1/publico/${CODE}`)
        return Response.json({ client_name: "CLIENTE_TESTE", period: "11/2026", expires_at: "2026-12-10T12:00:00Z" });
      if (route === `/api/v1/publico/${CODE}/bank-accounts`) return Response.json([]);
      throw new Error(`Unexpected request ${request.method} ${route}`);
    },
  });
  const history = createMemoryHistory({ initialEntries: [path] });
  render(<RouterProvider router={createAppRouter({ history, apiClient })} />);
}

afterEach(cleanup);

test("c5 export page opens with its title", async () => {
  open(`/contador/clientes/${CLIENT}/exportacao/2026-11`);
  expect(await screen.findByRole("heading", { name: "Exportação" })).toBeTruthy();
});

test("c5 client page opens by the link and shows the questions section", async () => {
  open(`/enviar/${CODE}`);
  expect(await screen.findByText(/Ainda não há conta bancária cadastrada/)).toBeTruthy();
  expect(await screen.findByRole("heading", { name: "Perguntas" })).toBeTruthy();
});
