import { FormEvent, useState } from "react";
import { Layers } from "lucide-react";
import type { HealthResponse } from "../api/client";

interface LoginPageProps {
  health?: HealthResponse;
  onLogin: (email: string, password: string) => Promise<void>;
}

export function LoginPage({ health, onLogin }: LoginPageProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setPending(true);
    try {
      await onLogin(email, password);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setPending(false);
    }
  };

  return (
    <div className="login-page">
      <form className="login-card" onSubmit={handleSubmit}>
        <div className="brand" style={{ fontSize: 18 }}>
          <Layers size={20} color="#3b82f6" />
          <span>immich-add-ons</span>
        </div>
        <p style={{ margin: 0, fontSize: 13, color: "var(--text-secondary)" }}>
          Sign in with your Immich account. Your permissions and ratings sync directly with
          Immich and disk <code>.xmp</code> sidecars.
        </p>

        {health && (
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
            <span className={`badge-pill ${health.immich_reachable ? "ok" : "error"}`}>
              {health.immich_reachable
                ? `Immich v${health.immich_version}`
                : "Immich unreachable"}
            </span>
            <span className="badge-pill">{health.immich_url}</span>
          </div>
        )}

        <label style={{ display: "flex", flexDirection: "column", gap: 4, fontSize: 13 }}>
          <span>Immich Email</span>
          <input
            className="input"
            type="email"
            required
            autoFocus
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
          />
        </label>

        <label style={{ display: "flex", flexDirection: "column", gap: 4, fontSize: 13 }}>
          <span>Password</span>
          <input
            className="input"
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </label>

        {error && (
          <div style={{ color: "#fca5a5", fontSize: 13 }} role="alert">
            {error}
          </div>
        )}

        <button className="btn primary" type="submit" disabled={pending}>
          {pending ? "Signing in..." : "Sign in to Immich"}
        </button>
      </form>
    </div>
  );
}
