# System Architecture

## Overview

```text
React / TypeScript
       |
       | REST / JSON
       v
FastAPI Application
       |
       | SQLAlchemy
       v
PostgreSQL
```

## Frontend

- React 19
- Vite
- TypeScript
- Tailwind CSS
- React Router
- Axios
- Protected role layouts

## Backend

- FastAPI
- Pydantic
- SQLAlchemy 2
- Alembic
- Python-Jose
- Argon2
- Pytest

## Modules

The backend uses a modular monolith:

- Authentication and authorization
- Patient profiles
- Doctor and department profiles
- Schedules and appointments
- Medical records and prescriptions
- Administration
- Beds and admissions
- Billing and payments
- Inventory
- Notifications
- Emergency coordination

## Deployment

Docker Compose runs PostgreSQL, FastAPI and Nginx. A named PostgreSQL volume
provides persistent database storage.
