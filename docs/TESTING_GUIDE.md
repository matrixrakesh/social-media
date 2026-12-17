# Testing Guide

## 1. Testing objectives

Verify functional correctness, permissions, privacy, reliability and usability. Tests should cover both successful and denied operations.

## 2. Backend testing

Use Django's test framework or pytest with pytest-django.

Recommended coverage:
- Model constraints and relationships.
- Serializer validation.
- Authentication and token lifecycle.
- Object-level permissions.
- Post audience visibility.
- Friend request state transitions.
- Blocking behavior.
- Reaction uniqueness.
- Comment ownership and reply depth.
- Message conversation membership.
- Notification privacy.
- Search visibility.
- File upload validation.

Example:

```bash
cd backend
python manage.py test
```

If pytest is configured:

```bash
pytest
```

## 3. Frontend testing

Use React Testing Library and the test runner selected by the project.

Test:
- Form validation and error display.
- Login and registration flows.
- Protected route behavior.
- Feed loading, empty and error states.
- Post creation and editing.
- Reaction and comment interactions.
- Accessible labels and keyboard interactions.
- API failure handling.

Example commands depend on the configured scripts:

```bash
cd frontend
npm test
npm run build
```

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
