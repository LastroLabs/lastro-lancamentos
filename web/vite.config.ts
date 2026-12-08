import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/api": process.env.LASTRO_API_PROXY ?? "http://localhost:8000" },
  },
  test: {
    include: ["tests/**/*.test.{ts,tsx}"],
    setupFiles: ["./vitest.setup.ts"],
    // Folga para máquina ocupada (ver vitest.setup.ts); o padrão é 5 s por teste.
    testTimeout: 30_000,
    hookTimeout: 30_000,
  },
});
