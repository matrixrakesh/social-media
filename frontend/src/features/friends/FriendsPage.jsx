import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ErrorBanner, LoadingState } from "../../components/StateViews";
import { UserAvatar } from "../../components/UserAvatar";
import {
  blockUser,
  getBlockedUsers,
  getFriendRequests,
  getFriends,
  getFriendSuggestions,
  removeFriend,
  respondFriendRequest,
  sendFriendRequest,
  unblockUser,
} from "../../services/socialService";

export function FriendsPage() {
  const [friends, setFriends] = useState([]);
  const [receivedRequests, setReceivedRequests] = useState([]);
  const [sentRequests, setSentRequests] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [blocked, setBlocked] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [feedback, setFeedback] = useState("");
  const [busyUserId, setBusyUserId] = useState(null);

  async function loadAll(clearAlerts = false) {
    if (clearAlerts) {
      setError(null);
      setFeedback("");
    }
    try {
      const [frList, recList, sentList, sugList, blkList] = await Promise.all([
        getFriends(),
        getFriendRequests("received"),
        getFriendRequests("sent"),
        getFriendSuggestions(),
        getBlockedUsers(),
      ]);
      setFriends(frList.results || []);
      setReceivedRequests(recList.results || []);
      setSentRequests(sentList.results || []);
      setSuggestions(sugList.results || []);
      setBlocked(blkList.results || []);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAll(true);
  }, []);

  async function runAction(actionFn, successMsg, targetKey = null) {
    setError(null);
    setFeedback("");
    if (targetKey !== null) setBusyUserId(targetKey);
    try {
      await actionFn();
      setFeedback(successMsg);
      await loadAll(false);
    } catch (err) {
      setError(err);
    } finally {
      setBusyUserId(null);
    }
  }

  if (loading) return <LoadingState message="Loading connections..." />;

  return (
    <div style={{ display: "grid", gap: "1rem", maxWidth: "780px", margin: "0 auto" }}>
      <h1 style={{ margin: 0 }}>Friends & Connections</h1>
      <ErrorBanner error={error} />
      {feedback && (
        <div className="alert alert-success" role="status">
          {feedback}
        </div>
      )}

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Incoming Friend Requests</h2>
        {receivedRequests.length === 0 ? (
          <p style={{ color: "var(--muted)" }}>No pending friend requests.</p>
        ) : (
          <div style={{ display: "grid", gap: "0.6rem" }}>
            {receivedRequests.map((req) => (
              <div key={req.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <Link to={`/users/${req.sender.id}`} style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
                  <UserAvatar user={req.sender} size={40} />
                  <span>
                    <strong>{req.sender.display_name || `@${req.sender.username}`}</strong> (@{req.sender.username})
                  </span>
                </Link>
                <div style={{ display: "flex", gap: "0.45rem" }}>
                  <button
                    type="button"
                    className="btn"
                    disabled={busyUserId === req.id}
                    onClick={() =>
                      runAction(() => respondFriendRequest(req.id, "accept"), `Accepted @${req.sender.username}.`, req.id)
                    }
                  >
                    Accept
                  </button>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    disabled={busyUserId === req.id}
                    onClick={() =>
                      runAction(() => respondFriendRequest(req.id, "reject"), `Declined @${req.sender.username}.`, req.id)
                    }
                  >
                    Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>Friends ({friends.length})</h2>
        {friends.length === 0 ? (
          <p style={{ color: "var(--muted)" }}>You have not added any friends yet.</p>
        ) : (
          <div style={{ display: "grid", gap: "0.6rem" }}>
            {friends.map((f) => (
              <div key={f.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <Link to={`/users/${f.id}`} style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
                  <UserAvatar user={f} size={40} />
                  <span>
                    <strong>{f.display_name || `@${f.username}`}</strong> (@{f.username})
                  </span>
                </Link>
                <div style={{ display: "flex", gap: "0.45rem" }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => runAction(() => removeFriend(f.id), `Removed @${f.username}.`, f.id)}
                  >
                    Remove
                  </button>
                  <button
                    type="button"
                    className="btn btn-danger"
                    onClick={() => runAction(() => blockUser(f.id), `Blocked @${f.username}.`, f.id)}
                  >
                    Block
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="card">
        <h2 style={{ marginTop: 0 }}>People You May Know</h2>
        {suggestions.length === 0 ? (
          <p style={{ color: "var(--muted)" }}>No suggestions right now.</p>
        ) : (
          <div style={{ display: "grid", gap: "0.6rem" }}>
            {suggestions.map((u) => (
              <div key={u.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <Link to={`/users/${u.id}`} style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
                  <UserAvatar user={u} size={40} />
                  <span>
                    <strong>{u.display_name || `@${u.username}`}</strong> (@{u.username})
                  </span>
                </Link>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={busyUserId === u.id}
                  onClick={() =>
                    runAction(() => sendFriendRequest(u.id), `Friend request sent to @${u.username}.`, u.id)
                  }
                >
                  {busyUserId === u.id ? "Sending..." : "Add Friend"}
                </button>
              </div>
            ))}
          </div>
        )}
      </section>

      {sentRequests.length > 0 && (
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Sent Friend Requests ({sentRequests.length})</h2>
          <div style={{ display: "grid", gap: "0.6rem" }}>
            {sentRequests.map((req) => (
              <div key={req.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <Link to={`/users/${req.receiver.id}`} style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
                  <UserAvatar user={req.receiver} size={40} />
                  <span>
                    <strong>{req.receiver.display_name || `@${req.receiver.username}`}</strong> (@{req.receiver.username})
                  </span>
                </Link>
                <button
                  type="button"
                  className="btn btn-secondary"
                  disabled={busyUserId === req.id}
                  onClick={() =>
                    runAction(() => respondFriendRequest(req.id, "cancel"), `Cancelled request to @${req.receiver.username}.`, req.id)
                  }
                >
                  Cancel Request
                </button>
              </div>
            ))}
          </div>
        </section>
      )}

      {blocked.length > 0 && (
        <section className="card">
          <h2 style={{ marginTop: 0 }}>Blocked Users</h2>
          <div style={{ display: "grid", gap: "0.5rem" }}>
            {blocked.map((b) => (
              <div key={b.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <span style={{ display: "inline-flex", alignItems: "center", gap: "0.55rem" }}>
                  <UserAvatar user={b.blocked} size={32} />
                  <span>@{b.blocked.username}</span>
                </span>
                <button
                  type="button"
                  className="btn btn-secondary"
                  onClick={() => runAction(() => unblockUser(b.blocked.id), `Unblocked @${b.blocked.username}.`, b.blocked.id)}
                >
                  Unblock
                </button>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
