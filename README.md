# PulseCircle — Social Media Platform

An original social networking application built with **Django 5.2**, **Django REST Framework**, **Django Channels**, **PostgreSQL 16**, and **React 18 (Vite + Axios)** supporting user profiles and privacy controls, friendships/follows/blocking, audience-controlled posts and shares, reactions, 1-level comment threads, cursor-paginated chronological feeds, real-time WebSocket + REST messaging, notifications, user/post search, and content moderation.

## Technology stack

- **Backend:** Python 3.12+, Django, Django REST Framework
- **Frontend:** React, React Router, Axios
- **Database:** PostgreSQL
- **Authentication:** JWT (access and refresh tokens)
- **Real time:** Django Channels and WebSockets
- **Background work/cache:** Celery and Redis
- **API documentation:** OpenAPI / Swagger
- **Testing:** Django test framework or pytest, React Testing Library
- **Deployment:** Docker, Nginx, Gunicorn, ASGI server

Confirm supported versions and package compatibility before implementation.

## Core capabilities

1. Registration, login, logout, email verification and password reset
2. User profiles and privacy settings
3. Friend requests, following, blocking and suggestions
4. Text and media posts with visibility controls
5. Reactions, comments, replies and post sharing
6. Personalized news feed with pagination
7. One-to-one messaging and notifications
8. User and post search
9. Administration and content moderation

## Documentation

| File | Purpose |
|---|---|
| `INSTALL.md` (root) | Local installation, database setup, and verification guide |
| `PROJECT_REQUIREMENTS.md` | Product scope and functional requirements |
| `ARCHITECTURE.md` | High-level and application architecture |
| `SYSTEM_DESIGN.md` | Components, workflows and scalability |
| `DATABASE_DESIGN.md` | Entities, relationships and constraints |
| `API_DOCUMENTATION.md` | Planned REST API contract |
| `DEVELOPMENT_ROADMAP.md` | Phases, milestones and acceptance criteria |
| `DEVELOPMENT_GUIDE.md` | Coding conventions and workflow |
| `TESTING_GUIDE.md` | Test strategy and commands |
| `DEPLOYMENT_GUIDE.md` | Production deployment outline |
| `SECURITY_GUIDELINES.md` | Security requirements and checklist |
| `CONTRIBUTING.md` | Contribution workflow |
| `CHANGELOG.md` | Project change history |

## Suggested repository structure

```text
social-media-platform/
├── backend/
│   ├── config/
│   ├── apps/
│   │   ├── accounts/
│   │   ├── profiles/
│   │   ├── friendships/
│   │   ├── posts/
│   │   ├── comments/
│   │   ├── reactions/
│   │   ├── feeds/
│   │   ├── messaging/
│   │   ├── notifications/
│   │   └── common/
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── app/
│   │   ├── components/
│   │   ├── features/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── styles/
│   └── package.json
├── docs/
├── infrastructure/
├── .env.example
├── .gitignore
└── README.md
```

## Project status & verified checks

Core backend (`backend/apps/`), PostgreSQL 16 schema, Channels WebSocket messaging (`/ws/conversations/{id}/`), OpenAPI 3 docs (`/api/docs/`), Docker/Nginx configuration (`infrastructure/`), and React frontend (`frontend/`) are implemented and verified:

- **Backend checks (`PostgreSQL 16`):** `manage.py check`, `makemigrations --check --dry-run`, `spectacular --validate --fail-on-warn` (0 warnings)
- **Backend suite (`pytest`):** **7 passed** (auth & refresh cookie rotation, profile privacy/uploads, canonical friendships & blocking, post visibility/sharing/reactions/1-level comments/feed/search, moderation audit events, and async Channels WebSocket auth & broadcast), **86% coverage**
- **Frontend suite (`frontend/`):** `npm run lint` (0 errors), `npm test` (**4 passed** Vitest tests), `npm run build` (clean production bundle)
- **Seed command:** `python backend/manage.py seed_demo` creates synthetic accounts (`alice@pulsecircle.local` / `DemoPass123!`, `bob@pulsecircle.local` / `DemoPass123!`, `claire@pulsecircle.local` / `ModPass123!`)

## License

Choose and add an appropriate license before public distribution.
