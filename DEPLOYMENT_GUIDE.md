# Deployment Guide

## Local Docker deployment

1. Create the environment file:

```powershell
Copy-Item .env.example .env
```

2. Replace every placeholder secret in `.env`, especially `POSTGRES_PASSWORD`
   and `SECRET_KEY`.

3. Start Docker Desktop, then run:

```powershell
docker compose up --build -d
docker compose ps
```

4. Verify the services:

- Frontend: `http://localhost:5173`
- Backend health: `http://localhost:8000/api/v1/health`
- API documentation: `http://localhost:8000/api/v1/docs`

## PostgreSQL migrations

The backend container starts without automatically applying migrations.
Run migrations after the database is healthy:

```powershell
docker compose exec backend alembic upgrade head
```

## Production configuration

Set `ENVIRONMENT=production` and provide a random `SECRET_KEY` of at least
32 characters. Restrict `ALLOWED_CORS_ORIGINS` to the deployed frontend origin.
Use HTTPS at the reverse-proxy or hosting platform.

Never commit `.env`, database credentials or private API keys.

## Persistent storage

Docker Compose stores PostgreSQL data in the `postgres_data` named volume.

```powershell
docker compose down
docker compose down -v
```

Do not use `docker compose down -v` unless all database data should be deleted.

## Container shutdown

```powershell
docker compose down
docker compose logs --tail=100 backend
docker compose logs --tail=100 postgres
docker compose logs --tail=100 frontend
```
