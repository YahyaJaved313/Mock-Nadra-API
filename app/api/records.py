"""Record endpoints: death, passport, voter registration, duplicates."""

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.limiter import limiter
from app.core.validators import validate_cnic
from app.database import get_db
from app.dependencies import get_current_user, require_role
from app.models.user import RoleEnum, User
from app.schemas.records import (
    DeathRecordAdminResponse,
    DeathRecordBasicResponse,
    DeathRecordResponse,
    DuplicateResponse,
    PassportAdminResponse,
    PassportBasicResponse,
    PassportResponse,
    VoterRegistrationAdminResponse,
    VoterRegistrationBasicResponse,
    VoterRegistrationResponse,
)
from app.services.citizen_service import find_duplicates, get_citizen_by_cnic
from app.services.record_service import (
    get_death_record,
    get_passports,
    get_voter_registration,
)

router = APIRouter(prefix="/api/v1/records", tags=["Records"])


@router.get("/{cnic}/death")
@limiter.limit(settings.RATE_LIMIT_BASIC)
async def death_record_lookup(
    request: Request,
    cnic: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Look up death record for a citizen."""
    validate_cnic(cnic)

    record = await get_death_record(db, cnic)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No death record found for CNIC {cnic}",
        )

    if current_user.role == RoleEnum.ADMIN:
        return DeathRecordAdminResponse.model_validate(record).model_dump()
    elif current_user.role == RoleEnum.PARTNER:
        return DeathRecordResponse.model_validate(record).model_dump()
    else:
        return DeathRecordBasicResponse.model_validate(record).model_dump()


@router.get("/{cnic}/passport")
@limiter.limit(settings.RATE_LIMIT_BASIC)
async def passport_lookup(
    request: Request,
    cnic: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Look up passport info for a citizen."""
    validate_cnic(cnic)

    passports = await get_passports(db, cnic)
    if not passports:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No passport records found for CNIC {cnic}",
        )

    if current_user.role == RoleEnum.ADMIN:
        return [PassportAdminResponse.model_validate(p).model_dump() for p in passports]
    elif current_user.role == RoleEnum.PARTNER:
        return [PassportResponse.model_validate(p).model_dump() for p in passports]
    else:
        return [PassportBasicResponse.model_validate(p).model_dump() for p in passports]


@router.get("/{cnic}/voter")
@limiter.limit(settings.RATE_LIMIT_BASIC)
async def voter_registration_check(
    request: Request,
    cnic: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Check voter registration for a citizen."""
    validate_cnic(cnic)

    registration = await get_voter_registration(db, cnic)
    if not registration:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No voter registration found for CNIC {cnic}",
        )

    if current_user.role == RoleEnum.ADMIN:
        return VoterRegistrationAdminResponse.model_validate(registration).model_dump()
    elif current_user.role == RoleEnum.PARTNER:
        return VoterRegistrationResponse.model_validate(registration).model_dump()
    else:
        return VoterRegistrationBasicResponse.model_validate(registration).model_dump()


@router.get("/{cnic}/duplicates")
@limiter.limit(settings.RATE_LIMIT_PARTNER)
async def duplicate_detection(
    request: Request,
    cnic: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_role(RoleEnum.PARTNER)),
):
    """Detect potential duplicate / alias records. Requires PARTNER role or above."""
    validate_cnic(cnic)

    duplicates = await find_duplicates(db, cnic)
    if not duplicates:
        return {"cnic": cnic, "duplicates": [], "total": 0}

    return {
        "cnic": cnic,
        "duplicates": [DuplicateResponse(**d).model_dump() for d in duplicates],
        "total": len(duplicates),
    }
