# Deployment Guide

## 1. Deployment topology

Implemented container & production topology (`docker-compose.yml` + `infrastructure/`):
- **Nginx (`nginx`)**: Multi-stage React build ([frontend.Dockerfile](file:///var/www/html/social-media/infrastructure/frontend.Dockerfile)) served with [nginx.conf](file:///var/www/html/social-media/infrastructure/nginx.conf), proxying `/api/`, `/admin/`, and `/ws/` to Daphne and serving `/static/` and `/media/`.
- **Django / Channels (`backend`)**: Served via Daphne ASGI (`config.asgi:application`) in [backend.Dockerfile](file:///var/www/html/social-media/infrastructure/backend.Dockerfile), running `manage.py migrate` on startup with `/api/v1/health/` healthcheck.
- **PostgreSQL 16 (`db`)**: Persistent `postgres_data` volume.
- **Redis 7 (`redis`)**: Connected via `REDIS_URL=redis://redis:6379/0` for `RedisChannelLayer` and cache.
- **TLS & Email**: Terminate TLS cleanly at your ingress/load balancer or Nginx SSL server block (`SECURE_SSL_REDIRECT=True`, `JWT_REFRESH_COOKIE_SECURE=True`, SMTP env vars in `.env`).

## 2. Production configuration

- Set `DEBUG=False`.
- Use a strong secret key from a secret manager.
- Configure exact allowed hosts and CORS origins.
- Use secure cookies and HTTPS settings.
- Configure trusted proxy headers carefully.
- Use production database credentials with least privilege.
- Configure email and media storage providers.
- Set logging, error reporting and health checks.
- Do not expose PostgreSQL or Redis publicly.

## 3. Containerization

`docker-compose.yml` runs four coordinated services:
- `db` (`postgres:16` with `pg_isready` healthcheck and `postgres_data` volume)
- `redis` (`redis:7-alpine` with `redis-cli ping` healthcheck)
- `backend` (`infrastructure/backend.Dockerfile`, Daphne ASGI, `config.settings.prod`, `media_data` & `static_data` volumes)
- `nginx` (`infrastructure/frontend.Dockerfile`, compiled React SPA + reverse proxy on `${NGINX_PORT:-8080}:80`)

Pin image versions and dependencies, keep secrets in `.env`, and set `SECURE_SSL_REDIRECT=True` / cookie `Secure` flags behind HTTPS in production.

## 4. Release procedure

1. Build and test application artifacts in CI.
2. Review dependency and container vulnerabilities.
3. Back up the database before schema changes.
4. Apply backward-compatible migrations.
5. Deploy application services.
6. Run health checks and smoke tests.
7. Monitor logs, latency and error rates.
8. Roll back application release if required; restore database only under a tested recovery plan.

## 5. Static and media files

- Build React static assets during CI.
- Serve static assets efficiently with cache headers.
- Store user uploads in durable object storage.
- Restrict access to private media.
- Configure lifecycle policies and backups.
- Never assume container-local uploads persist across deployments.

## 6. Backups and recovery

Define:
- Backup frequency and retention.
- Encryption at rest and in transit.
- Point-in-time recovery where available.
- Restore-test schedule.
- Recovery Time Objective (RTO) and Recovery Point Objective (RPO).

A backup is not proven until restoration has been tested.

## 7. Operations checklist

- [ ] HTTPS enabled
- [ ] Debug disabled
- [ ] Secrets managed outside source control
- [ ] Database backups configured and restore tested
- [ ] Redis and database network access restricted
- [ ] WebSocket proxy configured if used
- [ ] Media storage configured
- [ ] Monitoring and alerting enabled
- [ ] Error reporting enabled
- [ ] Migration and rollback plan documented
- [ ] Staff/admin access protected with MFA where available
