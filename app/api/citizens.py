"""Citizen endpoints: CNIC verify, profile, family, addresses."""

import json

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.limiter import limiter
from app.core.redis import get_cached, set_cached
from app.core.validators import validate_cnic
from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import RoleEnum, User
from app.schemas.citizen import (
    AddressBasicResponse,
    AddressResponse,
    CitizenAdminResponse,
    CitizenBasicResponse,
    CitizenFullResponse,
    CitizenVerifyResponse,
    FamilyBasicResponse,
    FamilyMemberResponse,
    mask_cnic,
    mask_dob,
    mask_name,
)
from app.services.citizen_service import (
    get_citizen_addresses,
    get_citizen_by_cnic,
    get_citizen_family,
    find_duplicates,
)

router = APIRouter(prefix="/api/v1/citizens", tags=["Citizens"])


def _get_rate_limit(user: User) -> str:
    """Get rate limit string based on user role."""
    limits = {
        RoleEnum.BASIC: settings.RATE_LIMIT_BASIC,
        RoleEnum.PARTNER: settings.RATE_LIMIT_PARTNER,
        RoleEnum.ADMIN: settings.RATE_LIMIT_ADMIN,
    }
    return limits.get(user.role, settings.RATE_LIMIT_BASIC)


@router.get("/verify/{cnic}")
@limiter.limit(settings.RATE_LIMIT_BASIC)
async def verify_cnic(
    request: Request,
    cnic: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Verify if a CNIC exists in the system."""
    validate_cnic(cnic)

    # Check cache
    cached = await get_cached(f"verify:{cnic}")
    if cached:
        return cached

    citizen = await get_citizen_by_cnic(db, cnic)
    response = CitizenVerifyResponse(
        cnic=cnic,
        exists=citizen is not None,
        is_alive=citizen.is_alive if citizen else None,
    )
    result = response.model_dump()
    await set_cached(f"verify:{cnic}", result, ttl=120)
    return result


@router.get("/{cnic}")
@limiter.limit(settings.RATE_LIMIT_BASIC)
async def get_citizen_profile(
    request: Request,
    cnic: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get citizen profile. Data detail depends on user role."""
    validate_cnic(cnic)

    # Check cache
    cache_key = f"citizen:{cnic}:{current_user.role.value}"
    cached = await get_cached(cache_key)
    if cached:
        return cached

    citizen = await get_citizen_by_cnic(db, cnic)
    if not citizen:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Citizen with CNIC {cnic} not found",
        )

    if current_user.role == RoleEnum.ADMIN:
        result = CitizenAdminResponse.model_validate(citizen).model_dump()
    elif current_user.role == RoleEnum.PARTNER:
        result = CitizenFullResponse.model_validate(citizen).model_dump()
    else:
        # BASIC: masked data
        result = CitizenBasicResponse(
            cnic=mask_cnic(citizen.cnic),
            first_name=mask_name(citizen.first_name),
            last_name=mask_name(citizen.last_name),
            gender=citizen.gender.value,
            is_alive=citizen.is_alive,
            date_of_birth=mask_dob(citizen.date_of_birth),
        ).model_dump()

    await set_cached(cache_key, result, ttl=300)
    return result


@router.get("/{cnic}/family")
@limiter.limit(settings.RATE_LIMIT_BASIC)
async def get_family(
    request: Request,
    cnic: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get family tree / dependents for a citizen."""
    validate_cnic(cnic)

    citizen = await get_citizen_by_cnic(db, cnic)
    if not citizen:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Citizen with CNIC {cnic} not found",
        )

    relations = await get_citizen_family(db, cnic)

    if current_user.role == RoleEnum.BASIC:
        return FamilyBasicResponse(total_relations=len(relations)).model_dump()

    result = []
    for rel in relations:
        related = rel.related_citizen
        result.append(
            FamilyMemberResponse(
                relation_type=rel.relation_type.value,
                related_cnic=related.cnic if current_user.role == RoleEnum.ADMIN else mask_cnic(related.cnic) if current_user.role == RoleEnum.BASIC else related.cnic,
                related_name=f"{related.first_name} {related.last_name}",
            ).model_dump()
        )

    return {"cnic": cnic, "family_members": result, "total": len(result)}


@router.get("/{cnic}/addresses")
@limiter.limit(settings.RATE_LIMIT_BASIC)
async def get_addresses(
    request: Request,
    cnic: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get address history for a citizen."""
    validate_cnic(cnic)

    citizen = await get_citizen_by_cnic(db, cnic)
    if not citizen:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Citizen with CNIC {cnic} not found",
        )

    addresses = await get_citizen_addresses(db, cnic)

    if current_user.role == RoleEnum.BASIC:
        result = [
            AddressBasicResponse.model_validate(addr).model_dump()
            for addr in addresses
        ]
    else:
        result = [
            AddressResponse.model_validate(addr).model_dump()
            for addr in addresses
        ]

    return {"cnic": cnic, "addresses": result, "total": len(result)}
