import { useState } from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { BrandLogo } from "../components/BrandLogo";
import { UserAvatar } from "../components/UserAvatar";
import { useAuth } from "../hooks/useAuth";
import styles from "./AppLayout.module.css";

const TOP_TABS = [
  { to: "/", label: "Home", end: true },
  { to: "/friends", label: "Friends" },
  { to: "/messages", label: "Messages" },
  { to: "/notifications", label: "Notifications" },
  { to: "/search", label: "Explore" },
];

const LEFT_MENU = [
  { to: "/", label: "News Feed", icon: "H", end: true },
  { to: "/friends", label: "Friends & Requests", icon: "F" },
  { to: "/messages", label: "Messenger", icon: "M" },
  { to: "/notifications", label: "Notifications", icon: "N" },
  { to: "/search", label: "Search", icon: "S" },
  { to: "/profile", label: "Profile & Privacy", icon: "P" },
];

export function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [headerQuery, setHeaderQuery] = useState("");

  function handleHeaderSearch(e) {
    e.preventDefault();
    const q = headerQuery.trim();
    if (!q) {
      navigate("/search");
      return;
    }
    navigate(`/search?q=${encodeURIComponent(q)}`);
  }

  return (
    <div>
      <header className={styles.header}>
        <div className={styles.headerInner}>
          <div className={styles.leftZone}>
            <Link to="/" className={styles.brandLink} aria-label="PulseCircle home">
              <BrandLogo size={34} />
            </Link>
            {user && (
              <form onSubmit={handleHeaderSearch} className={styles.searchForm}>
                <input
                  type="search"
                  className={styles.searchInput}
                  aria-label="Quick search PulseCircle"
                  placeholder="Search PulseCircle..."
                  value={headerQuery}
                  onChange={(e) => setHeaderQuery(e.target.value)}
                />
              </form>
            )}
          </div>

          {user ? (
            <nav className={styles.centerTabs} aria-label="Primary navigation">
              {TOP_TABS.map((tab) => (
                <NavLink
                  key={tab.to}
                  to={tab.to}
                  end={tab.end}
                  className={({ isActive }) =>
                    `${styles.tabLink} ${isActive ? styles.tabLinkActive : ""}`
                  }
                >
                  {tab.label}
                </NavLink>
              ))}
            </nav>
          ) : (
            <div />
          )}

          <div className={styles.rightZone}>
            {user ? (
              <>
                <Link to="/messages" className={styles.iconPill} aria-label="Open messages">
                  Chats
                </Link>
                <Link to="/notifications" className={styles.iconPill} aria-label="Open alerts">
                  Alerts
                </Link>
                <Link to="/profile" className={styles.iconPill} style={{ gap: "0.4rem" }}>
                  <UserAvatar user={user} size={24} />
                  <span>@{user.username}</span>
                </Link>
                <button type="button" className="btn btn-secondary" onClick={logout}>
                  Sign out
                </button>
              </>
            ) : (
              <>
                <Link to="/login" className="btn btn-secondary">
                  Sign in
                </Link>
                <Link to="/register" className="btn">
                  Create Account
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {user ? (
        <div className={styles.shellGrid}>
          <aside className={styles.leftRail} aria-label="Sidebar shortcuts">
            <Link to="/profile" className={styles.railLink} style={{ marginBottom: "0.35rem" }}>
              <UserAvatar user={user} size={32} />
              <span>{user.display_name || `@${user.username}`}</span>
            </Link>
            {LEFT_MENU.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `${styles.railLink} ${isActive ? styles.railLinkActive : ""}`
                }
              >
                <span className="badge" aria-hidden="true">{item.icon}</span>
                <span>{item.label}</span>
              </NavLink>
            ))}
          </aside>
          <main style={{ minWidth: 0 }}>
            <Outlet />
          </main>
        </div>
      ) : (
        <main className={styles.shellSingle}>
          <Outlet />
        </main>
      )}
    </div>
  );
}
