import { useCallback, useEffect, useState } from "react";
import { EmptyState, ErrorBanner, LoadingState } from "../../components/StateViews";
import { getFeed } from "../../services/socialService";
import { PostComposer } from "../posts/PostComposer";
import { PostCard } from "./PostCard";

export function FeedPage() {
  const [posts, setPosts] = useState([]);
  const [nextCursor, setNextCursor] = useState(null);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState(null);

  const loadInitial = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getFeed();
      setPosts(data.results || []);
      setNextCursor(data.next || null);
    } catch (err) {
      setError(err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadInitial();
  }, [loadInitial]);

  async function handleLoadMore() {
    if (!nextCursor) return;
    setLoadingMore(true);
    try {
      const data = await getFeed(nextCursor);
      setPosts((prev) => [...prev, ...(data.results || [])]);
      setNextCursor(data.next || null);
    } catch (err) {
      setError(err);
    } finally {
      setLoadingMore(false);
    }
  }

  return (
    <div style={{ display: "grid", gap: "1rem", maxWidth: "720px", margin: "0 auto" }}>
      <h1 style={{ margin: 0 }}>News Feed</h1>
      <PostComposer onCreated={(created) => setPosts((prev) => [created, ...prev])} />
      <ErrorBanner error={error} />

      {loading ? (
        <LoadingState message="Loading your feed..." />
      ) : posts.length === 0 ? (
        <EmptyState
          title="Your feed is quiet"
          description="Publish a post or connect with friends to see updates here."
        />
      ) : (
        <>
          {posts.map((post) => (
            <PostCard
              key={post.id}
              post={post}
              onUpdated={(updated) =>
                setPosts((prev) => prev.map((p) => (p.id === updated.id ? updated : p)))
              }
              onDeleted={(id) => setPosts((prev) => prev.filter((p) => p.id !== id))}
            />
          ))}
          {nextCursor && (
            <button
              type="button"
              className="btn btn-secondary"
              disabled={loadingMore}
              onClick={handleLoadMore}
            >
              {loadingMore ? "Loading more..." : "Load More Posts"}
            </button>
          )}
        </>
      )}
    </div>
  );
}
