# Security Guidelines

## 1. Security principles

Use defense in depth, least privilege, secure defaults and privacy by design. Security controls must be implemented in the backend; frontend hiding is not authorization.

## 2. Authentication

- Use Django's password hashing framework.
- Enforce reasonable password policy and protect login/reset endpoints with rate limits.
- Use short-lived access tokens and a controlled refresh-token lifecycle.
- Revoke or rotate refresh credentials on logout and security-sensitive events.
- Protect cookie-based authentication with HttpOnly, Secure and appropriate SameSite settings plus CSRF controls.
- Do not store long-lived credentials in localStorage.
- Verify email ownership before enabling sensitive account actions.

## 3. Authorization and privacy

- Check permissions for every object read and write.
- Filter querysets so inaccessible objects are not returned.
- Centralize post audience and block rules.
- Apply the same privacy policy to feed, search, notifications, shares and media.
- Verify conversation membership for REST and WebSocket access.
- Avoid leaking whether sensitive/private records exist where disclosure itself is harmful.

## 4. Input and output safety

- Validate all input using serializers and domain rules.
- Escape or safely render user-generated content.
- Sanitize rich text if rich text is introduced.
- Prevent SQL injection by using ORM parameterization; avoid unsafe raw SQL.
- Configure CORS narrowly.
- Apply CSRF protection where cookie authentication is used.
- Set appropriate security headers.

## 5. File uploads

- Enforce size limits.
- Validate actual file content/type, not just filename extension.
- Generate storage names server-side.
- Store uploads outside executable web roots.
- Consider malware scanning and safe image re-encoding.
- Prevent unauthorized access to private media.
- Limit video formats and processing resources.

## 6. Abuse prevention

- Rate-limit login, password reset, friend requests, comments, messages and search.
- Add reporting, blocking and moderation workflows.
- Limit message and post payload sizes.
- Prevent spam through quotas and abuse monitoring.
- Audit privileged moderation actions.

## 7. Secrets and infrastructure

- Keep secrets out of Git, logs, images and client bundles.
- Use separate credentials per environment.
- Restrict database and Redis network access.
- Patch dependencies and base images.
- Use TLS in transit and encryption at rest where available.
- Limit production shell and admin access.

## 8. Logging and data handling

- Never log passwords, access tokens, refresh tokens or private message bodies.
- Minimize personal data in analytics and logs.
- Define retention, export and deletion procedures.
- Restrict access to audit logs.
- Review applicable privacy and data-protection laws for the deployment region.

## 9. Release security checklist

- [ ] Authorization tests cover owner and non-owner access.
- [ ] Private feed/search/media paths are tested.
- [ ] WebSocket authentication and membership are tested.
- [ ] Upload validation and size limits are active.
- [ ] Rate limiting is configured.
- [ ] Dependencies are reviewed for known vulnerabilities.
- [ ] Production settings pass Django deployment checks.
- [ ] Secrets are not committed.
- [ ] Backup and restore procedures are tested.
