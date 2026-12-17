# Changelog

All notable project changes should be recorded here.

The project has not yet established a release history. Keep entries factual and update them as implementation changes are merged.

## Unreleased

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
