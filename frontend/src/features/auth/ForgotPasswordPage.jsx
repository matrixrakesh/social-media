import { useState } from "react";
import { Link } from "react-router-dom";
import { BrandLogo } from "../../components/BrandLogo";
import { ErrorBanner } from "../../components/StateViews";
import { requestPasswordReset } from "../../services/authService";

export function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [error, setError] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setStatusMessage("");
    try {
      const res = await requestPasswordReset(email.trim());
      setStatusMessage(
        res.detail || "If an active account exists for that email, a reset link has been sent."
      );
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="card" style={{ maxWidth: "440px", margin: "2rem auto" }}>
      <div style={{ marginBottom: "0.75rem" }}>
        <BrandLogo size={38} />
      </div>
      <h1 style={{ marginTop: 0 }}>Reset your password</h1>
      <ErrorBanner error={error} />
      {statusMessage && (
        <div className="alert alert-success" role="status">
          {statusMessage}
        </div>
      )}
      <form onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="reset-email">Account Email</label>
          <input
            id="reset-email"
            type="email"
            required
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <button type="submit" className="btn" style={{ width: "100%" }} disabled={submitting}>
          {submitting ? "Sending reset link..." : "Send Reset Link"}
        </button>
      </form>
      <p style={{ marginBottom: 0, marginTop: "1rem", color: "var(--muted)" }}>
        Remembered your password? <Link to="/login">Sign in</Link>
      </p>
    </div>
  );
}
