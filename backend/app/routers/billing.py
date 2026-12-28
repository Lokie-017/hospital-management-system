from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.authentication import get_current_user
from app.dependencies.permissions import require_roles
from app.models.billing import Bill, BillStatus, Payment
from app.models.patient import Patient
from app.models.user import User, UserRole
from app.schemas.operational import BillCreate, BillResponse, PaymentCreate, PaymentResponse


router = APIRouter(prefix="/billing", tags=["billing"])


@router.post("/bills", response_model=BillResponse, status_code=201)
def create_bill(
    payload: BillCreate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Bill:
    if db.get(Patient, payload.patient_id) is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    consultation = Decimal(payload.consultation_charges).quantize(Decimal("0.01"))
    additional = Decimal(payload.additional_service_charges).quantize(Decimal("0.01"))
    bill = Bill(
        patient_id=payload.patient_id,
        appointment_id=payload.appointment_id,
        consultation_charges=consultation,
        additional_service_charges=additional,
        total_amount=consultation + additional,
        status=BillStatus.PENDING,
    )
    db.add(bill)
    db.commit()
    db.refresh(bill)
    return bill


@router.get("/bills", response_model=list[BillResponse])
def list_bills(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[Bill]:
    statement = select(Bill)
    if current_user.role == UserRole.PATIENT:
        if current_user.patient_profile is None:
            raise HTTPException(status_code=404, detail="Patient profile not found")
        statement = statement.where(Bill.patient_id == current_user.patient_profile.id)
    elif current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Billing access is restricted")
    bills = db.scalars(statement.order_by(Bill.created_at.desc())).all()
    return list(bills)


@router.post("/bills/{bill_id}/payments", response_model=PaymentResponse, status_code=201)
def add_payment(
    bill_id: UUID,
    payload: PaymentCreate,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> Payment:
    bill = db.get(Bill, bill_id)
    if bill is None:
        raise HTTPException(status_code=404, detail="Bill not found")
    if bill.status in {BillStatus.CANCELLED, BillStatus.REFUNDED}:
        raise HTTPException(status_code=409, detail="Payments are not accepted for this bill")

    amount = Decimal(payload.amount).quantize(Decimal("0.01"))
    total_paid = sum(
        (Decimal(payment.amount) for payment in bill.payments),
        start=Decimal("0.00"),
    )
    if total_paid + amount > Decimal(bill.total_amount):
        raise HTTPException(status_code=422, detail="Payment exceeds outstanding bill amount")

    payment = Payment(
        bill_id=bill.id,
        amount=amount,
        method=payload.method.strip(),
        reference=payload.reference,
    )
    bill.payments.append(payment)
    db.flush()
    total_paid += amount
    if total_paid == Decimal(bill.total_amount):
        bill.status = BillStatus.PAID
    else:
        bill.status = BillStatus.PARTIALLY_PAID
    db.commit()
    db.refresh(payment)
    return payment
