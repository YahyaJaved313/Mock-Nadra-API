"""Citizen, Address, and FamilyRelation models."""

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


class GenderEnum(str, enum.Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"
    OTHER = "OTHER"


class MaritalStatusEnum(str, enum.Enum):
    SINGLE = "SINGLE"
    MARRIED = "MARRIED"
    DIVORCED = "DIVORCED"
    WIDOWED = "WIDOWED"


class AddressTypeEnum(str, enum.Enum):
    PERMANENT = "PERMANENT"
    CURRENT = "CURRENT"


class RelationTypeEnum(str, enum.Enum):
    FATHER = "FATHER"
    MOTHER = "MOTHER"
    SPOUSE = "SPOUSE"
    SON = "SON"
    DAUGHTER = "DAUGHTER"
    SIBLING = "SIBLING"


class Citizen(Base):
    __tablename__ = "citizens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    cnic: Mapped[str] = mapped_column(String(15), unique=True, nullable=False, index=True)
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    father_name: Mapped[str] = mapped_column(String(200), nullable=True)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[GenderEnum] = mapped_column(Enum(GenderEnum), nullable=False)
    marital_status: Mapped[MaritalStatusEnum] = mapped_column(
        Enum(MaritalStatusEnum), nullable=False, default=MaritalStatusEnum.SINGLE
    )
    religion: Mapped[str] = mapped_column(String(50), nullable=True)
    nationality: Mapped[str] = mapped_column(String(50), nullable=False, default="Pakistani")
    is_alive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    addresses: Mapped[list["Address"]] = relationship(
        "Address", back_populates="citizen", lazy="selectin"
    )
    family_relations: Mapped[list["FamilyRelation"]] = relationship(
        "FamilyRelation",
        back_populates="citizen",
        foreign_keys="FamilyRelation.citizen_id",
        lazy="selectin",
    )
    death_record: Mapped["DeathRecord"] = relationship(  # type: ignore[name-defined]
        "DeathRecord", back_populates="citizen", uselist=False, lazy="selectin"
    )
    passports: Mapped[list["Passport"]] = relationship(  # type: ignore[name-defined]
        "Passport", back_populates="citizen", lazy="selectin"
    )
    voter_registration: Mapped["VoterRegistration"] = relationship(  # type: ignore[name-defined]
        "VoterRegistration", back_populates="citizen", uselist=False, lazy="selectin"
    )

    __table_args__ = (
        Index("ix_citizens_cnic", "cnic"),
        Index("ix_citizens_name", "first_name", "last_name"),
    )


class Address(Base):
    __tablename__ = "addresses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    citizen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("citizens.id", ondelete="CASCADE"), nullable=False
    )
    address_type: Mapped[AddressTypeEnum] = mapped_column(
        Enum(AddressTypeEnum), nullable=False
    )
    street: Mapped[str] = mapped_column(String(300), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=False)
    province: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(10), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    from_date: Mapped[date] = mapped_column(Date, nullable=False)
    to_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    citizen: Mapped["Citizen"] = relationship("Citizen", back_populates="addresses")


class FamilyRelation(Base):
    __tablename__ = "family_relations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    citizen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("citizens.id", ondelete="CASCADE"), nullable=False
    )
    related_citizen_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("citizens.id", ondelete="CASCADE"), nullable=False
    )
    relation_type: Mapped[RelationTypeEnum] = mapped_column(
        Enum(RelationTypeEnum), nullable=False
    )

    citizen: Mapped["Citizen"] = relationship(
        "Citizen",
        back_populates="family_relations",
        foreign_keys=[citizen_id],
    )
    related_citizen: Mapped["Citizen"] = relationship(
        "Citizen",
        foreign_keys=[related_citizen_id],
        lazy="selectin",
    )

    __table_args__ = (
        Index("ix_family_citizen", "citizen_id"),
        Index("ix_family_related", "related_citizen_id"),
    )
