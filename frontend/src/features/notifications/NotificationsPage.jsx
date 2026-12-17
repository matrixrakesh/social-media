import { useEffect, useState } from "react";
import { EmptyState, ErrorBanner, LoadingState } from "../../components/StateViews";
import {
  getNotifications,
  markAllNotificationsRead,
  markNotificationRead,
} from "../../services/socialService";

export function NotificationsPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      const data = await getNotifications();
      setItems(data.results || []);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  if (loading) return <LoadingState message="Loading notifications..." />;

  return (
    <div style={{ display: "grid", gap: "1rem", maxWidth: "680px", margin: "0 auto" }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h1 style={{ margin: 0 }}>Notifications</h1>
        {items.some((n) => !n.is_read) && (
          <button
            type="button"
            className="btn btn-secondary"
            onClick={async () => {
              await markAllNotificationsRead().catch(setError);
              load();
            }}
          >
            Mark all read
          </button>
        )}
      </div>
      <ErrorBanner error={error} />

      {items.length === 0 ? (
        <EmptyState title="No notifications" description="You are all caught up." />
      ) : (
        items.map((n) => (
          <div
            key={n.id}
            className="card"
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              gap: "0.75rem",
              borderLeft: n.is_read ? undefined : "4px solid var(--primary)",
            }}
          >
            <div>
              <div>{n.summary}</div>
              <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>
                {new Date(n.created_at).toLocaleString()}
              </div>
            </div>
            {!n.is_read && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={async () => {
                  await markNotificationRead(n.id).catch(setError);
                  load();
                }}
              >
                Mark read
              </button>
            )}
          </div>
        ))
      )}
    </div>
  );
}
