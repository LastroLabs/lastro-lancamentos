import { Link, useNavigate } from "@tanstack/react-router";
import { type FormEvent, useEffect, useId, useRef, useState } from "react";
import type { ApiClient } from "../api/client";
import { problemMessage } from "../api/problem";
import { Banner } from "../components/Banner";
import { Brand } from "../components/Brand";
import { ThemeToggle } from "../components/ThemeToggle";
import { copy } from "../copy";

export interface InvitationProps {
  apiClient: ApiClient;
  /** Secret from the address; it is only sent in the body of the acceptance. */
  code: string;
}

/** Public page where the invited person creates the password. No session and no call on open. */
export function Invitation({ apiClient, code }: InvitationProps) {
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [repeat, setRepeat] = useState("");
  const [error, setError] = useState("");
  // Filled when the server says the invitation is no longer valid; the form goes away.
  const [deadMessage, setDeadMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const deadRef = useRef<HTMLDivElement>(null);
  const submitRef = useRef<HTMLButtonElement>(null);
  const usernameId = useId();
  const usernameHintId = useId();
  const passwordId = useId();
  const passwordHintId = useId();
  const repeatId = useId();

  useEffect(() => {
    if (deadMessage) deadRef.current?.focus();
  }, [deadMessage]);

  // A disabled button loses the focus; give it back when sending ends in an error.
  useEffect(() => {
    if (!busy && error && document.activeElement === document.body) submitRef.current?.focus();
  }, [busy, error]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    if (password !== repeat) {
      setError(copy.general.passwordMismatch);
      return;
    }
    setBusy(true);
    setError("");
    try {
      const {
        data,
        error: problem,
        response,
      } = await apiClient.POST("/api/v1/invitations/accept", {
        body: { invitation_code: code, username, password },
      });
      if (data) {
        // Replacing takes the code out of the browser history.
        await navigate({ to: "/entrar", state: { aviso: data.message }, replace: true });
      } else if (response.status === 404) {
        setPassword("");
        setRepeat("");
        setDeadMessage(problemMessage(problem, response));
      } else {
        setError(problemMessage(problem, response));
      }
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
          <h1>{copy.general.invitation}</h1>
          <p className="muted">{copy.general.invitationIntro}</p>
          {deadMessage ? (
            <div ref={deadRef} tabIndex={-1}>
              <Banner role="alert">{deadMessage}</Banner>
              <p>{copy.general.invitationRetry}</p>
              <Link className="button" to="/entrar">
                {copy.general.goToSignIn}
              </Link>
            </div>
          ) : (
            <>
              {error && <Banner role="alert">{error}</Banner>}
              <form noValidate onSubmit={handleSubmit}>
                <div className="field">
                  <label htmlFor={usernameId}>{copy.general.username}</label>
                  <input
                    id={usernameId}
                    autoComplete="username"
                    autoCapitalize="none"
                    autoCorrect="off"
                    spellCheck={false}
                    aria-describedby={usernameHintId}
                    value={username}
                    onChange={(event) => setUsername(event.target.value)}
                  />
                  <p className="field-hint" id={usernameHintId}>
                    {copy.general.invitationUsernameHint}
                  </p>
                </div>
                <div className="field">
                  <label htmlFor={passwordId}>{copy.general.password}</label>
                  <input
                    id={passwordId}
                    type="password"
                    autoComplete="new-password"
                    aria-describedby={passwordHintId}
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                  />
                  <p className="field-hint" id={passwordHintId}>
                    {copy.general.passwordHint}
                  </p>
                </div>
                <div className="field">
                  <label htmlFor={repeatId}>{copy.general.repeatPassword}</label>
                  <input
                    id={repeatId}
                    type="password"
                    autoComplete="new-password"
                    value={repeat}
                    onChange={(event) => setRepeat(event.target.value)}
                  />
                </div>
                <button ref={submitRef} className="button button-primary" type="submit" disabled={busy}>
                  {copy.general.createPassword}
                </button>
              </form>
            </>
          )}
        </div>
      </section>
    </main>
  );
}
