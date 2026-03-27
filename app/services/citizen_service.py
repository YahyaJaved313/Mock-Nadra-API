"""Citizen service: DB queries for citizen data."""

from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.citizen import Citizen, Address, FamilyRelation


async def get_citizen_by_cnic(db: AsyncSession, cnic: str) -> Citizen | None:
    """Fetch a citizen by CNIC with all relationships loaded."""
    result = await db.execute(
        select(Citizen)
        .where(Citizen.cnic == cnic)
        .options(
            selectinload(Citizen.addresses),
            selectinload(Citizen.family_relations).selectinload(
                FamilyRelation.related_citizen
            ),
            selectinload(Citizen.death_record),
            selectinload(Citizen.passports),
            selectinload(Citizen.voter_registration),
        )
    )
    return result.scalar_one_or_none()


async def get_citizen_addresses(db: AsyncSession, cnic: str) -> list[Address]:
    """Fetch all addresses for a citizen by CNIC."""
    result = await db.execute(
        select(Address)
        .join(Citizen, Address.citizen_id == Citizen.id)
        .where(Citizen.cnic == cnic)
        .order_by(Address.from_date.desc())
    )
    return list(result.scalars().all())


async def get_citizen_family(db: AsyncSession, cnic: str) -> list[FamilyRelation]:
    """Fetch family relations for a citizen by CNIC."""
    result = await db.execute(
        select(FamilyRelation)
        .join(Citizen, FamilyRelation.citizen_id == Citizen.id)
        .where(Citizen.cnic == cnic)
        .options(selectinload(FamilyRelation.related_citizen))
    )
    return list(result.scalars().all())


async def find_duplicates(db: AsyncSession, cnic: str) -> list[dict]:
    """Find potential duplicate/alias citizens by name similarity."""
    # First get the target citizen
    result = await db.execute(select(Citizen).where(Citizen.cnic == cnic))
    citizen = result.scalar_one_or_none()
    if not citizen:
        return []

    # Find citizens with similar names (same first+last or same father name + DOB)
    result = await db.execute(
        select(Citizen).where(
            and_(
                Citizen.cnic != cnic,
                or_(
                    and_(
                        Citizen.first_name == citizen.first_name,
                        Citizen.last_name == citizen.last_name,
                        Citizen.date_of_birth == citizen.date_of_birth,
                    ),
                    and_(
                        Citizen.father_name == citizen.father_name,
                        Citizen.first_name == citizen.first_name,
                        Citizen.father_name.isnot(None),
                    ),
                ),
            )
        ).limit(20)
    )
    duplicates = []
    for dup in result.scalars().all():
        score = 0.0
        if dup.first_name == citizen.first_name:
            score += 0.3
        if dup.last_name == citizen.last_name:
            score += 0.3
        if dup.date_of_birth == citizen.date_of_birth:
            score += 0.2
        if dup.father_name and dup.father_name == citizen.father_name:
            score += 0.2
        duplicates.append({
            "cnic": dup.cnic,
            "first_name": dup.first_name,
            "last_name": dup.last_name,
            "father_name": dup.father_name,
            "date_of_birth": dup.date_of_birth,
            "similarity_score": round(score, 2),
        })

    duplicates.sort(key=lambda x: x["similarity_score"], reverse=True)
    return duplicates
