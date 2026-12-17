# Project Requirements

## 1. Product overview

Build an original social networking web application inspired by common social media patterns. Users can create accounts, connect with other users, publish content, interact with posts, and communicate privately.

The product must not copy another platform's branding, proprietary assets, or exact interface.

## 2. Goals

- Deliver a usable social networking MVP.
- Provide secure authentication and authorization.
- Keep backend domains modular and frontend components reusable.
- Make the application responsive and accessible.
- Establish automated tests and maintainable documentation.
- Leave clear extension points for future features.

## 3. User roles

| Role | Capabilities |
|---|---|
| Visitor | View public landing and registration/login pages |
| Registered user | Manage own profile, connect, post and interact |
| Moderator | Review reports and moderate content, subject to assigned permissions |
| Administrator | Manage users, roles, configuration and moderation |

## 4. Functional requirements

### Authentication and accounts
- Register with validated account details.
- Authenticate and log out securely.
- Refresh access credentials using a refresh-token flow.
- Verify email addresses.
- Request and complete password resets.
- Change password while authenticated.
- Deactivate an account through a defined account lifecycle.
- Enforce permissions on every protected operation.

### Profiles
- View and edit one's own profile.
- Set display name, username, biography, location and website where appropriate.
- Upload profile and cover images.
- View other users' public profile information.
- Configure profile visibility.

### Connections
- Send, accept, reject and cancel friend requests.
- Remove an existing friendship.
- Follow and unfollow users independently of friendship, if product rules permit.
- Block and unblock users.
- Prevent duplicate or contradictory relationship records.
- Enforce blocking rules across search, feeds, profiles and messaging.

### Posts and media
- Create, read, update and delete posts subject to ownership and permissions.
- Attach validated image or video media.
- Set audience: public, friends, or private.
- Share a post with attribution to its original author.
- Preserve original post visibility when displaying a share.
- Paginate feed and post collections.

### Reactions and comments
- Allow one active reaction per user per post; changing reaction updates the existing record.
- Add, edit and delete comments subject to ownership and moderation rules.
- Support replies with a defined maximum nesting depth (MVP: one reply level).
- Display reaction and comment counts accurately.

### Feed
- Display eligible posts from the current user and permitted connections.
- Exclude content hidden by privacy, block, deletion or moderation rules.
- Sort by creation time for the initial chronological feed.
- Use cursor or page-number pagination consistently.

### Messaging
- Support one-to-one conversations.
- Verify conversation membership before reading or sending messages.
- Store message history.
- Provide sent/read state where enabled.
- Deliver messages over WebSockets, with REST history and fallback behavior.
- Apply rate limits and abuse controls.

### Notifications
- Notify users of relevant friend requests, accepted requests, reactions, comments, replies and messages.
- Support read/unread status and mark-as-read operations.
- Avoid leaking private content in notification previews.
- Support pagination and user-specific access control.

### Search
- Search users and public/authorized posts.
- Respect privacy, blocking and moderation rules.
- Validate and limit query length.
- Paginate results.

### Administration and moderation
- Use Django Admin initially for trusted staff.
- Provide reporting and review workflows before public launch.
- Record moderation actions in an audit trail.
- Restrict staff capabilities using explicit permissions.

## 5. Non-functional requirements

- **Security:** Apply least privilege, secure password handling, input validation, authorization checks and safe media handling.
- **Performance:** Paginate list endpoints; prevent N+1 queries; add indexes based on measured query patterns.
- **Reliability:** Use database transactions for multi-step state changes.
- **Maintainability:** Separate domain logic from HTTP and presentation layers.
- **Scalability:** Begin as a modular monolith; scale components only when measured needs justify it.
- **Accessibility:** Use semantic HTML, keyboard navigation, labels, sufficient contrast and accessible feedback.
- **Responsive design:** Support mobile, tablet and desktop viewports.
- **Observability:** Provide structured logs, error monitoring and health checks without logging secrets.
- **Privacy:** Minimize personal data collection and provide account/data lifecycle processes.

## 6. MVP scope

**Included:** authentication, profiles, friend requests, posts, image attachments, reactions, comments, chronological feed, basic search and notifications.

**Deferred:** groups, pages, events, stories, live streaming, recommendation algorithms, advanced analytics and large-scale distributed services.

## 7. Acceptance criteria

A release candidate should demonstrate:
- A user can register, verify, log in and log out.
- A user can create and update a profile.
- Two users can create and accept a friend request.
- A user can publish a post with an audience setting.
- Unauthorized users cannot retrieve restricted posts.
- Eligible users can react and comment.
- The feed excludes blocked and unauthorized content.
- Core flows have automated backend and frontend tests.
- Setup and deployment instructions are reproducible.
