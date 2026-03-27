"""Record service: DB queries for death, passport, voter records."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.citizen import Citizen
from app.models.records import DeathRecord, Passport, VoterRegistration


async def get_death_record(db: AsyncSession, cnic: str) -> DeathRecord | None:
    """Fetch death record for a citizen by CNIC."""
    result = await db.execute(
        select(DeathRecord)
        .join(Citizen, DeathRecord.citizen_id == Citizen.id)
        .where(Citizen.cnic == cnic)
    )
    return result.scalar_one_or_none()


async def get_passports(db: AsyncSession, cnic: str) -> list[Passport]:
    """Fetch all passports for a citizen by CNIC."""
    result = await db.execute(
        select(Passport)
        .join(Citizen, Passport.citizen_id == Citizen.id)
        .where(Citizen.cnic == cnic)
        .order_by(Passport.issue_date.desc())
    )
    return list(result.scalars().all())


async def get_voter_registration(db: AsyncSession, cnic: str) -> VoterRegistration | None:
    """Fetch voter registration for a citizen by CNIC."""
    result = await db.execute(
        select(VoterRegistration)
        .join(Citizen, VoterRegistration.citizen_id == Citizen.id)
        .where(Citizen.cnic == cnic)
    )
    return result.scalar_one_or_none()
