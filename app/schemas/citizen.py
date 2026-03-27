"""Citizen Pydantic schemas with role-based data masking."""

from datetime import date, datetime

from pydantic import BaseModel, Field, field_validator

from app.core.validators import CNIC_PATTERN


class CNICParam(BaseModel):
    """Validates CNIC format from path parameter."""
    cnic: str

    @field_validator("cnic")
    @classmethod
    def validate_cnic_format(cls, v: str) -> str:
        if not CNIC_PATTERN.match(v):
            raise ValueError(
                f"Invalid CNIC format: '{v}'. Expected: XXXXX-XXXXXXX-X"
            )
        return v


# ── Address Schemas ──────────────────────────────────────────────
class AddressResponse(BaseModel):
    address_type: str
    street: str
    city: str
    district: str
    province: str
    postal_code: str | None = None
    is_active: bool
    from_date: date
    to_date: date | None = None

    model_config = {"from_attributes": True}


class AddressBasicResponse(BaseModel):
    """BASIC role: city only."""
    address_type: str
    city: str
    province: str

    model_config = {"from_attributes": True}


# ── Family Schemas ───────────────────────────────────────────────
class FamilyMemberResponse(BaseModel):
    relation_type: str
    related_cnic: str
    related_name: str

    model_config = {"from_attributes": True}


class FamilyBasicResponse(BaseModel):
    """BASIC role: count only."""
    total_relations: int


# ── Citizen Schemas ──────────────────────────────────────────────
class CitizenVerifyResponse(BaseModel):
    """CNIC verification result."""
    cnic: str
    exists: bool
    is_alive: bool | None = None


class CitizenBasicResponse(BaseModel):
    """BASIC role: masked data."""
    cnic: str  # masked
    first_name: str  # masked
    last_name: str  # masked
    gender: str
    is_alive: bool
    date_of_birth: str  # year only

    model_config = {"from_attributes": True}


class CitizenFullResponse(BaseModel):
    """PARTNER role: full data."""
    cnic: str
    first_name: str
    last_name: str
    father_name: str | None = None
    date_of_birth: date
    gender: str
    marital_status: str
    religion: str | None = None
    nationality: str
    is_alive: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class CitizenAdminResponse(CitizenFullResponse):
    """ADMIN role: full data + internal ID."""
    id: int


# ── Masking Helpers ──────────────────────────────────────────────
def mask_cnic(cnic: str) -> str:
    """Mask CNIC: 35202-1234567-1 → 352**-*******-*"""
    if len(cnic) == 15:
        return cnic[:3] + "**-*******-*"
    return "***************"


def mask_name(name: str) -> str:
    """Mask name: Muhammad → M***"""
    if name:
        return name[0] + "***"
    return "***"


def mask_dob(dob: date) -> str:
    """Mask DOB: return year only."""
    return str(dob.year)
