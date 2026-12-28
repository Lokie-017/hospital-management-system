# Demonstration Workflow

## 1. Start the Stack

```powershell
cd E:\final_year_project
docker compose up --build -d
docker compose exec backend alembic upgrade head
```

## 2. Verify Services

- Open `http://localhost:5173/login`
- Open `http://localhost:18000/api/v1/docs`
- Open `http://localhost:18000/api/v1/health/database`

## 3. Patient Workflow

1. Register a synthetic patient account.
2. Open the patient profile and update synthetic details.
3. Search for a synthetic doctor.
4. Use the appointment API to create a valid scheduled appointment.

## 4. Doctor Workflow

1. Sign in with a doctor account created by the administrator.
2. Open the doctor dashboard.
3. Review assigned appointments.
4. Create or update authorized clinical records and prescriptions.

## 5. Administrator Workflow

1. Sign in with an administrator account.
2. Open live hospital statistics.
3. Manage accounts and departments.
4. Demonstrate bed allocation and discharge using synthetic records.
5. Create a bill and inventory movement.

## 6. Emergency Workflow

1. Register a synthetic hospital and services.
2. Create an emergency request as an authorized doctor.
3. Observe service-matching and distance ranking.
4. Explain that matching is a coordination aid and not live bed confirmation.

Do not use real patient details or real medical information during demonstrations.
