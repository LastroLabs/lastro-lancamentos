import { useNavigate, useRouterState } from "@tanstack/react-router";
import { type FormEvent, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import { Brand } from "../components/Brand";
import { ThemeToggle } from "../components/ThemeToggle";
import { copy } from "../copy";

export function SignIn({ apiClient }: { apiClient: ApiClient }) {
  const navigate = useNavigate();
  const search = useRouterState({ select: (state): Record<string, unknown> => state.location.search });
  const reason = typeof search.motivo === "string" ? search.motivo : "";
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/session", {
        body: { username, password },
      });
      if (!data) {
        setError(problemMessage(problem, response));
        return;
      }
      await navigate({ to: data.role === "manager" ? "/chefe" : "/contador" });
    } catch {
      setError(copy.general.networkError);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="sign-in-layout">
      <section className="sign-in-intro">
        <Brand />
        <h2>{copy.general.signInPromise}</h2>
      </section>
      <section className="sign-in-panel">
        <div className="sign-in-content">
          <div className="page-head">
            <ThemeToggle />
          </div>
          <h1>{copy.general.signIn}</h1>
          <p className="muted">{copy.general.signInDescription}</p>
          {(error || reason) && (
            <p className="alert" role="alert">
              {error || reason}
            </p>
          )}
          <form onSubmit={handleSubmit}>
            <div className="field">
              <label htmlFor="sign-in-username">{copy.general.username}</label>
              <input
                id="sign-in-username"
                autoComplete="username"
                value={username}
                onChange={(event) => setUsername(event.target.value)}
              />
            </div>
            <div className="field">
              <label htmlFor="sign-in-password">{copy.general.password}</label>
              <input
                id="sign-in-password"
                type="password"
                autoComplete="current-password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            </div>
            <button className="button button-primary" type="submit" disabled={busy}>
              {copy.general.signIn}
            </button>
          </form>
        </div>
      </section>
    </main>
  );
}
