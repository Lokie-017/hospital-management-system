import enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Enum, ForeignKey, Float, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import TimestampMixin, UUIDMixin


class EmergencyStatus(str, enum.Enum):
    OPEN = "open"
    NOTIFIED = "notified"
    ACCEPTED = "accepted"
    DECLINED = "declined"
    CLOSED = "closed"


class Hospital(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "hospitals"

    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    address: Mapped[str] = mapped_column(Text)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True, nullable=False)

    services: Mapped[list["HospitalService"]] = relationship(
        back_populates="hospital",
        cascade="all, delete-orphan",
    )
    notifications: Mapped[list["HospitalNotification"]] = relationship(
        back_populates="hospital",
        cascade="all, delete-orphan",
    )


class HospitalService(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "hospital_services"

    hospital_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("hospitals.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    service_name: Mapped[str] = mapped_column(String(255), index=True)

    hospital: Mapped["Hospital"] = relationship(back_populates="services")


class EmergencyRequest(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "emergency_requests"

    doctor_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("doctors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    patient_identifier: Mapped[str] = mapped_column(String(255), nullable=False)
    emergency_information: Mapped[str] = mapped_column(Text, nullable=False)
    required_service: Mapped[str] = mapped_column(String(255), index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[EmergencyStatus] = mapped_column(
        Enum(EmergencyStatus, name="emergency_status", validate_strings=True),
        default=EmergencyStatus.OPEN,
        nullable=False,
    )

    notifications: Mapped[list["HospitalNotification"]] = relationship(
        back_populates="request",
        cascade="all, delete-orphan",
    )


class HospitalNotification(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "hospital_notifications"

    emergency_request_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("emergency_requests.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    hospital_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("hospitals.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    response_status: Mapped[str] = mapped_column(String(64), default="pending")
    responded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    response_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    request: Mapped["EmergencyRequest"] = relationship(back_populates="notifications")
    hospital: Mapped["Hospital"] = relationship(back_populates="notifications")
