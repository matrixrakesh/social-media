# API Documentation

## 1. Conventions

- Base path: `/api/v1/` (index view at `GET /api/v1/`)
- Interactive schema docs: `/api/docs/` (Swagger UI) and `/api/schema/` (OpenAPI 3 YAML/JSON)
- Health probe: `GET /api/v1/health/`
- Format: JSON (`multipart/form-data` for profile/post media uploads).
- Authentication: Bearer JWT access tokens + `HttpOnly` rotating refresh cookie (`refresh_token` scoped to `/api/v1/auth/`).
- Pagination: `FeedCursorPagination` on `/feed/`, `StandardPagePagination` on collection endpoints.
- Authorization: Server-side object-level checks on profiles, posts, comments, conversations, and notifications.

Example error:

```json
{
  "detail": "You do not have permission to perform this action.",
  "code": "permission_denied"
}
```

## 2. Implemented endpoints

### Authentication & WebSocket Ticket

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/register/` | Register account & send verification link |
| POST | `/auth/login/` | Authenticate (returns access token & sets `HttpOnly` refresh cookie) |
| POST | `/auth/logout/` | Logout & revoke refresh cookie |
| POST | `/auth/token/refresh/` | Rotate refresh cookie & issue new access token |
| GET | `/auth/me/` | Current authenticated user summary |
| POST | `/auth/verify-email/` | Verify email with signed token |
| POST | `/auth/resend-verification/` | Re-send verification link if unverified |
| POST | `/auth/ws-ticket/` | Issue single-use 30s WebSocket handshake ticket |
| POST | `/auth/password-reset/` | Request password reset link |
| POST | `/auth/password-reset/confirm/` | Complete password reset |
| POST | `/auth/change-password/` | Change password while signed in |
| POST | `/auth/deactivate/` | Soft-deactivate current user |

### Profiles

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/profiles/me/` | Current user's profile |
| PATCH | `/profiles/me/` | Update own profile |
| GET | `/profiles/{user_id}/` | View permitted profile |
| PATCH | `/profiles/me/privacy/` | Update privacy settings |

### Friends and connections

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/friends/` | List accepted friends |
| GET | `/friends/suggestions/` | Suggested users (excluding self, friends, blocks, and pending requests) |
| GET | `/friend-requests/` | List received or sent (`?direction=received|sent`) requests |
| POST | `/friend-requests/` | Send request |
| POST | `/friend-requests/{id}/accept/` | Accept request |
| POST | `/friend-requests/{id}/reject/` | Reject request |
| POST | `/friend-requests/{id}/cancel/` | Cancel sent request |
| DELETE | `/friends/{user_id}/` | Remove friend |
| POST | `/users/{user_id}/follow/` | Follow user |
| DELETE | `/users/{user_id}/follow/` | Unfollow user |
| GET | `/blocks/` | List blocked users |
| POST | `/users/{user_id}/block/` | Block user |
| DELETE | `/users/{user_id}/block/` | Unblock user |

### Posts and feed

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/feed/` | Current user's feed |
| GET | `/posts/` | List visible posts |
| POST | `/posts/` | Create post |
| GET | `/posts/{id}/` | Retrieve visible post |
| PATCH | `/posts/{id}/` | Update own post |
| DELETE | `/posts/{id}/` | Delete own post |
| POST | `/posts/{id}/share/` | Share eligible post |

### Comments and reactions

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/posts/{id}/comments/` | List comments |
| POST | `/posts/{id}/comments/` | Add comment |
| PATCH | `/comments/{id}/` | Edit own comment |
| DELETE | `/comments/{id}/` | Delete own comment |
| PUT | `/posts/{id}/reaction/` | Create/change reaction |
| DELETE | `/posts/{id}/reaction/` | Remove reaction |

### Messaging and notifications

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/conversations/` | List user's conversations |
| POST | `/conversations/` | Create or retrieve one-to-one conversation |
| GET | `/conversations/{id}/messages/` | Read message history |
| POST | `/conversations/{id}/messages/` | Send message via REST fallback |
| GET | `/notifications/` | List notifications |
| POST | `/notifications/{id}/read/` | Mark one as read |
| POST | `/notifications/read-all/` | Mark all as read |

### Search

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/search/users/?q=` | Search permitted users |
| GET | `/search/posts/?q=` | Search visible posts |

## 3. Pagination

Choose one pagination style and use it consistently. Cursor pagination is recommended for feeds and message history because new records can be inserted while a user scrolls.

Example response:

```json
{
  "next": "opaque-next-cursor",
  "previous": null,
  "results": []
}
```

## 4. WebSocket events

Authenticated ASGI route:

`/ws/conversations/{conversation_id}/`

Handshake authentication:
- Browser clients exchange an access token via `POST /api/v1/auth/ws-ticket/` for a 30-second single-use ticket and connect using `Sec-WebSocket-Protocol: pulsecircle.v1, ticket.<ticket>` (validated against `AllowedHostsOriginValidator`).
- Non-browser ASGI clients may send `Authorization: Bearer <access_token>`. Raw `?token=` query parameters are rejected.

Client event:

```json
{
  "type": "message.send",
  "client_message_id": "client-generated-id",
  "body": "Hello"
}
```

Server event:

```json
{
  "type": "message.created",
  "message": {
    "id": "message-id",
    "sender_id": "user-id",
    "body": "Hello",
    "created_at": "ISO-8601 timestamp"
  }
}
```

The server must authenticate the connection and verify conversation membership. Validate payload size and rate-limit message creation. Persist before broadcast.

## 5. Status code guidance

- `200`: successful read/update/action
- `201`: resource created
- `204`: successful deletion with no response body
- `400`: invalid input
- `401`: unauthenticated
- `403`: authenticated but forbidden
- `404`: missing or intentionally undisclosed resource
- `409`: state conflict
- `429`: rate limit exceeded

All endpoints are documented live via `drf-spectacular` at `/api/docs/` and validated in CI (`manage.py spectacular --validate --fail-on-warn`).
