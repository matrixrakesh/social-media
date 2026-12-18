# Changelog

All notable project changes should be recorded here.

The project has not yet established a release history. Keep entries factual and update them as implementation changes are merged.

## [0.2.0] - 2026-12-18

### Added
- Redis Channel Layer and Redis Cache configuration driven by `REDIS_URL` (`channels-redis`, `redis`), with `InMemoryChannelLayer`/`LocMemCache` fallback.
- `AllowedHostsOriginValidator` and single-use `POST /api/v1/auth/ws-ticket/` WebSocket subprotocol authentication (`pulsecircle.v1`, `ticket.<ticket>`).
- Complete multi-stage Nginx + React frontend Docker setup (`infrastructure/frontend.Dockerfile`, `docker-compose.yml`).
- Frontend `/verify-email`, `/forgot-password`, and `/reset-password` flows, `POST /api/v1/auth/resend-verification/`, and `REQUIRE_EMAIL_VERIFICATION` setting.
- Deterministic user portrait avatars and profile cover banners (`apps/profiles/avatars.py`) + `<UserAvatar />` UI rendering.
- GitHub Actions CI workflow (`.github/workflows/ci.yml`), API root overview (`GET /api/v1/`), and root `INSTALL.md`.

### Changed
- Replaced `fail_silently=True` email sending with logged transactional email helpers and frontend verification/reset URLs.
- Added exponential-backoff WebSocket reconnection state handling in `MessagesPage` and synchronized `README.md` + `docs/` with the implemented codebase.
- Expanded backend (`10 passed`, `91%` coverage) and frontend (`7 passed` Vitest) tests, including constant-query-count verification on news feed.

## [0.1.0] - 2026-12-16

### Added
- Initial product and technical documentation baseline.
- Django 5.2 + PostgreSQL 16 modular monolith (`accounts`, `profiles`, `friendships`, `posts`, `comments`, `reactions`, `feeds`, `notifications`, `messaging`, `search`, `common`).
- SimpleJWT authentication (`HttpOnly` refresh cookies + token rotation/blacklisting), email verification, password reset, and account deactivation.
- Canonical `Friendship` pairs, friend requests, follows, blocking isolation, audience-filtered chronological `FeedCursorPagination`, 1-level comment replies, unique reactions, and moderation reports + `AuditEvent` trail.
- Real-time 1:1 messaging via Django Channels WebSockets (`/ws/conversations/{id}/`) with JWT authentication and REST fallback.
- React 18 + Vite + Axios feature-modular SPA (`frontend/`) with Vitest + React Testing Library suite and Nginx/Docker infrastructure (`infrastructure/`, `docker-compose.yml`).

### Changed
- Updated `README.md` with verified PostgreSQL, pytest (`7 passed`, `86%` coverage), and Vitest (`4 passed`) results.

### Fixed
- Not applicable.
