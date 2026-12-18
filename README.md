# PulseCircle — Social Media Platform

An original social networking application built with **Django 5.2**, **Django REST Framework**, **Django Channels**, **PostgreSQL 16**, and **React 18 (Vite + Axios)** supporting user profiles and privacy controls, friendships/follows/blocking, audience-controlled posts and shares, reactions, 1-level comment threads, cursor-paginated chronological feeds, real-time WebSocket + REST messaging, notifications, user/post search, and content moderation.

## Technology stack

- **Backend:** Python 3.12+, Django 5.2, Django REST Framework 3.16
- **Frontend:** React 18, React Router 6, Axios, Vite 5
- **Database:** PostgreSQL 16 (`psycopg`)
- **Authentication:** JWT access tokens + `HttpOnly` rotating refresh cookies
- **Real time:** Django Channels 4, Daphne (ASGI), WebSockets with Redis Channel Layer (`channels-redis`, `InMemoryChannelLayer` fallback when `REDIS_URL` is unset)
- **Media & Static:** Pillow, WhiteNoise
- **API documentation:** OpenAPI 3 / Swagger UI (`drf-spectacular`)
- **Testing:** `pytest`, `pytest-django`, `pytest-asyncio`, `coverage`, Vitest, React Testing Library
- **Deployment:** Docker, Docker Compose, Nginx, Daphne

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

- [Installation Guide](INSTALL.md)
- [Project Requirements](docs/PROJECT_REQUIREMENTS.md)
- [Architecture](docs/ARCHITECTURE.md)
- [System Design](docs/SYSTEM_DESIGN.md)
- [Database Design](docs/DATABASE_DESIGN.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Development Roadmap](docs/DEVELOPMENT_ROADMAP.md)
- [Development Guide](docs/DEVELOPMENT_GUIDE.md)
- [Testing Guide](docs/TESTING_GUIDE.md)
- [Deployment Guide](docs/DEPLOYMENT_GUIDE.md)
- [Security Guidelines](docs/SECURITY_GUIDELINES.md)
- [Contributing](docs/CONTRIBUTING.md)
- [Changelog](docs/CHANGELOG.md)

## Repository structure

```text
social-media/
├── backend/
│   ├── config/
│   │   └── settings/
│   ├── apps/
│   │   ├── accounts/
│   │   ├── comments/
│   │   ├── common/
│   │   ├── feeds/
│   │   ├── friendships/
│   │   ├── messaging/
│   │   ├── notifications/
│   │   ├── posts/
│   │   ├── profiles/
│   │   ├── reactions/
│   │   └── search/
│   ├── manage.py
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   ├── public/
│   └── src/
│       ├── app/
│       ├── components/
│       ├── features/
│       │   ├── auth/
│       │   ├── comments/
│       │   ├── feed/
│       │   ├── friends/
│       │   ├── messaging/
│       │   ├── notifications/
│       │   ├── posts/
│       │   ├── profile/
│       │   └── search/
│       ├── hooks/
│       ├── layouts/
│       ├── services/
│       └── styles/
├── docs/
├── infrastructure/
│   ├── backend.Dockerfile
│   ├── frontend.Dockerfile
│   └── nginx.conf
├── docker-compose.yml
├── INSTALL.md
├── README.md
└── .gitignore
```

## Project status & verified checks

Core backend (`backend/apps/`), PostgreSQL 16 schema, Channels WebSocket messaging (`/ws/conversations/{id}/`), OpenAPI 3 docs (`/api/docs/`), Docker/Nginx configuration (`infrastructure/`), and React frontend (`frontend/`) are implemented and verified:

- **Backend checks (`PostgreSQL 16`):** `manage.py check`, `makemigrations --check --dry-run`, `spectacular --validate --fail-on-warn` (0 warnings)
- **Backend suite (`pytest`):** `10 passed`, `91%` coverage
- **Frontend suite (`frontend/`):** `npm run lint` (0 errors), `npm test` (`7 passed` Vitest tests), `npm run build` (clean production bundle)
- **Seed command:** `python backend/manage.py seed_demo` populates 6 demo accounts:
  - Standard users (`DemoPass123!`): `alice@pulsecircle.local`, `bob@pulsecircle.local`, `david@pulsecircle.local`, `emma@pulsecircle.local`, `frank@pulsecircle.local`
  - Superuser / moderator (`ModPass123!`): `claire@pulsecircle.local`

## License

Choose and add an appropriate license before public distribution.
