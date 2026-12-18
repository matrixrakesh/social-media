# Testing Guide

## 1. Testing objectives

Verify functional correctness, permissions, privacy, reliability and usability. Tests should cover both successful and denied operations.

## 2. Backend testing

Run Django system checks, OpenAPI schema validation, and `pytest` with coverage:

```bash
.venv/bin/python backend/manage.py check
.venv/bin/python backend/manage.py makemigrations --check --dry-run
.venv/bin/python backend/manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yaml
cd backend
../.venv/bin/coverage run -m pytest
../.venv/bin/coverage report --fail-under=80
```

Verified suite (`10 passed`, `91%` total coverage) includes:
- Accounts lifecycle, duplicate normalization, `REQUIRE_EMAIL_VERIFICATION`, password reset links & failure logging
- Profile privacy enforcement, upload validation, and dummy avatar/cover generation
- Canonical friendships, pending request suggestion exclusions, duplicate/cancel/reject/unblock flows
- Post audience visibility, ownership checks, 1-level comment depth, reaction uniqueness, sharing, search filtering, and `CaptureQueriesContext` O(1) feed query checks
- Notification privacy/ownership, message pagination, moderation `AuditEvent`, origin validation, single-use WebSocket ticket authentication, and blocked-user WebSocket denial (`4403`)

## 3. Frontend testing

Run ESLint, Vitest (`jsdom` + React Testing Library), and the Vite production bundle:

```bash
cd frontend
npm run lint
npm test
npm run build
```

Verified frontend suite (`7 passed` in `src/App.test.jsx`) covers login/auth guard redirect, post/reaction/comment flow, friend request accept/send flow, user/post search, avatar & cover rendering, verify-email & forgot-password flows, API error alerts, and WebSocket status display.

## 4. Integration testing

Test complete workflows across API and UI:
- Register, verify and log in.
- Create profile and update privacy.
- Send and accept a friend request.
- Create a friends-only post and verify access from multiple accounts.
- Block a user and verify restricted interactions.
- Create a post, comment and react.
- Send a message and retrieve its persisted history.

## 5. Security-focused tests

- Unauthenticated access to protected endpoints is rejected.
- User A cannot edit or delete User B's content.
- Private posts are not exposed through feed, search, shares or notifications.
- A blocked user cannot use prohibited interaction paths.
- Non-participants cannot access a conversation or its WebSocket.
- Invalid or oversized uploads are rejected.
- Rate limits apply to sensitive endpoints.

## 6. Quality gates

Before merging:
- All automated tests pass.
- Frontend production build succeeds.
- Django system checks pass.
- Linting and formatting pass.
- Migrations are reviewed.
- No secrets are present in the diff.
- Critical permissions have explicit tests.

## 7. Test data

Use factories or fixtures with synthetic data. Never copy production personal data into development or test environments.
