import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { BrandLogo } from "../../components/BrandLogo";
import { ErrorBanner } from "../../components/StateViews";
import { resendVerification, verifyEmail } from "../../services/authService";

export function VerifyEmailPage() {
  const [searchParams] = useSearchParams();
  const initialToken = searchParams.get("token") || "";
  const [token, setToken] = useState(initialToken);
  const [email, setEmail] = useState("");
  const [statusMessage, setStatusMessage] = useState("");
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!initialToken) return;
    let active = true;
    setSubmitting(true);
    verifyEmail(initialToken)
      .then((res) => {
        if (active) setStatusMessage(res.detail || "Email verified successfully.");
      })
      .catch((err) => {
        if (active) setError(err);
      })
      .finally(() => {
        if (active) setSubmitting(false);
      });
    return () => {
      active = false;
    };
  }, [initialToken]);

  async function handleVerify(e) {
    e.preventDefault();
    if (!token.trim()) return;
    setSubmitting(true);
    setError(null);
    setStatusMessage("");
    try {
      const res = await verifyEmail(token.trim());
      setStatusMessage(res.detail || "Email verified successfully.");
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleResend(e) {
    e.preventDefault();
    if (!email.trim()) return;
    setSubmitting(true);
    setError(null);
    setStatusMessage("");
    try {
      const res = await resendVerification(email.trim());
      setStatusMessage(res.detail || "Verification link sent if account is eligible.");
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="card" style={{ maxWidth: "460px", margin: "2rem auto" }}>
      <div style={{ marginBottom: "0.75rem" }}>
        <BrandLogo size={38} />
      </div>
      <h1 style={{ marginTop: 0 }}>Verify your email</h1>
      <ErrorBanner error={error} />
      {statusMessage && (
        <div className="alert alert-success" role="status">
          {statusMessage}
        </div>
      )}

      <form onSubmit={handleVerify}>
        <div className="field">
          <label htmlFor="verify-token">Verification Token</label>
          <input
            id="verify-token"
            required
            placeholder="Paste verification token..."
            value={token}
            onChange={(e) => setToken(e.target.value)}
          />
        </div>
        <button type="submit" className="btn" style={{ width: "100%" }} disabled={submitting}>
          {submitting ? "Verifying..." : "Verify Email"}
        </button>
      </form>

      <hr style={{ margin: "1.25rem 0", border: "none", borderTop: "1px solid var(--border)" }} />

      <form onSubmit={handleResend}>
        <div className="field">
          <label htmlFor="resend-email">Need a new verification link?</label>
          <input
            id="resend-email"
            type="email"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </div>
        <button type="submit" className="btn btn-secondary" style={{ width: "100%" }} disabled={submitting}>
          Resend Verification Link
        </button>
      </form>

      <p style={{ marginBottom: 0, marginTop: "1rem", color: "var(--muted)" }}>
        Ready to continue? <Link to="/login">Sign in</Link>
      </p>
    </div>
  );
}
