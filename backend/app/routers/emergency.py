from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.authentication import get_current_user
from app.dependencies.permissions import require_roles
from app.models.emergency import (
    EmergencyRequest,
    EmergencyStatus,
    Hospital,
    HospitalNotification,
    HospitalService,
)
from app.models.user import User, UserRole
from app.schemas.emergency import (
    EmergencyRequestCreate,
    EmergencyRequestResponse,
    HospitalCreate,
    HospitalResponseUpdate,
)
from app.services.emergency_service import rank_matching_hospitals


router = APIRouter(prefix="/emergency", tags=["emergency"])


@router.post("/hospitals", status_code=201)
def create_hospital(
    payload: HospitalCreate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    if db.scalar(select(Hospital).where(Hospital.name == payload.name.strip())):
        raise HTTPException(status_code=409, detail="Hospital already exists")
    hospital = Hospital(
        name=payload.name.strip(),
        address=payload.address.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        phone=payload.phone,
        email=payload.email,
        is_active=payload.is_active,
    )
    db.add(hospital)
    db.flush()
    for service_name in set(payload.services):
        cleaned = service_name.strip()
        if cleaned:
            db.add(HospitalService(hospital_id=hospital.id, service_name=cleaned))
    db.commit()
    db.refresh(hospital)
    return {
        "id": hospital.id,
        "name": hospital.name,
        "address": hospital.address,
        "latitude": hospital.latitude,
        "longitude": hospital.longitude,
        "is_active": hospital.is_active,
        "services": [service.service_name for service in hospital.services],
    }


@router.post("/requests", response_model=EmergencyRequestResponse, status_code=201)
def create_emergency_request(
    payload: EmergencyRequestCreate,
    current_user: User = Depends(require_roles(UserRole.DOCTOR)),
    db: Session = Depends(get_db),
) -> dict:
    if current_user.doctor_profile is None:
        raise HTTPException(status_code=404, detail="Doctor profile not found")
    request = EmergencyRequest(
        doctor_id=current_user.doctor_profile.id,
        patient_identifier=payload.patient_identifier.strip(),
        emergency_information=payload.emergency_information.strip(),
        required_service=payload.required_service.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        status=EmergencyStatus.OPEN,
    )
    db.add(request)
    db.flush()

    matches = rank_matching_hospitals(
        db,
        payload.latitude,
        payload.longitude,
        payload.required_service,
    )
    for hospital, distance, matched_services in matches:
        db.add(HospitalNotification(
            emergency_request_id=request.id,
            hospital_id=hospital.id,
            distance_km=distance,
            response_status="pending",
        ))
    db.commit()
    db.refresh(request)
    return {
        "id": request.id,
        "doctor_id": request.doctor_id,
        "patient_identifier": request.patient_identifier,
        "emergency_information": request.emergency_information,
        "required_service": request.required_service,
        "status": request.status,
        "matches": [
            {
                "hospital_id": hospital.id,
                "hospital_name": hospital.name,
                "address": hospital.address,
                "distance_km": distance,
                "matched_services": matched_services,
            }
            for hospital, distance, matched_services in matches
        ],
        "disclaimer": (
            "Coordination aid only. Never delay emergency services. "
            "Hospital availability must be confirmed directly."
        ),
        "created_at": request.created_at,
    }


@router.get("/requests/{request_id}", response_model=EmergencyRequestResponse)
def get_emergency_request(
    request_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict:
    request = db.get(EmergencyRequest, request_id)
    if request is None:
        raise HTTPException(status_code=404, detail="Emergency request not found")
    if (
        current_user.role == UserRole.DOCTOR
        and current_user.doctor_profile is not None
        and request.doctor_id == current_user.doctor_profile.id
    ):
        pass
    elif current_user.role == UserRole.ADMIN:
        pass
    else:
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    matches = [
        {
            "hospital_id": notification.hospital.id,
            "hospital_name": notification.hospital.name,
            "address": notification.hospital.address,
            "distance_km": notification.distance_km,
            "matched_services": [
                service.service_name
                for service in notification.hospital.services
                if request.required_service.casefold()
                in service.service_name.casefold()
            ],
        }
        for notification in request.notifications
    ]
    matches.sort(key=lambda match: match["distance_km"])
    return {
        "id": request.id,
        "doctor_id": request.doctor_id,
        "patient_identifier": request.patient_identifier,
        "emergency_information": request.emergency_information,
        "required_service": request.required_service,
        "status": request.status,
        "matches": matches,
        "disclaimer": (
            "Coordination aid only. Never delay emergency services. "
            "Hospital availability must be confirmed directly."
        ),
        "created_at": request.created_at,
    }


@router.patch("/notifications/{notification_id}/response")
def record_hospital_response(
    notification_id: UUID,
    payload: HospitalResponseUpdate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    notification = db.get(HospitalNotification, notification_id)
    if notification is None:
        raise HTTPException(status_code=404, detail="Hospital notification not found")
    notification.response_status = payload.response_status
    notification.response_note = payload.response_note
    notification.responded_at = datetime.now(timezone.utc)
    if payload.response_status == "accepted":
        notification.request.status = EmergencyStatus.ACCEPTED
    elif payload.response_status in {"declined", "no_capacity_confirmed"}:
        notification.request.status = EmergencyStatus.DECLINED
    db.commit()
    db.refresh(notification)
    return {
        "id": notification.id,
        "request_id": notification.emergency_request_id,
        "hospital_id": notification.hospital_id,
        "response_status": notification.response_status,
        "response_note": notification.response_note,
        "responded_at": notification.responded_at,
    }
