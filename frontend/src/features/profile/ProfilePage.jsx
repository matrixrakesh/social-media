import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { ErrorBanner, LoadingState } from "../../components/StateViews";
import { UserAvatar } from "../../components/UserAvatar";
import { useAuth } from "../../hooks/useAuth";
import {
  blockUser,
  getMyPrivacy,
  getMyProfile,
  getUserProfile,
  sendFriendRequest,
  updateMyPrivacy,
  updateMyProfile,
} from "../../services/socialService";

export function ProfilePage() {
  const { userId } = useParams();
  const { user, setUser } = useAuth();
  const isOwn = !userId || Number(userId) === user?.id;

  const [profile, setProfile] = useState(null);
  const [privacy, setPrivacy] = useState({ profile_visibility: "public", default_post_audience: "friends" });
  const [avatarFile, setAvatarFile] = useState(null);
  const [coverFile, setCoverFile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    const req = isOwn
      ? Promise.all([getMyProfile(), getMyPrivacy()])
      : getUserProfile(userId).then((p) => [p, null]);

    req
      .then(([prof, priv]) => {
        if (!active) return;
        setProfile(prof);
        if (priv) setPrivacy(priv);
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
  }, [isOwn, userId]);

  async function handleSaveProfile(e) {
    e.preventDefault();
    setError(null);
    setMessage("");
    try {
      const payload = {
        display_name: profile.display_name || "",
        bio: profile.bio || "",
        location: profile.location || "",
        website: profile.website || "",
      };
      if (avatarFile) payload.avatar = avatarFile;
      if (coverFile) payload.cover_image = coverFile;
      const updated = await updateMyProfile(payload);
      setProfile(updated);
      setAvatarFile(null);
      setCoverFile(null);
      if (isOwn) {
        setUser((prev) =>
          prev
            ? {
                ...prev,
                display_name: updated.display_name || prev.display_name,
                avatar: updated.avatar ?? prev.avatar,
              }
            : prev
        );
      }
      setMessage("Profile saved.");
    } catch (err) {
      setError(err);
    }
  }

  async function handleSavePrivacy(e) {
    e.preventDefault();
    setError(null);
    setMessage("");
    try {
      const updated = await updateMyPrivacy(privacy);
      setPrivacy(updated);
      setMessage("Privacy settings updated.");
    } catch (err) {
      setError(err);
    }
  }

  if (loading) return <LoadingState message="Loading profile..." />;
  if (error && !profile) return <ErrorBanner error={error} />;
  if (!profile) return null;

  return (
    <div style={{ display: "grid", gap: "1rem", maxWidth: "680px", margin: "0 auto" }}>
      <ErrorBanner error={error} />
      {message && <div className="alert alert-success" role="status">{message}</div>}

      <div className="card" style={{ padding: 0, overflow: "hidden" }}>
        <div
          style={{
            height: "190px",
            background: "linear-gradient(135deg, #0f766e, #1877f2)",
            overflow: "hidden",
          }}
        >
          {profile.cover_image && (
            <img
              src={profile.cover_image}
              alt={`${profile.display_name || profile.username} cover photo`}
              style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
            />
          )}
        </div>
        <div style={{ padding: "0 1.25rem 1.25rem" }}>
          <div style={{ display: "flex", alignItems: "flex-end", gap: "1rem", marginTop: "-44px", marginBottom: "0.75rem", flexWrap: "wrap" }}>
            <UserAvatar user={profile} size={96} borderColor="#ffffff" />
            <div style={{ paddingTop: "48px" }}>
              <h1 style={{ margin: 0 }}>{profile.display_name || `@${profile.username}`}</h1>
              <p style={{ color: "var(--muted)", margin: "0.15rem 0 0" }}>
                @{profile.username} · Visibility: <span className="badge">{profile.profile_visibility}</span>
              </p>
            </div>
          </div>
          {profile.bio && <p>{profile.bio}</p>}
          {profile.location && <p style={{ color: "var(--muted)" }}>Location: {profile.location}</p>}

        {!isOwn && (
          <div style={{ display: "flex", gap: "0.6rem", marginTop: "1rem" }}>
            {!profile.relationship?.is_friend && (
              <button
                type="button"
                className="btn"
                onClick={async () => {
                  setError(null);
                  setMessage("");
                  try {
                    await sendFriendRequest(profile.user_id);
                    setMessage("Friend request sent.");
                  } catch (err) {
                    setError(err);
                  }
                }}
              >
                Add Friend
              </button>
            )}
            <button
              type="button"
              className="btn btn-danger"
              onClick={async () => {
                setError(null);
                setMessage("");
                try {
                  await blockUser(profile.user_id);
                  setMessage("User blocked.");
                } catch (err) {
                  setError(err);
                }
              }}
            >
              Block User
            </button>
          </div>
        )}
        </div>
      </div>

      {isOwn && (
        <>
          <form className="card" onSubmit={handleSaveProfile}>
            <h2 style={{ marginTop: 0 }}>Edit Profile</h2>
            <div className="field">
              <label htmlFor="prof-name">Display Name</label>
              <input
                id="prof-name"
                value={profile.display_name || ""}
                onChange={(e) => setProfile({ ...profile, display_name: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="prof-bio">Bio</label>
              <textarea
                id="prof-bio"
                rows={3}
                value={profile.bio || ""}
                onChange={(e) => setProfile({ ...profile, bio: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="prof-loc">Location</label>
              <input
                id="prof-loc"
                value={profile.location || ""}
                onChange={(e) => setProfile({ ...profile, location: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="prof-web">Website</label>
              <input
                id="prof-web"
                type="url"
                value={profile.website || ""}
                onChange={(e) => setProfile({ ...profile, website: e.target.value })}
              />
            </div>
            <div className="field">
              <label htmlFor="prof-avatar">Profile Picture</label>
              <input
                id="prof-avatar"
                type="file"
                accept="image/*"
                onChange={(e) => setAvatarFile(e.target.files?.[0] || null)}
              />
            </div>
            <div className="field">
              <label htmlFor="prof-cover">Cover Photo</label>
              <input
                id="prof-cover"
                type="file"
                accept="image/*"
                onChange={(e) => setCoverFile(e.target.files?.[0] || null)}
              />
            </div>
            <button type="submit" className="btn">Save Profile</button>
          </form>

          <form className="card" onSubmit={handleSavePrivacy}>
            <h2 style={{ marginTop: 0 }}>Privacy Settings</h2>
            <div className="field">
              <label htmlFor="priv-vis">Profile Visibility</label>
              <select
                id="priv-vis"
                value={privacy.profile_visibility}
                onChange={(e) => setPrivacy({ ...privacy, profile_visibility: e.target.value })}
              >
                <option value="public">Public</option>
                <option value="friends">Friends Only</option>
                <option value="private">Private</option>
              </select>
            </div>
            <div className="field">
              <label htmlFor="priv-aud">Default Post Audience</label>
              <select
                id="priv-aud"
                value={privacy.default_post_audience}
                onChange={(e) => setPrivacy({ ...privacy, default_post_audience: e.target.value })}
              >
                <option value="public">Public</option>
                <option value="friends">Friends Only</option>
                <option value="private">Only Me</option>
              </select>
            </div>
            <button type="submit" className="btn btn-secondary">Update Privacy</button>
          </form>
        </>
      )}
    </div>
  );
}
