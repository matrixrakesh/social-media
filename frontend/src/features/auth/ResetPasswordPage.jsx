import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { BrandLogo } from "../../components/BrandLogo";
import { ErrorBanner } from "../../components/StateViews";
import { confirmPasswordReset } from "../../services/authService";

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams();
  const [uid, setUid] = useState(searchParams.get("uid") || "");
  const [token, setToken] = useState(searchParams.get("token") || "");
  const [newPassword, setNewPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [statusMessage, setStatusMessage] = useState("");
  const [error, setError] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setStatusMessage("");
    try {
      const res = await confirmPasswordReset({ uid, token: token.trim(), new_password: newPassword });
      setStatusMessage(res.detail || "Password has been reset.");
      setNewPassword("");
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
      <h1 style={{ marginTop: 0 }}>Choose a new password</h1>
      <ErrorBanner error={error} />
      {statusMessage && (
        <div className="alert alert-success" role="status">
          {statusMessage}
        </div>
      )}
      <form onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="confirm-uid">User ID</label>
          <input
            id="confirm-uid"
            type="number"
            min={1}
            required
            value={uid}
            onChange={(e) => setUid(e.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="confirm-token">Reset Token</label>
          <input
            id="confirm-token"
            required
            value={token}
            onChange={(e) => setToken(e.target.value)}
          />
        </div>
        <div className="field">
          <label htmlFor="confirm-password">New Password</label>
          <input
            id="confirm-password"
            type="password"
            minLength={8}
            required
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
          />
        </div>
        <button type="submit" className="btn" style={{ width: "100%" }} disabled={submitting}>
          {submitting ? "Updating password..." : "Reset Password"}
        </button>
      </form>
      <p style={{ marginBottom: 0, marginTop: "1rem", color: "var(--muted)" }}>
        Back to <Link to="/login">Sign in</Link>
      </p>
    </div>
  );
}
