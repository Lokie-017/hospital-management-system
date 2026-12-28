# Installation Guide

## Prerequisites

- Docker Desktop
- Python 3.12 for non-container development
- Node.js 24 or a supported LTS release
- PostgreSQL only if not using Docker

## Docker Development

```powershell
cd E:\final_year_project
Copy-Item .env.example .env
docker compose up --build -d
docker compose exec backend alembic upgrade head
```

Open:

- Frontend: `http://localhost:5173`
- Backend: `http://localhost:18000`
- API docs: `http://localhost:18000/api/v1/docs`

## Local Backend

```powershell
cd E:\final_year_project\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

## Local Frontend

```powershell
cd E:\final_year_project\frontend
npm install
npm run dev
```
