import { useState } from "react";
import { Link } from "react-router-dom";
import { UserAvatar } from "../../components/UserAvatar";
import { useAuth } from "../../hooks/useAuth";
import { deletePost, removeReaction, setReaction, sharePost } from "../../services/socialService";
import { CommentSection } from "../comments/CommentSection";

const REACTIONS = ["like", "love", "care", "haha", "wow"];

export function PostCard({ post, onUpdated, onDeleted }) {
  const { user } = useAuth();
  const [showComments, setShowComments] = useState(false);
  const [sharing, setSharing] = useState(false);
  const [error, setError] = useState("");

  async function handleReact(type) {
    setError("");
    try {
      if (post.viewer_reaction === type) {
        await removeReaction(post.id);
        onUpdated({
          ...post,
          viewer_reaction: null,
          reaction_count: Math.max(0, post.reaction_count - 1),
        });
      } else {
        await setReaction(post.id, type);
        onUpdated({
          ...post,
          viewer_reaction: type,
          reaction_count: post.viewer_reaction ? post.reaction_count : post.reaction_count + 1,
        });
      }
    } catch {
      setError("Could not update reaction.");
    }
  }

  async function handleShare() {
    setSharing(true);
    setError("");
    try {
      await sharePost(post.id, "", "friends");
    } catch {
      setError("Could not share post.");
    } finally {
      setSharing(false);
    }
  }

  async function handleDelete() {
    setError("");
    try {
      await deletePost(post.id);
      onDeleted(post.id);
    } catch {
      setError("Could not delete post.");
    }
  }

  return (
    <article className="card">
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "0.75rem" }}>
        <div style={{ display: "flex", alignItems: "center", gap: "0.7rem" }}>
          <Link to={`/users/${post.author.id}`} aria-label={`View ${post.author.display_name || post.author.username} profile`}>
            <UserAvatar user={post.author} size={42} />
          </Link>
          <div>
            <Link to={`/users/${post.author.id}`}>
              <strong>{post.author.display_name || `@${post.author.username}`}</strong>
            </Link>{" "}
            <span style={{ color: "var(--muted)", fontSize: "0.88rem" }}>
              @{post.author.username} · <span className="badge">{post.audience}</span>
            </span>
            <div style={{ fontSize: "0.8rem", color: "var(--muted)" }}>
              {new Date(post.created_at).toLocaleString()}
            </div>
          </div>
        </div>
        {user?.id === post.author.id && (
          <button type="button" className="btn btn-secondary" onClick={handleDelete}>
            Delete
          </button>
        )}
      </div>

      {post.body && <p style={{ whiteSpace: "pre-wrap", marginBottom: "0.75rem" }}>{post.body}</p>}

      {(post.media || []).length > 0 && (
        <div style={{ display: "grid", gap: "0.5rem", marginBottom: "0.75rem" }}>
          {post.media.map((m) =>
            m.media_type === "video" ? (
              <video key={m.id} src={m.file} controls style={{ maxWidth: "100%", borderRadius: "8px" }} />
            ) : (
              <img key={m.id} src={m.file} alt="Post attachment" style={{ maxWidth: "100%", borderRadius: "8px", maxHeight: "420px", objectFit: "cover" }} />
            )
          )}
        </div>
      )}

      {post.share_info?.original_post && (
        <div className="card" style={{ background: "#f9fafb", marginBottom: "0.75rem" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "0.45rem", fontSize: "0.85rem", color: "var(--muted)", marginBottom: "0.35rem" }}>
            <UserAvatar user={post.share_info.original_post.author} size={22} />
            <span>
              Shared from <strong>@{post.share_info.original_post.author.username}</strong>
            </span>
          </div>
          <p style={{ margin: 0 }}>{post.share_info.original_post.body}</p>
        </div>
      )}

      {error && <div className="alert alert-error">{error}</div>}

      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem", alignItems: "center" }}>
        <div style={{ display: "flex", gap: "0.35rem", flexWrap: "wrap" }}>
          {REACTIONS.map((type) => (
            <button
              key={type}
              type="button"
              className={post.viewer_reaction === type ? "btn" : "btn btn-secondary"}
              style={{ padding: "0.28rem 0.6rem", fontSize: "0.82rem", textTransform: "capitalize" }}
              onClick={() => handleReact(type)}
            >
              {type}
            </button>
          ))}
        </div>

        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center", fontSize: "0.88rem", color: "var(--muted)" }}>
          <span>{post.reaction_count} reactions</span>
          <button
            type="button"
            className="btn btn-secondary"
            style={{ padding: "0.3rem 0.65rem" }}
            onClick={() => setShowComments((s) => !s)}
          >
            Comments ({post.comment_count})
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            style={{ padding: "0.3rem 0.65rem" }}
            disabled={sharing}
            onClick={handleShare}
          >
            Share
          </button>
        </div>
      </div>

      {showComments && (
        <CommentSection
          postId={post.id}
          currentUserId={user?.id}
          postAuthorId={post.author.id}
          onCountDelta={(delta) =>
            onUpdated({ ...post, comment_count: Math.max(0, post.comment_count + delta) })
          }
        />
      )}
    </article>
  );
}
