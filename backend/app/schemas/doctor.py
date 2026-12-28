from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    description: str | None = Field(default=None, max_length=2000)
    is_active: bool = True


class DepartmentResponse(BaseModel):
    id: UUID
    name: str
    description: str | None
    is_active: bool

    model_config = {"from_attributes": True}


class DoctorCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=255)
    password: str = Field(min_length=12, max_length=128)
    department_id: UUID | None = None
    specialization: str = Field(min_length=2, max_length=255)
    qualification: str = Field(min_length=2, max_length=255)
    experience_years: int = Field(default=0, ge=0, le=70)
    consultation_fee: Decimal = Field(default=Decimal("0.00"), ge=0)
    phone_number: str | None = Field(default=None, max_length=32)
    bio: str | None = Field(default=None, max_length=4000)


class DoctorUpdate(BaseModel):
    department_id: UUID | None = None
    specialization: str | None = Field(default=None, min_length=2, max_length=255)
    qualification: str | None = Field(default=None, min_length=2, max_length=255)
    experience_years: int | None = Field(default=None, ge=0, le=70)
    consultation_fee: Decimal | None = Field(default=None, ge=0)
    phone_number: str | None = Field(default=None, max_length=32)
    bio: str | None = Field(default=None, max_length=4000)
    is_available: bool | None = None


class DoctorResponse(BaseModel):
    id: UUID
    user_id: UUID
    full_name: str
    email: EmailStr
    is_active: bool
    department: DepartmentResponse | None
    specialization: str
    qualification: str
    experience_years: int
    consultation_fee: Decimal
    phone_number: str | None
    bio: str | None
    is_available: bool
