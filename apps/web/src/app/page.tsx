"use client";

import { FormEvent, useEffect, useState } from "react";
import {
  AuthResponse,
  createWorkspace,
  getWorkspaces,
  login,
  register,
  Workspace,
} from "@/lib/api";

export default function Home() {
  const [session, setSession] = useState<AuthResponse | null>(null);
  const [isRegistering, setIsRegistering] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [workspaceName, setWorkspaceName] = useState("");
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!session) return;
    let active = true;
    getWorkspaces(session.access_token)
      .then((items) => {
        if (active) setWorkspaces(items);
      })
      .catch((requestError: unknown) => {
        if (active) {
          setError(
            requestError instanceof Error ? requestError.message : "Could not load workspaces.",
          );
        }
      });
    return () => {
      active = false;
    };
  }, [session]);

  async function submitCredentials(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      const nextSession = isRegistering
        ? await register(email, password)
        : await login(email, password);
      setSession(nextSession);
      setPassword("");
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Authentication failed.");
    } finally {
      setLoading(false);
    }
  }

  async function submitWorkspace(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!session) return;
    setLoading(true);
    setError("");
    try {
      const workspace = await createWorkspace(session.access_token, workspaceName);
      setWorkspaces((current) => [...current, workspace]);
      setWorkspaceName("");
    } catch (requestError) {
      setError(requestError instanceof Error ? requestError.message : "Could not create workspace.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="auth-page">
      <div className="auth-shell">
        <header className="brand">
          <div className="brand-mark" aria-hidden="true">W</div>
          <span>WiseFlow</span>
        </header>
        {session ? (
          <section className="panel" aria-labelledby="workspace-title">
            <div className="panel-heading">
              <div>
                <p className="eyebrow">YOUR ACCOUNT</p>
                <h1 id="workspace-title">Welcome to WiseFlow</h1>
                <p className="subtle">{session.user.email}</p>
              </div>
              <button
                className="button button-secondary"
                onClick={() => {
                  setSession(null);
                  setWorkspaces([]);
                  setError("");
                }}
                type="button"
              >
                Sign out
              </button>
            </div>
            <form className="workspace-form" onSubmit={submitWorkspace}>
              <label htmlFor="workspace-name">Create a workspace</label>
              <div className="inline-form">
                <input
                  autoComplete="organization"
                  id="workspace-name"
                  maxLength={200}
                  onChange={(event) => setWorkspaceName(event.target.value)}
                  placeholder="e.g. Contract research"
                  required
                  value={workspaceName}
                />
                <button className="button" disabled={loading} type="submit">
                  Create
                </button>
              </div>
            </form>
            <h2 className="list-title">Your workspaces</h2>
            {workspaces.length ? (
              <ul className="workspace-list">
                {workspaces.map((workspace) => (
                  <li key={workspace.id}>{workspace.name}</li>
                ))}
              </ul>
            ) : (
              <p className="empty-state">No workspaces yet. Create one to get started.</p>
            )}
            {error && <p className="error-message" role="alert">{error}</p>}
            <p className="session-note">Your sign-in lasts for this browser session. Signing out or refreshing clears it.</p>
          </section>
        ) : (
          <section className="panel auth-panel" aria-labelledby="auth-title">
            <p className="eyebrow">DOCUMENT RESEARCH, WITH EVIDENCE</p>
            <h1 id="auth-title">{isRegistering ? "Create your account" : "Sign in to WiseFlow"}</h1>
            <p className="subtle">
              {isRegistering
                ? "Create a workspace to begin organizing your research."
                : "Access your workspaces and continue your research."}
            </p>
            <form className="auth-form" onSubmit={submitCredentials}>
              <label htmlFor="email">Email</label>
              <input
                autoComplete="email"
                id="email"
                onChange={(event) => setEmail(event.target.value)}
                required
                type="email"
                value={email}
              />
              <label htmlFor="password">Password</label>
              <input
                autoComplete={isRegistering ? "new-password" : "current-password"}
                id="password"
                maxLength={128}
                minLength={isRegistering ? 12 : 1}
                onChange={(event) => setPassword(event.target.value)}
                required
                type="password"
                value={password}
              />
              {isRegistering && (
                <p className="field-note">Use at least 12 characters.</p>
              )}
              {error && <p className="error-message" role="alert">{error}</p>}
              <button className="button submit-button" disabled={loading} type="submit">
                {loading
                  ? "Please wait..."
                  : isRegistering
                    ? "Create account"
                    : "Sign in"}
              </button>
            </form>
            <p className="switch-mode">
              {isRegistering ? "Already have an account?" : "New to WiseFlow?"}{" "}
              <button
                className="text-button"
                onClick={() => {
                  setIsRegistering((current) => !current);
                  setError("");
                }}
                type="button"
              >
                {isRegistering ? "Sign in" : "Create an account"}
              </button>
            </p>
            <p className="session-note">
              WiseFlow is a research assistant, not a substitute for legal advice.
            </p>
          </section>
        )}
      </div>
    </main>
  );
}
