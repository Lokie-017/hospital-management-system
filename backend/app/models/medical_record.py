from uuid import UUID

from sqlalchemy import ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.mixins import TimestampMixin, UUIDMixin


class MedicalRecord(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "medical_records"

    patient_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    doctor_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("doctors.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    appointment_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("appointments.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    symptoms: Mapped[str] = mapped_column(Text, nullable=False)
    clinical_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    treatment_details: Mapped[str | None] = mapped_column(Text, nullable=True)

    diagnosis: Mapped["Diagnosis | None"] = relationship(
        back_populates="medical_record",
        cascade="all, delete-orphan",
        uselist=False,
    )
    audits: Mapped[list["MedicalRecordAudit"]] = relationship(
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )
    prescriptions: Mapped[list["Prescription"]] = relationship(
        back_populates="medical_record",
        cascade="all, delete-orphan",
    )


class Diagnosis(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "diagnoses"

    medical_record_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("medical_records.id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    diagnosis: Mapped[str] = mapped_column(Text, nullable=False)

    medical_record: Mapped["MedicalRecord"] = relationship(back_populates="diagnosis")


class MedicalRecordAudit(UUIDMixin, TimestampMixin, Base):
    __tablename__ = "medical_record_audits"

    medical_record_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("medical_records.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    doctor_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("doctors.id", ondelete="CASCADE"),
        nullable=False,
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    new_value: Mapped[str] = mapped_column(Text, nullable=False)

    medical_record: Mapped["MedicalRecord"] = relationship(back_populates="audits")
