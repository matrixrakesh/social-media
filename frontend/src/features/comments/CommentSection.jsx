import { useEffect, useState } from "react";
import { ErrorBanner } from "../../components/StateViews";
import { UserAvatar } from "../../components/UserAvatar";
import { addComment, deleteComment, getComments } from "../../services/socialService";

export function CommentSection({ postId, currentUserId, postAuthorId, onCountDelta }) {
  const [comments, setComments] = useState([]);
  const [body, setBody] = useState("");
  const [replyTo, setReplyTo] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    getComments(postId)
      .then((data) => {
        if (active) setComments(data.results || []);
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
  }, [postId]);

  async function handleAdd(e) {
    e.preventDefault();
    if (!body.trim()) return;
    setError(null);
    try {
      const created = await addComment(postId, body, replyTo?.id || null);
      if (replyTo) {
        setComments((prev) =>
          prev.map((c) =>
            c.id === replyTo.id ? { ...c, replies: [...(c.replies || []), created] } : c
          )
        );
      } else {
        setComments((prev) => [...prev, created]);
      }
      setBody("");
      setReplyTo(null);
      if (onCountDelta) onCountDelta(1);
    } catch (err) {
      setError(err);
    }
  }

  async function handleDelete(commentId, parentId = null) {
    setError(null);
    try {
      await deleteComment(commentId);
      if (parentId) {
        setComments((prev) =>
          prev.map((c) =>
            c.id === parentId
              ? { ...c, replies: (c.replies || []).filter((r) => r.id !== commentId) }
              : c
          )
        );
      } else {
        setComments((prev) => prev.filter((c) => c.id !== commentId));
      }
      if (onCountDelta) onCountDelta(-1);
    } catch (err) {
      setError(err);
    }
  }

  return (
    <div style={{ marginTop: "0.9rem", borderTop: "1px solid var(--border)", paddingTop: "0.85rem" }}>
      <ErrorBanner error={error} />
      {loading ? (
        <p style={{ color: "var(--muted)", fontSize: "0.9rem" }}>Loading comments...</p>
      ) : (
        <div style={{ display: "grid", gap: "0.6rem", marginBottom: "0.85rem" }}>
          {comments.map((comment) => (
            <div key={comment.id} style={{ background: "#f9fafb", padding: "0.6rem 0.8rem", borderRadius: "8px" }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem", alignItems: "center" }}>
                <div style={{ display: "flex", alignItems: "center", gap: "0.45rem" }}>
                  <UserAvatar user={comment.author} size={26} />
                  <strong>@{comment.author.username}</strong>
                </div>
                <div style={{ display: "flex", gap: "0.5rem" }}>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    style={{ padding: "0.15rem 0.5rem", fontSize: "0.8rem" }}
                    onClick={() => setReplyTo(comment)}
                  >
                    Reply
                  </button>
                  {(comment.author.id === currentUserId || postAuthorId === currentUserId) && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      style={{ padding: "0.15rem 0.5rem", fontSize: "0.8rem" }}
                      onClick={() => handleDelete(comment.id)}
                    >
                      Delete
                    </button>
                  )}
                </div>
              </div>
              <p style={{ margin: "0.25rem 0 0" }}>{comment.body}</p>

              {(comment.replies || []).length > 0 && (
                <div style={{ marginTop: "0.5rem", paddingLeft: "1rem", borderLeft: "2px solid var(--border)", display: "grid", gap: "0.4rem" }}>
                  {comment.replies.map((reply) => (
                    <div key={reply.id}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <div style={{ display: "flex", alignItems: "center", gap: "0.4rem" }}>
                          <UserAvatar user={reply.author} size={22} />
                          <strong style={{ fontSize: "0.9rem" }}>@{reply.author.username}</strong>
                        </div>
                        {(reply.author.id === currentUserId || postAuthorId === currentUserId) && (
                          <button
                            type="button"
                            className="btn btn-secondary"
                            style={{ padding: "0.1rem 0.45rem", fontSize: "0.75rem" }}
                            onClick={() => handleDelete(reply.id, comment.id)}
                          >
                            Delete
                          </button>
                        )}
                      </div>
                      <p style={{ margin: "0.15rem 0 0", fontSize: "0.92rem" }}>{reply.body}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      <form onSubmit={handleAdd} style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
        <input
          aria-label={replyTo ? `Reply to ${replyTo.author.username}` : "Write a comment"}
          placeholder={replyTo ? `Replying to @${replyTo.author.username}...` : "Write a comment..."}
          value={body}
          onChange={(e) => setBody(e.target.value)}
          style={{ flex: 1, padding: "0.45rem 0.65rem", borderRadius: "8px", border: "1px solid #d1d5db" }}
        />
        {replyTo && (
          <button type="button" className="btn btn-secondary" onClick={() => setReplyTo(null)}>
            Cancel
          </button>
        )}
        <button type="submit" className="btn">
          Send
        </button>
      </form>
    </div>
  );
}
