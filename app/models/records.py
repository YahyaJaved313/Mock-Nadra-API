"""DeathRecord, Passport, and VoterRegistration models."""

import enum
from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class PassportStatusEnum(str, enum.Enum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class DeathRecord(Base):
    __tablename__ = "death_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    citizen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("citizens.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    date_of_death: Mapped[date] = mapped_column(Date, nullable=False)
    cause: Mapped[str] = mapped_column(String(300), nullable=True)
    place_of_death: Mapped[str] = mapped_column(String(200), nullable=True)
    certificate_number: Mapped[str] = mapped_column(
        String(20), unique=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    citizen = relationship("Citizen", back_populates="death_record")

    __table_args__ = (Index("ix_death_citizen", "citizen_id"),)


class Passport(Base):
    __tablename__ = "passports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    citizen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("citizens.id", ondelete="CASCADE"), nullable=False
    )
    passport_number: Mapped[str] = mapped_column(
        String(20), unique=True, nullable=False
    )
    issue_date: Mapped[date] = mapped_column(Date, nullable=False)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[PassportStatusEnum] = mapped_column(
        Enum(PassportStatusEnum), nullable=False, default=PassportStatusEnum.ACTIVE
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    citizen = relationship("Citizen", back_populates="passports")

    __table_args__ = (Index("ix_passport_citizen", "citizen_id"),)


class VoterRegistration(Base):
    __tablename__ = "voter_registrations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    citizen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("citizens.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    constituency: Mapped[str] = mapped_column(String(100), nullable=False)
    registration_date: Mapped[date] = mapped_column(Date, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    citizen = relationship("Citizen", back_populates="voter_registration")

    __table_args__ = (Index("ix_voter_citizen", "citizen_id"),)
