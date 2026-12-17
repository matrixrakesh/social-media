import { useCallback, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { EmptyState, ErrorBanner, LoadingState } from "../../components/StateViews";
import { UserAvatar } from "../../components/UserAvatar";
import { searchPosts, searchUsers } from "../../services/socialService";
import { PostCard } from "../feed/PostCard";

export function SearchPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialQ = searchParams.get("q") || "";
  const [query, setQuery] = useState(initialQ);
  const [users, setUsers] = useState([]);
  const [posts, setPosts] = useState([]);
  const [searched, setSearched] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const runSearch = useCallback(async (q) => {
    const trimmed = q.trim();
    if (!trimmed) return;
    setLoading(true);
    setError(null);
    setSearched(true);
    try {
      const [uRes, pRes] = await Promise.all([searchUsers(trimmed), searchPosts(trimmed)]);
      setUsers(uRes.results || []);
      setPosts(pRes.results || []);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const urlQ = searchParams.get("q") || "";
    setQuery(urlQ);
    if (urlQ.trim()) {
      runSearch(urlQ);
    }
  }, [searchParams, runSearch]);

  function handleSearch(e) {
    e.preventDefault();
    const trimmed = query.trim();
    if (!trimmed) return;
    setSearchParams({ q: trimmed });
  }

  return (
    <div style={{ display: "grid", gap: "1rem", maxWidth: "740px", margin: "0 auto" }}>
      <h1 style={{ margin: 0 }}>Search</h1>
      <form className="card" onSubmit={handleSearch} style={{ display: "flex", gap: "0.6rem" }}>
        <input
          aria-label="Search users and posts"
          type="search"
          placeholder="Search people by handle or posts by text..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          style={{ flex: 1, padding: "0.55rem 0.75rem", borderRadius: "8px", border: "1px solid #d1d5db" }}
        />
        <button type="submit" className="btn">Search</button>
      </form>

      <ErrorBanner error={error} />
      {loading ? (
        <LoadingState message="Searching..." />
      ) : searched && users.length === 0 && posts.length === 0 ? (
        <EmptyState title="No matches found" description="Try another keyword or username." />
      ) : (
        <>
          {users.length > 0 && (
            <section className="card">
              <h2 style={{ marginTop: 0 }}>People</h2>
              <div style={{ display: "grid", gap: "0.5rem" }}>
                {users.map((u) => (
                  <Link key={u.id} to={`/users/${u.id}`} style={{ display: "flex", alignItems: "center", gap: "0.65rem" }}>
                    <UserAvatar user={u} size={38} />
                    <span>
                      <strong>{u.display_name || `@${u.username}`}</strong> (@{u.username})
                    </span>
                  </Link>
                ))}
              </div>
            </section>
          )}
          {posts.map((post) => (
            <PostCard
              key={post.id}
              post={post}
              onUpdated={(upd) => setPosts((prev) => prev.map((p) => (p.id === upd.id ? upd : p)))}
              onDeleted={(id) => setPosts((prev) => prev.filter((p) => p.id !== id))}
            />
          ))}
        </>
      )}
    </div>
  );
}
