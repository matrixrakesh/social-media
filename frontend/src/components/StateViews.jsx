import { extractErrorMessage } from "../services/apiClient";

export function LoadingState({ message = "Loading..." }) {
  return (
    <div className="card" role="status" aria-live="polite" style={{ color: "var(--muted)" }}>
      {message}
    </div>
  );
}

export function EmptyState({ title, description, action = null }) {
  return (
    <div className="card" style={{ textAlign: "center", padding: "2rem 1rem" }}>
      <h2 style={{ marginTop: 0 }}>{title}</h2>
      {description && <p style={{ color: "var(--muted)" }}>{description}</p>}
      {action}
    </div>
  );
}

export function ErrorBanner({ error }) {
  if (!error) return null;
  return (
    <div className="alert alert-error" role="alert">
      {extractErrorMessage(error)}
    </div>
  );
}
