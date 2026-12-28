# API Documentation

Interactive OpenAPI documentation is available when the backend is running:

- Container: `http://localhost:18000/api/v1/docs`
- Local development: `http://127.0.0.1:8000/api/v1/docs`

## Authentication

```text
POST /api/v1/auth/register
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
GET  /api/v1/auth/me
```

## Core Modules

```text
GET/PUT /api/v1/patients/me
GET/PATCH /api/v1/doctors
GET/POST/PATCH /api/v1/appointments
POST/PATCH /api/v1/medical/records
POST/GET /api/v1/medical/prescriptions
GET/PATCH /api/v1/admin
GET/POST/PATCH /api/v1/beds
GET/POST /api/v1/billing
GET/POST/PATCH /api/v1/inventory
GET/PATCH/POST /api/v1/notifications
POST/GET/PATCH /api/v1/emergency
```

All protected endpoints require an `Authorization: Bearer <access-token>` header.
