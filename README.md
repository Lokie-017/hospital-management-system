# Hospital Management System

## Phase 1 - Project Foundation

This repository contains the initial full-stack foundation:

- React 19, TypeScript and Vite frontend
- Tailwind CSS
- FastAPI backend
- SQLAlchemy database integration
- PostgreSQL with Docker Compose
- Dockerfiles and health endpoints

Python 3.12+ is required for backend development and container deployments. Docker is currently available in the environment.

## Local setup

```powershell
Copy-Item .env.example .env

cd backend
python -m venv .venv
.\\.venv\\Scripts\\python.exe -m pip install -r requirements.txt
.\\.venv\\Scripts\\python.exe -m pytest
.\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --reload
```

In another terminal:

```powershell
cd frontend
npm install
npm run dev
npm run build
```

## Docker setup

```powershell
Copy-Item .env.example .env
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend health: http://localhost:8000/api/v1/health
- API documentation: http://localhost:8000/api/v1/docs

## Phase 2 - Database configuration

The backend supports PostgreSQL through `DATABASE_URL` and SQLite for local tests.
Alembic reads the application database setting and stores migrations in
`backend/migrations`.

Create or apply migrations from the backend directory:

```powershell
cd backend
.\.venv\Scripts\alembic.exe revision --autogenerate -m "describe schema"
.\.venv\Scripts\alembic.exe upgrade head
```

Database health endpoint:

```text
GET /api/v1/health/database
```

## Phase 3 - Authentication

Authentication supports:

- Patient registration
- Login and logout
- Argon2 password hashing
- HS256 access tokens
- Stored refresh tokens with expiry and revocation
- `/api/v1/auth/me`
- Role-based authorization dependencies for patient, doctor and administrator users

Use synthetic values only during development:

```text
POST /api/v1/auth/register
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
GET /api/v1/auth/me
```

## Phase 4 - Patient management

Patient accounts automatically receive a private patient profile at registration.

```text
GET /api/v1/patients/me
PUT /api/v1/patients/me
GET /api/v1/patients/{patient_id}
GET /api/v1/patients
```

Patients can only access their own profile. Profile listing and individual
administrative access are restricted to the administrator role. Doctor access
to patient records will be implemented only after appointment authorization
exists.

## Phase 5 - Doctor and department management

Administrators create doctor accounts and departments. Public doctor search
supports specialization and department filtering.

```text
GET   /api/v1/departments
POST  /api/v1/departments
PATCH /api/v1/departments/{department_id}
GET   /api/v1/doctors
GET   /api/v1/doctors/{doctor_id}
POST  /api/v1/doctors
PATCH /api/v1/doctors/{doctor_id}
PATCH /api/v1/doctors/{doctor_id}/status
```

Doctor profiles are private to the doctor or administrator for updates.
Public search excludes inactive accounts by default.

## Phase 6 - Appointment management

Doctors create availability schedules. Patients may book only inside the
doctor's schedule and cannot create overlapping doctor or patient appointments.

```text
POST  /api/v1/appointments/schedules
GET   /api/v1/appointments/schedules/{doctor_id}
POST  /api/v1/appointments
GET   /api/v1/appointments/my
PATCH /api/v1/appointments/{appointment_id}
```

Patients may reschedule or cancel their own appointments. Doctors may confirm,
complete, reject or mark appointments as no-shows. Administrators may monitor
appointments and perform controlled updates.

## Phase 7 - Medical records and prescriptions

Medical records require an authorized appointment between the record doctor
and patient. Only the authorized doctor can create or update records and
prescriptions. Patients can retrieve their own permitted records. Clinical
records and prescriptions are excluded from unrestricted administrator access.

```text
POST  /api/v1/medical/records
GET   /api/v1/medical/records/{record_id}
PATCH /api/v1/medical/records/{record_id}
POST  /api/v1/medical/prescriptions
GET   /api/v1/medical/prescriptions/{prescription_id}
```

## Phase 8 - Administrator dashboard

The administrator dashboard and account management APIs use live database
records. Statistics are not seeded or hardcoded.

```text
GET   /api/v1/admin/dashboard
GET   /api/v1/admin/accounts
PATCH /api/v1/admin/accounts/{account_id}/status
GET   /api/v1/admin/appointments/recent
```

## Phase 9 - Bed and admission management

Bed allocation is restricted to administrators and atomically updates the
allocated bed status. The system prevents a bed or patient from having multiple
active admissions.

```text
POST /api/v1/beds
GET  /api/v1/beds
PATCH /api/v1/beds/{bed_id}
POST /api/v1/beds/admissions
GET  /api/v1/beds/admissions
POST /api/v1/beds/admissions/{admission_id}/discharge
```

## Phase 10 - Billing and inventory

Bill totals are calculated from consultation and service charges. Payments
transition bills to partially paid or paid and cannot exceed the outstanding
amount. Inventory movements record quantity changes and preserve stock history.

```text
POST /api/v1/billing/bills
GET  /api/v1/billing/bills
POST /api/v1/billing/bills/{bill_id}/payments
POST /api/v1/inventory/items
GET  /api/v1/inventory/items
PATCH /api/v1/inventory/items/{item_id}
POST /api/v1/inventory/items/{item_id}/movements
```

## Phase 11 - Notification management

Notifications are persisted in the database and assigned to authenticated users.
Users can list and mark only their own notifications. SMTP delivery is optional;
when credentials are absent, notifications remain available through the
development in-app fallback.

```text
GET   /api/v1/notifications/my
PATCH /api/v1/notifications/{notification_id}/read
POST  /api/v1/notifications
```

## Phase 12 - Emergency hospital recommendation

This prototype creates coordination requests only. It uses:

- Verified database hospital records
- Hospital service matching
- Haversine distance ranking
- Optional external configuration fields
- Recorded hospital response statuses

It never claims a bed is available without a direct hospital confirmation.
It includes a disclaimer that emergency services must not be delayed.

```text
POST /api/v1/emergency/hospitals
POST /api/v1/emergency/requests
GET  /api/v1/emergency/requests/{request_id}
PATCH /api/v1/emergency/notifications/{notification_id}/response
```

## Phase 13 - Frontend integration

The React application uses:

- BrowserRouter and protected role routes
- Access-token storage and `/auth/me` restoration
- Patient, doctor and administrator layouts
- Login and patient registration
- Live administrator dashboard aggregates
- Live doctor and patient appointment queries
- Live patient profile and doctor search screens

Start development servers:

```powershell
cd E:\final_year_project\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload

# Separate terminal
cd E:\final_year_project\frontend
npm run dev
```

## Phase 14 - Testing and security validation

Security controls include:

- Security response headers
- Configurable CORS origins
- Authentication endpoint rate limiting
- Structured 401 and 422 responses
- Production secret-strength validation
- Pydantic input validation
- SQLAlchemy parameterized database access
- Role and object-level authorization tests

Validation:

```powershell
cd E:\final_year_project\backend
.\.venv\Scripts\python.exe -m pytest -q

cd ..\frontend
npm run build
```

## Phase 15 - Docker and deployment

Docker Compose runs PostgreSQL 18, the Python 3.12 FastAPI backend and the
Nginx-served React frontend. PostgreSQL 18 uses a named volume mounted at
`/var/lib/postgresql`.

```powershell
docker compose up --build -d
docker compose exec backend alembic upgrade head
docker compose ps
```

Endpoints:

- Frontend: `http://localhost:5173`
- Backend health: `http://localhost:18000/api/v1/health`
- Database health: `http://localhost:18000/api/v1/health/database`
- API documentation: `http://localhost:18000/api/v1/docs`

## Phase 16 - Final documentation

Project documentation:

- [SRS.md](SRS.md)
- [SYSTEM_ARCHITECTURE.md](SYSTEM_ARCHITECTURE.md)
- [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md)
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md)
- [INSTALLATION_GUIDE.md](INSTALLATION_GUIDE.md)
- [TESTING_REPORT.md](TESTING_REPORT.md)
- [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)
- [DEMO_WORKFLOW.md](DEMO_WORKFLOW.md)
