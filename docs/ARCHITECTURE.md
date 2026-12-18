# Application Architecture

## 1. Architectural approach

Use a **modular monolith** for the initial release. Django is deployed as one backend application, with business domains separated into Django apps. React is a separate frontend application. PostgreSQL is the system of record.

This approach keeps development and deployment manageable while preserving clear boundaries for future extraction if justified by scale.

## 2. Logical architecture

```mermaid
flowchart TD
    U[Browser / Mobile Browser] --> NX[Nginx Reverse Proxy & Static Assets]
    NX --> R[React 18 SPA]
    NX -->|HTTPS REST /api/v1/| API[Django REST Framework on Daphne ASGI]
    NX <-->|WSS /ws/| WS[Django Channels Consumers]
    API --> AUTH[Accounts & JWT Auth]
    API --> DOMAIN[Profiles / Friendships / Posts / Feed]
    API --> SOCIAL[Comments / Reactions / Search / Moderation]
    WS --> MSG[Messaging Consumers]
    AUTH --> DB[(PostgreSQL 16)]
    DOMAIN --> DB
    SOCIAL --> DB
    MSG --> DB
    API --> CACHE[(Redis Cache & WS Tickets)]
    WS --> CHANNEL[(Redis Channel Layer)]
    API --> MEDIA[Media Volume / Object Storage]
```

## 3. Backend domain boundaries

| Django app | Responsibility |
|---|---|
| `accounts` | Custom user model, authentication, account lifecycle |
| `profiles` | Profile details, avatars, cover images, privacy settings |
| `friendships` | Friend requests, friendship state, follows and blocks |
| `posts` | Posts, audience rules, media metadata and sharing |
| `comments` | Comments, replies and moderation state |
| `reactions` | User reactions and uniqueness rules |
| `feeds` | Feed assembly and pagination |
| `messaging` | Conversations, participants and messages |
| `notifications` | Notification creation, delivery and read state |
| `search` | Search orchestration and filtering |
| `common` | Shared utilities, base models, exceptions and permissions |

Avoid circular imports and cross-app model coupling. Put reusable business operations in explicit service modules and keep ownership of each domain clear.

## 4. Frontend boundaries

Organize React by feature:
- `features/auth`
- `features/profile`
- `features/friends`
- `features/posts`
- `features/feed`
- `features/comments`
- `features/messaging`
- `features/notifications`
- `features/search`

Shared UI belongs in `components`; application shells belong in `layouts`; API clients belong in `services`; route definitions belong in `app` or `routes`.

## 5. Communication

- Use versioned REST endpoints for standard CRUD and query operations.
- Use WebSockets only for interactive real-time events such as incoming messages and notifications.
- Use JSON for API payloads.
- Use multipart form data for media uploads.
- Publish an OpenAPI schema and keep it aligned with serializers and views.

## 6. Data and infrastructure

- **PostgreSQL 16**: Durable relational storage across all domain apps.
- **Redis 7**: Django cache backend (short-lived WebSocket tickets) and `channels_redis` Channel Layer when `REDIS_URL` is configured (falling back to `LocMemCache` and `InMemoryChannelLayer` in local/test mode).
- **Nginx**: Serves compiled React assets and `/media/` / `/static/` volumes, and proxies `/api/`, `/admin/`, and WebSocket `/ws/` upgrades to Daphne.
- **Daphne (ASGI)**: Serves both Django REST endpoints and Django Channels WebSockets (`config.asgi:application`).
- **Media Storage**: Persistent Docker volume (`media_data`) locally/in Compose; swap to S3-compatible object storage in multi-node production.

## 7. Key design principles

- Enforce authorization in the backend, never only in React.
- Treat feed visibility as a domain rule shared by all relevant endpoints.
- Use database constraints as a final defense against duplicate relationships and reactions.
- Use transactions for operations that update multiple related records.
- Keep external side effects (email, push, media processing) asynchronous where appropriate.
- Start with measurable requirements; do not introduce microservices prematurely.
