# Database Design

## 1. Database choice

Use PostgreSQL with Django ORM. Use Django migrations as the authoritative schema history. Create a custom user model before the first migration.

## 2. Core entities

| Entity | Important fields | Notes |
|---|---|---|
| User | id, username, email, password, is_active, date_joined | Custom Django user; password is hashed |
| UserProfile | user_id, display_name, bio, avatar, cover_image | One-to-one with User |
| PrivacySettings | user_id, profile_visibility, default_post_audience | One-to-one with User |
| FriendRequest | id, sender_id, receiver_id, status, created_at | Pending/accepted/rejected/cancelled |
| Friendship | id, user_low_id, user_high_id, created_at | Canonical pair with unique constraint |
| Follow | follower_id, followed_id, created_at | Unique pair |
| BlockedUser | blocker_id, blocked_id, created_at | Unique pair; no self-block |
| Post | id, author_id, body, audience, created_at, updated_at, status | Author and audience rules |
| PostMedia | id, post_id, storage_key, media_type, size_bytes | Store metadata, not raw binary |
| SharedPost | id, sharer_id, original_post_id, caption, created_at | Preserve original author and visibility |
| Comment | id, post_id, author_id, parent_id, body, created_at | Limit nesting depth in service validation |
| Reaction | id, post_id, user_id, reaction_type, created_at | Unique constraint on post/user |
| Conversation | id, created_at, updated_at | One-to-one conversation initially |
| ConversationParticipant | conversation_id, user_id, joined_at, last_read_at | Unique conversation/user |
| Message | id, conversation_id, sender_id, body, created_at, read_at | Verify sender is participant |
| Notification | id, recipient_id, actor_id, type, target_type, target_id, read_at, created_at | Avoid leaking restricted target data |
| ContentReport | id, reporter_id, target_type, target_id, reason, status, created_at | Moderation workflow |
| AuditEvent | id, actor_id, action, target_type, target_id, created_at | Restricted staff audit trail |

Use UUID primary keys if public identifiers should not expose sequential database IDs. This is a design choice to finalize before implementation.

## 3. Relationship overview

```mermaid
erDiagram
    USER ||--|| USER_PROFILE : has
    USER ||--|| PRIVACY_SETTINGS : configures
    USER ||--o{ POST : authors
    POST ||--o{ POST_MEDIA : contains
    POST ||--o| SHARED_POST : shared_as
    USER ||--o{ SHARED_POST : shares
    POST ||--o{ COMMENT : receives
    COMMENT ||--o{ COMMENT : replies
    POST ||--o{ REACTION : receives
    USER ||--o{ FRIEND_REQUEST : sends
    USER ||--o{ FRIEND_REQUEST : receives
    USER ||--o{ FRIENDSHIP : pairs
    USER ||--o{ FOLLOW : follows
    USER ||--o{ BLOCKED_USER : blocks
    USER ||--o{ NOTIFICATION : receives
    USER ||--o{ MESSAGE : sends
    CONVERSATION ||--o{ MESSAGE : contains
    CONVERSATION ||--o{ CONVERSATION_PARTICIPANT : has
    USER ||--o{ CONVERSATION_PARTICIPANT : joins
    USER ||--o{ CONTENT_REPORT : files
    USER ||--o{ AUDIT_EVENT : records
```

## 4. Constraints and indexes

Recommended constraints:
- Unique username and normalized email according to product policy.
- Unique `(post_id, user_id)` on Reaction.
- Unique `(follower_id, followed_id)` on Follow.
- Unique `(blocker_id, blocked_id)` on BlockedUser.
- Unique canonical friendship pair `(user_low_id, user_high_id)`.
- Check that relationship endpoints are not the same user.
- Unique `(conversation_id, user_id)` on ConversationParticipant.
Implemented composite indexes:
- `Post`: `posts_author_created_idx` `(author_id, created_at)`, `posts_audience_created_idx` `(audience, created_at)`
- `Message`: `messaging_conv_created_idx` `(conversation_id, created_at)`
- `Notification`: `notif_recip_read_created_idx` `(recipient_id, read_at, created_at)`

Validate constraints against actual query patterns and PostgreSQL capabilities.

## 5. Relationship state rules

Friend requests should have explicit states and legal transitions. A Friendship row should represent an accepted connection; avoid storing duplicate directional friendship rows. A canonical pair can be formed by sorting the two user IDs in the service layer and enforcing uniqueness in the database.

Blocking takes precedence over following/friendship for access and interaction. Define whether blocking removes an existing friendship/follow and document that behavior.

## 6. Data lifecycle

Define policies for:
- Account deactivation and deletion.
- Post and media deletion.
- Message retention.
- Notification retention.
- Moderation evidence.
- Backups and restoration.
- User data export, where required by applicable law.

Do not assume cascading deletion is appropriate for every relationship. Review each foreign key's `on_delete` behavior.
