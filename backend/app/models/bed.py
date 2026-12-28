import enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import TimestampMixin, UUIDMixin


class BedStatus(str, enum.Enum):
    AVAILABLE = "available"
    OCCUPIED = "occupied"
    MAINTENANCE = "maintenance"
    RESERVED = "reserved"


class AdmissionStatus(str, enum.Enum):
    ACTIVE = "active"
    DISCHARGED = "discharged"
    TRANSFERRED = "transferred"


class Bed(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "beds"

    bed_number: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    ward: Mapped[str] = mapped_column(String(255), index=True)
    bed_type: Mapped[str] = mapped_column(String(255))
    department_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("departments.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    status: Mapped[BedStatus] = mapped_column(
        Enum(BedStatus, name="bed_status", validate_strings=True),
        default=BedStatus.AVAILABLE,
        nullable=False,
    )

    department: Mapped["Department | None"] = relationship(back_populates="beds")
    admissions: Mapped[list["Admission"]] = relationship(
        back_populates="bed",
        cascade="all, delete-orphan",
    )


class Admission(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "admissions"

    patient_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    bed_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("beds.id", ondelete="RESTRICT"),
        index=True,
        nullable=False,
    )
    admitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    discharged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    discharge_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[AdmissionStatus] = mapped_column(
        Enum(AdmissionStatus, name="admission_status", validate_strings=True),
        default=AdmissionStatus.ACTIVE,
        nullable=False,
    )

    patient: Mapped["Patient"] = relationship(back_populates="admissions")
    bed: Mapped["Bed"] = relationship(back_populates="admissions")
