export function BrandLogo({ size = 32, showWordmark = true }) {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: "0.55rem" }}>
      <svg
        width={size}
        height={size}
        viewBox="0 0 64 64"
        fill="none"
        aria-hidden="true"
        style={{ flexShrink: 0 }}
      >
        <defs>
          <linearGradient id="brandGrad" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
            <stop offset="0%" stopColor="#0f766e" />
            <stop offset="100%" stopColor="#0284c7" />
          </linearGradient>
        </defs>
        <rect width="64" height="64" rx="18" fill="url(#brandGrad)" />
        <circle cx="25" cy="27" r="9" stroke="#ffffff" strokeWidth="4" />
        <circle cx="43" cy="33" r="7" stroke="#99f6e4" strokeWidth="3.5" />
        <path d="M14 49c4-7 18-7 22 0" stroke="#ffffff" strokeWidth="4" strokeLinecap="round" />
        <path d="M36 48c3-4.5 11-4.5 14 0" stroke="#99f6e4" strokeWidth="3.5" strokeLinecap="round" />
      </svg>
      {showWordmark && (
        <span style={{ fontWeight: 800, fontSize: "1.18rem", letterSpacing: "-0.02em", color: "var(--primary)" }}>
          PulseCircle
        </span>
      )}
    </span>
  );
}
