# Application Architecture

## 1. Architectural approach

Use a **modular monolith** for the initial release. Django is deployed as one backend application, with business domains separated into Django apps. React is a separate frontend application. PostgreSQL is the system of record.

This approach keeps development and deployment manageable while preserving clear boundaries for future extraction if justified by scale.

## 2. Logical architecture

```mermaid
flowchart TD
    U[Browser / Mobile Browser] --> R[React Frontend]
    R -->|HTTPS REST| API[Django REST Framework]
    R <-->|WSS| WS[Django Channels]
    API --> AUTH[Accounts and Permissions]
    API --> DOMAIN[Profiles / Connections / Posts / Feed]
    API --> SOCIAL[Comments / Reactions / Search]
    WS --> MSG[Messaging and Notifications]
    AUTH --> DB[(PostgreSQL)]
    DOMAIN --> DB
    SOCIAL --> DB
    MSG --> DB
    API --> CACHE[(Redis)]
    WS --> CACHE
    API --> TASKS[Celery Workers]
    TASKS --> CACHE
    TASKS --> MEDIA[Object / Media Storage]
    API --> MEDIA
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

- PostgreSQL: durable relational data.
- Redis: cache, Channels layer and Celery broker/result backend as configured.
- Celery: email, media processing and other non-request-critical tasks.
- Object storage: production media files; do not rely on a container's local filesystem for durable uploads.
- Nginx: TLS termination and reverse proxy.
- ASGI server: serve Django Channels; select and document a supported server.

## 7. Key design principles

- Enforce authorization in the backend, never only in React.
- Treat feed visibility as a domain rule shared by all relevant endpoints.
- Use database constraints as a final defense against duplicate relationships and reactions.
- Use transactions for operations that update multiple related records.
- Keep external side effects (email, push, media processing) asynchronous where appropriate.
- Start with measurable requirements; do not introduce microservices prematurely.
