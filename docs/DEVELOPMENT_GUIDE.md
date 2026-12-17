# Development Guide

## 1. Working principles

- Prefer readable, explicit code over clever shortcuts.
- Keep business logic in domain/service layers rather than React components or large API views.
- Validate input at system boundaries.
- Enforce permissions on the server for every protected resource.
- Keep API contracts and documentation synchronized.
- Add tests with each feature.
- Avoid unrelated refactoring in feature branches.

## 2. Backend conventions

- Follow PEP 8.
- Use descriptive names and small functions.
- Use serializers for input/output validation.
- Use permission classes and queryset filtering for access control.
- Use `transaction.atomic()` for multi-record state changes.
- Use `select_related()` and `prefetch_related()` where appropriate.
- Avoid exposing internal model fields unintentionally.
- Keep secrets in environment variables or a secret manager.

Suggested app structure:

```text
posts/
├── migrations/
├── tests/
│   ├── test_models.py
│   ├── test_api.py
│   └── test_permissions.py
├── models.py
├── serializers.py
├── permissions.py
├── services.py
├── views.py
└── urls.py
```

Do not create empty layers solely to follow a template. Add modules when they provide a clear responsibility.

## 3. Frontend conventions

- Use functional components and React Hooks.
- Keep components focused and reusable.
- Separate API calls from presentation.
- Handle loading, empty, success and error states.
- Use semantic HTML and accessible labels.
- Avoid storing sensitive long-lived tokens in browser localStorage.
- Use a consistent state-management approach; do not introduce Redux unless application complexity warrants it.

## 4. Git workflow

1. Create a branch from the agreed base branch.
2. Make a focused change.
3. Add or update tests.
4. Run formatters, linters and tests.
5. Review the diff for secrets, debug code and unrelated changes.
6. Open a pull request with context, implementation notes and test results.

Suggested branch names:
- `feature/profile-management`
- `fix/feed-permission-check`
- `docs/update-installation-guide`

## 5. AI-assisted development workflow

When using an AI coding assistant:
1. Provide the relevant requirement and existing file context.
2. Ask it to inspect before changing files.
3. Request a concise implementation plan.
4. Review proposed changes before applying them.
5. Run tests and inspect the diff yourself.
6. Ask for an explanation of unfamiliar code.
7. Update documentation only after verifying the implementation.

Do not accept generated code without review. Never provide secrets, private user data or production credentials to an AI tool.

## 6. Code review checklist

- Does the change satisfy the requirement?
- Are authorization and privacy rules enforced?
- Are validation and error cases covered?
- Are database queries efficient enough?
- Are migrations safe?
- Are tests meaningful?
- Is the API/UI accessible and consistent?
- Are logs free of sensitive data?
- Is documentation updated?
