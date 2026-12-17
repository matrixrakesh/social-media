import { useState } from "react";

const FALLBACK_COLORS = [
  "#0f766e",
  "#1e40af",
  "#6d28d9",
  "#b45309",
  "#be185d",
  "#047857",
  "#4338ca",
  "#0e7490",
];

function colorForUser(user) {
  const key = (user?.username || user?.display_name || "user").toLowerCase();
  let hash = 0;
  for (let i = 0; i < key.length; i += 1) {
    hash = (hash * 31 + key.charCodeAt(i)) >>> 0;
  }
  return FALLBACK_COLORS[hash % FALLBACK_COLORS.length];
}

export function UserAvatar({ user, size = 40, borderColor = null }) {
  const [imgFailed, setImgFailed] = useState(false);
  const label = user?.display_name || user?.username || "User";
  const initial = label.replace(/^@/, "").slice(0, 1).toUpperCase() || "U";
  const baseStyle = {
    width: `${size}px`,
    height: `${size}px`,
    borderRadius: "9999px",
    flexShrink: 0,
    display: "inline-flex",
    alignItems: "center",
    justifyContent: "center",
    overflow: "hidden",
    border: borderColor ? `3px solid ${borderColor}` : "1px solid rgba(15, 23, 42, 0.08)",
    background: colorForUser(user),
    color: "#ffffff",
    fontWeight: 700,
    fontSize: `${Math.max(11, Math.round(size * 0.42))}px`,
    userSelect: "none",
  };

  if (user?.avatar && !imgFailed) {
    return (
      <img
        src={user.avatar}
        alt={`${label} profile picture`}
        onError={() => setImgFailed(true)}
        style={{
          ...baseStyle,
          objectFit: "cover",
          background: "#e5e7eb",
        }}
      />
    );
  }

  return (
    <span role="img" aria-label={`${label} avatar`} style={baseStyle}>
      {initial}
    </span>
  );
}
