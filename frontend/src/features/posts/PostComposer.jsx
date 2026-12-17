import { useState } from "react";
import { ErrorBanner } from "../../components/StateViews";
import { createPost } from "../../services/socialService";

export function PostComposer({ onCreated }) {
  const [body, setBody] = useState("");
  const [audience, setAudience] = useState("friends");
  const [files, setFiles] = useState([]);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!body.trim() && files.length === 0) return;
    setSubmitting(true);
    setError(null);
    try {
      const created = await createPost({ body, audience, files });
      setBody("");
      setFiles([]);
      onCreated(created);
    } catch (err) {
      setError(err);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="card" aria-label="Create post">
      <h2 style={{ marginTop: 0, fontSize: "1.05rem" }}>Share an update</h2>
      <ErrorBanner error={error} />
      <form onSubmit={handleSubmit}>
        <div className="field">
          <label htmlFor="composer-body">What is on your mind?</label>
          <textarea
            id="composer-body"
            rows={3}
            placeholder="Write something to share with your circle..."
            value={body}
            onChange={(e) => setBody(e.target.value)}
          />
        </div>
        <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between" }}>
          <div style={{ display: "flex", gap: "0.75rem", flexWrap: "wrap", alignItems: "center" }}>
            <label htmlFor="composer-audience" style={{ fontSize: "0.88rem", fontWeight: 600 }}>
              Audience
            </label>
            <select
              id="composer-audience"
              value={audience}
              onChange={(e) => setAudience(e.target.value)}
            >
              <option value="public">Public</option>
              <option value="friends">Friends</option>
              <option value="private">Only Me</option>
            </select>
            <input
              aria-label="Attach media"
              type="file"
              accept="image/*,video/mp4,video/webm"
              multiple
              onChange={(e) => setFiles(Array.from(e.target.files || []))}
            />
          </div>
          <button type="submit" className="btn" disabled={submitting}>
            {submitting ? "Publishing..." : "Post"}
          </button>
        </div>
      </form>
    </section>
  );
}
