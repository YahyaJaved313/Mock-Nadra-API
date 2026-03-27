"""Schemas for death records, passports, voter registration, and duplicates."""

from datetime import date, datetime

from pydantic import BaseModel


# ── Death Record ─────────────────────────────────────────────────
class DeathRecordResponse(BaseModel):
    date_of_death: date
    cause: str | None = None
    place_of_death: str | None = None
    certificate_number: str

    model_config = {"from_attributes": True}


class DeathRecordBasicResponse(BaseModel):
    """BASIC: limited info."""
    date_of_death: date
    certificate_number: str

    model_config = {"from_attributes": True}


class DeathRecordAdminResponse(DeathRecordResponse):
    id: int
    citizen_id: int


# ── Passport ─────────────────────────────────────────────────────
class PassportResponse(BaseModel):
    passport_number: str
    issue_date: date
    expiry_date: date
    status: str

    model_config = {"from_attributes": True}


class PassportBasicResponse(BaseModel):
    """BASIC: status only."""
    status: str
    expiry_date: date

    model_config = {"from_attributes": True}


class PassportAdminResponse(PassportResponse):
    id: int
    citizen_id: int


# ── Voter Registration ──────────────────────────────────────────
class VoterRegistrationResponse(BaseModel):
    constituency: str
    registration_date: date
    is_active: bool

    model_config = {"from_attributes": True}


class VoterRegistrationBasicResponse(BaseModel):
    """BASIC: active status only."""
    is_active: bool

    model_config = {"from_attributes": True}


class VoterRegistrationAdminResponse(VoterRegistrationResponse):
    id: int
    citizen_id: int


# ── Duplicates / Aliases ────────────────────────────────────────
class DuplicateResponse(BaseModel):
    cnic: str
    first_name: str
    last_name: str
    father_name: str | None = None
    date_of_birth: date
    similarity_score: float

    model_config = {"from_attributes": True}
