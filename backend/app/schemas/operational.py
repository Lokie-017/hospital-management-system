from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.billing import BillStatus
from app.models.inventory import InventoryTransactionType


class BillCreate(BaseModel):
    patient_id: UUID
    appointment_id: UUID | None = None
    consultation_charges: Decimal = Field(default=Decimal("0.00"), ge=0)
    additional_service_charges: Decimal = Field(default=Decimal("0.00"), ge=0)


class BillResponse(BaseModel):
    id: UUID
    patient_id: UUID
    appointment_id: UUID | None
    consultation_charges: Decimal
    additional_service_charges: Decimal
    total_amount: Decimal
    status: BillStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class PaymentCreate(BaseModel):
    amount: Decimal = Field(gt=0)
    method: str = Field(min_length=1, max_length=64)
    reference: str | None = Field(default=None, max_length=255)


class PaymentResponse(BaseModel):
    id: UUID
    bill_id: UUID
    amount: Decimal
    method: str
    reference: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class InventoryCreate(BaseModel):
    item_name: str = Field(min_length=1, max_length=255)
    category: str = Field(min_length=1, max_length=255)
    quantity: int = Field(default=0, ge=0)
    unit: str = Field(min_length=1, max_length=32)
    supplier: str | None = Field(default=None, max_length=255)
    expiry_date: date | None = None
    minimum_stock_level: int = Field(default=0, ge=0)


class InventoryUpdate(BaseModel):
    item_name: str | None = Field(default=None, min_length=1, max_length=255)
    category: str | None = Field(default=None, min_length=1, max_length=255)
    unit: str | None = Field(default=None, min_length=1, max_length=32)
    supplier: str | None = Field(default=None, max_length=255)
    expiry_date: date | None = None
    minimum_stock_level: int | None = Field(default=None, ge=0)


class InventoryResponse(BaseModel):
    id: UUID
    item_name: str
    category: str
    quantity: int
    unit: str
    supplier: str | None
    expiry_date: date | None
    minimum_stock_level: int

    model_config = {"from_attributes": True}


class InventoryMovement(BaseModel):
    quantity_change: int = Field()
    transaction_type: InventoryTransactionType
    note: str | None = Field(default=None, max_length=1000)
