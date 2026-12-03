import { Link, useNavigate, useRouterState } from "@tanstack/react-router";
import { type FormEvent, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import { Brand } from "../components/Brand";
import { ThemeToggle } from "../components/ThemeToggle";
import { copy } from "../copy";

export function SignIn({ apiClient }: { apiClient: ApiClient }) {
  const navigate = useNavigate();
  const navState = useRouterState({ select: (state) => state.location.state });
  const reason = typeof navState.motivo === "string" ? navState.motivo : "";
  const notice = typeof navState.aviso === "string" ? navState.aviso : "";
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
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
        <div className="sign-in-bar">
          <Brand variant="dark" height={44} />
          <span className="sign-in-bar-toggle">
            <ThemeToggle />
          </span>
        </div>
        <h2>{copy.general.signInPromise}</h2>
      </section>
      <section className="sign-in-panel">
        <div className="sign-in-content">
          <div className="page-head">
            <Link className="sign-in-back" to="/">
              {copy.general.backToSite}
            </Link>
            <span className="sign-in-panel-toggle">
              <ThemeToggle />
            </span>
          </div>
          <h1>{copy.general.signIn}</h1>
          <p className="muted">{copy.general.signInDescription}</p>
          {(error || reason) && (
            <p className="alert" role="alert">
              {error || reason}
            </p>
          )}
          {!error && !reason && notice && (
            <p className="alert success" role="status">
              {notice}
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
              <div className="password-control">
                <input
                  id="sign-in-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                />
                <button
                  type="button"
                  className="password-toggle"
                  aria-label={copy.general[showPassword ? "hidePassword" : "showPassword"]}
                  aria-pressed={showPassword}
                  onClick={() => setShowPassword((current) => !current)}
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
                    <path
                      d="M2.5 12s3.5-5 9.5-5 9.5 5 9.5 5-3.5 5-9.5 5-9.5-5-9.5-5Z"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="1.7"
                    />
                    <circle cx="12" cy="12" r="2.5" fill="none" stroke="currentColor" strokeWidth="1.7" />
                  </svg>
                </button>
              </div>
            </div>
            <button className="button button-primary" type="submit" disabled={busy}>
              {copy.general.signIn}
            </button>
          </form>
          <p className="sign-in-help">{copy.general.accessHelp}</p>
        </div>
      </section>
    </main>
  );
}
