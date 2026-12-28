# Software Requirements Specification

## 1. Project Overview

The Hospital Management System is a full-stack web application for patient,
doctor and administrator workflows. The implemented foundation includes
authentication, protected role routes, patient and doctor profiles,
appointments, clinical records, prescriptions, beds, billing, inventory,
notifications and emergency coordination.

## 2. User Roles

### Patient

- Register and authenticate
- Manage a private patient profile
- Search doctors
- View and manage permitted appointments
- View permitted clinical records and prescriptions
- View own billing

### Doctor

- Authenticate with doctor credentials
- Manage professional availability
- View authorized appointments
- Create and update authorized medical records
- Create prescriptions for authorized patients

### Administrator

- Manage accounts, departments and doctor profiles
- View live hospital statistics
- Manage beds and admissions
- Manage bills and inventory
- Send administrative notifications
- Register hospital coordination records

## 3. Functional Requirements

- REST APIs are versioned under `/api/v1`.
- Passwords are hashed with Argon2.
- JWT access tokens use role claims.
- Refresh tokens are stored as hashes and can be revoked.
- Patients cannot access clinical records assigned to another patient.
- Doctors can access only appointments and records assigned to them.
- Administrators cannot receive unrestricted clinical record access.
- Appointment booking validates schedule availability and overlaps.
- Beds prevent duplicate active patient or bed admission.
- Billing totals are calculated server-side.
- Inventory movement records preserve quantity history.
- Emergency recommendations use recorded hospital services and distance only.

## 4. Non-Functional Requirements

- Responsive React and Tailwind interface
- PostgreSQL persistence
- UTC database timestamps
- Secure environment configuration
- Dockerized development deployment
- Structured API validation and error responses
- Security response headers
- CORS restrictions
- Health endpoints

## 5. Safety Requirements

Emergency coordination is a prototype. It must not delay emergency care or
claim hospital bed availability without direct confirmation.
