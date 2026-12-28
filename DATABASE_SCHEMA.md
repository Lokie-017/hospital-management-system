# Database Schema

## Core Entities

The PostgreSQL schema includes:

- `users`
- `refresh_tokens`
- `patients`
- `doctors`
- `departments`
- `doctor_schedules`
- `appointments`
- `medical_records`
- `diagnoses`
- `medical_record_audits`
- `prescriptions`
- `prescription_items`
- `beds`
- `admissions`
- `bills`
- `payments`
- `inventory_items`
- `inventory_transactions`
- `notifications`
- `hospitals`
- `hospital_services`
- `emergency_requests`
- `hospital_notifications`

## Key Relationships

- A user owns an optional patient or doctor profile.
- Patients and doctors are linked to appointments.
- Appointments may be linked to medical records.
- Medical records own diagnoses, audits and prescriptions.
- Prescriptions contain prescription items.
- Beds belong to optional departments and admissions.
- Admissions link patients to beds.
- Bills link patients to optional appointments.
- Inventory items own stock movement transactions.
- Emergency requests own hospital notifications.

## Migration State

Schema changes are managed by Alembic. The latest verified migration is
`4df5fe62e4d9_create_emergency_recommendation`.
