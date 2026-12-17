import { useEffect, useRef, useState } from "react";
import { EmptyState, ErrorBanner, LoadingState } from "../../components/StateViews";
import { UserAvatar } from "../../components/UserAvatar";
import { useAuth } from "../../hooks/useAuth";
import { getAccessToken } from "../../services/apiClient";
import { getConversations, getMessages, sendMessage } from "../../services/socialService";

export function MessagesPage() {
  const { user } = useAuth();
  const [conversations, setConversations] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [draft, setDraft] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const wsRef = useRef(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    getConversations()
      .then((data) => {
        if (!active) return;
        const list = data.results || [];
        setConversations(list);
        if (list[0]) setSelectedId(list[0].id);
      })
      .catch((err) => {
        if (active) setError(err);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    let active = true;
    getMessages(selectedId)
      .then((data) => {
        if (active) setMessages(data.results || []);
      })
      .catch((err) => {
        if (active) setError(err);
      });

    const token = getAccessToken();
    if (token && typeof WebSocket !== "undefined") {
      const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
      const wsUrl = `${proto}//${window.location.host}/ws/conversations/${selectedId}/?token=${encodeURIComponent(token)}`;
      const ws = new WebSocket(wsUrl);
      ws.onmessage = (evt) => {
        try {
          const payload = JSON.parse(evt.data);
          if (payload.type === "message.created" && payload.message) {
            setMessages((prev) =>
              prev.some((m) => m.id === payload.message.id) ? prev : [...prev, payload.message]
            );
          }
        } catch {
          // Ignore malformed frame
        }
      };
      wsRef.current = ws;
      return () => {
        active = false;
        ws.close();
        wsRef.current = null;
      };
    }

    return () => {
      active = false;
    };
  }, [selectedId]);

  async function handleSend(e) {
    e.preventDefault();
    if (!draft.trim() || !selectedId) return;
    setError(null);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({ type: "message.send", client_message_id: `${Date.now()}`, body: draft })
      );
      setDraft("");
      return;
    }
    try {
      const created = await sendMessage(selectedId, draft);
      setMessages((prev) => (prev.some((m) => m.id === created.id) ? prev : [...prev, created]));
      setDraft("");
    } catch (err) {
      setError(err);
    }
  }

  if (loading) return <LoadingState message="Loading messages..." />;

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Messages</h1>
      <ErrorBanner error={error} />
      {conversations.length === 0 ? (
        <EmptyState
          title="No conversations yet"
          description="Visit a friend's profile or connect with someone to start chatting."
        />
      ) : (
        <div style={{ display: "grid", gap: "1rem", gridTemplateColumns: "minmax(200px, 260px) 1fr" }}>
          <aside className="card" style={{ display: "grid", gap: "0.4rem", alignContent: "start" }}>
            <h2 style={{ marginTop: 0, fontSize: "1rem" }}>Threads</h2>
            {conversations.map((conv) => {
              const others = (conv.participants || []).filter((p) => p.id !== user?.id);
              const label = others.map((o) => `@${o.username}`).join(", ") || `Thread #${conv.id}`;
              return (
                <button
                  key={conv.id}
                  type="button"
                  className={conv.id === selectedId ? "btn" : "btn btn-secondary"}
                  style={{ justifyContent: "flex-start", gap: "0.55rem" }}
                  onClick={() => setSelectedId(conv.id)}
                >
                  {others[0] && <UserAvatar user={others[0]} size={26} />}
                  <span>{label}</span>
                </button>
              );
            })}
          </aside>

          <section className="card" style={{ display: "grid", gap: "0.75rem" }}>
            <div style={{ minHeight: "240px", maxHeight: "420px", overflowY: "auto", display: "grid", gap: "0.5rem", alignContent: "start" }}>
              {messages.map((m) => (
                <div
                  key={m.id}
                  style={{
                    padding: "0.55rem 0.75rem",
                    borderRadius: "8px",
                    background: m.sender.id === user?.id ? "#e6fffa" : "#f3f4f6",
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: "0.4rem", marginBottom: "0.2rem" }}>
                    <UserAvatar user={m.sender} size={22} />
                    <strong style={{ fontSize: "0.85rem" }}>@{m.sender.username}</strong>
                  </div>
                  <div>{m.body}</div>
                </div>
              ))}
            </div>
            <form onSubmit={handleSend} style={{ display: "flex", gap: "0.5rem" }}>
              <input
                aria-label="Message input"
                placeholder="Type a message..."
                value={draft}
                onChange={(e) => setDraft(e.target.value)}
                style={{ flex: 1, padding: "0.5rem 0.7rem", borderRadius: "8px", border: "1px solid #d1d5db" }}
              />
              <button type="submit" className="btn">Send</button>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}
