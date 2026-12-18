import { useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { BrandLogo } from "../../components/BrandLogo";
import { ErrorBanner } from "../../components/StateViews";
import { useAuth } from "../../hooks/useAuth";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const redirectTo = location.state?.from?.pathname || "/";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await login(email, password);
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="card" style={{ maxWidth: "420px", margin: "2rem auto" }}>
      <div style={{ marginBottom: "0.75rem" }}>
        <BrandLogo size={38} />
      </div>
      <h1 style={{ marginTop: 0 }}>Sign in to PulseCircle</h1>
      <ErrorBanner error={error} />
      <form onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="login-email">Email</label>
          <input
            id="login-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="login-password">Password</label>
          <input
            id="login-password"
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
        </div>
        <button type="submit" className="btn" style={{ width: "100%" }} disabled={submitting}>
          {submitting ? "Signing in..." : "Sign in"}
        </button>
      </form>
      <p style={{ marginBottom: 0, marginTop: "1rem", color: "var(--muted)" }}>
        <Link to="/forgot-password">Forgot password?</Link> · <Link to="/verify-email">Verify email</Link>
      </p>
      <p style={{ marginBottom: 0, marginTop: "0.55rem", color: "var(--muted)" }}>
        New to PulseCircle? <Link to="/register">Create an account</Link>
      </p>
    </div>
  );
}
