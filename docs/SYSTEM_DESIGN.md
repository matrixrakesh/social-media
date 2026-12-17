# System Design

## 1. System context

The platform consists of a React web client, Django REST API, Django Channels ASGI application, PostgreSQL, Redis, Celery workers and media storage.

## 2. Primary workflows

### Registration and login

```mermaid
sequenceDiagram
    participant Browser
    participant React
    participant API as Django API
    participant DB as PostgreSQL
    Browser->>React: Submit registration
    React->>API: POST /auth/register/
    API->>DB: Validate and create account
    DB-->>API: Account created
    API-->>React: Registration response
    API-->>Browser: Verification email (async)
    Browser->>React: Submit login
    React->>API: POST /auth/login/
    API->>DB: Verify credentials and account status
    API-->>React: Access/refresh credentials
```

Token storage must be selected deliberately. Prefer secure, HttpOnly, SameSite cookies for browser refresh credentials when the deployment model supports them, with CSRF protection for cookie-authenticated requests. Do not store long-lived credentials in localStorage.

### Create post

1. Client submits text, audience and optional media.
2. API authenticates the user and validates payload and uploads.
3. Service layer checks account status and media constraints.
4. Database transaction creates post and media metadata.
5. Background task processes media if required.
6. API returns the created resource.
7. Notification/feed side effects are triggered only where product rules require them.

### Friend request

1. Requester submits a target user ID.
2. Service validates that both accounts are active, distinct and not blocked.
3. Service checks for an existing request or friendship.
4. Transaction creates or updates the relationship state.
5. Notification is queued for the recipient.

### Real-time message

1. Client requests a WebSocket connection with authenticated credentials.
2. Server authenticates the user and verifies conversation membership.
3. Client sends a message event with a validated payload.
4. Server persists the message before broadcasting.
5. Authorized participants receive the event.
6. REST endpoints remain available for history and reconnect recovery.

## 3. Feed design

For the MVP, generate a chronological feed on request:
- Determine the authenticated user's eligible sources.
- Apply post audience, friendship, block, deletion and moderation rules.
- Order by creation time and a stable tie-breaker.
- Paginate with a stable cursor where practical.

Do not expose private posts through cached feed responses. Cache keys must include the viewer identity and relevant permission context, or avoid caching personalized feed data initially.

## 4. Media handling

- Validate file size, extension and actual file type.
- Generate server-side storage names.
- Store media outside the web root in production.
- Consider malware scanning and image re-encoding.
- Serve private media through authorized, short-lived access URLs or an authenticated media endpoint.
- Strip unnecessary metadata where appropriate.
- Define retention and deletion behavior.

## 5. Reliability and consistency

- Use transactions for friendship transitions, reactions and message persistence.
- Add unique constraints for one reaction per user/post and one canonical friendship pair.
- Make background jobs idempotent.
- Retry transient task failures with bounded backoff.
- Do not rely on WebSocket delivery as the only record of a message or notification.

## 6. Performance

- Use `select_related` and `prefetch_related` based on query inspection.
- Paginate every potentially large collection.
- Index foreign keys and frequently filtered/sorted fields.
- Use Redis caching only for data with a clear invalidation strategy.
- Avoid calculating large counts repeatedly; consider denormalized counters only after measuring bottlenecks.
- Use a CDN/object storage for media at production scale.

## 7. Observability

Track:
- Request latency and error rate.
- Database query latency.
- Celery queue depth and task failures.
- WebSocket connection and delivery errors.
- Authentication failures and rate-limit events.
- Storage usage and media-processing failures.

Never log passwords, tokens, private message bodies or unnecessary personal data.

## 8. Growth path

1. Modular monolith and one PostgreSQL primary.
2. Add read replicas, CDN and optimized caching when metrics justify them.
3. Separate high-volume workers or real-time workloads if operationally necessary.
4. Extract a service only when there is a clear scaling, ownership or reliability benefit.
