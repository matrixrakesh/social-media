# Deployment Guide

## 1. Deployment topology

Recommended initial production topology:
- React static build served through Nginx or a static hosting/CDN service.
- Django application served by Gunicorn for WSGI-only deployments, or a supported ASGI server for Channels.
- PostgreSQL managed service or secured database host.
- Redis managed service or secured private instance.
- Celery worker process for background jobs.
- Object storage for uploaded media.
- TLS for all public traffic.

If WebSockets are enabled, configure the reverse proxy and application server for ASGI/WebSocket traffic.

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

Use separate services for:
- frontend/web proxy
- Django API / ASGI
- Celery worker
- PostgreSQL (development only or managed in production)
- Redis (development only or managed in production)

Pin image versions and dependencies. Use non-root container users where practical. Do not bake secrets into images.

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
