"""Seed script: generates 10,000+ fake Pakistani citizens with realistic data."""

import asyncio
import random
import sys
from datetime import date, timedelta

from faker import Faker
from sqlalchemy import text

# Ensure project root is in path
sys.path.insert(0, ".")

from app.config import settings
from app.core.security import hash_password
from app.database import Base, async_session, engine
from app.models.citizen import (
    AddressTypeEnum,
    Citizen,
    Address,
    FamilyRelation,
    GenderEnum,
    MaritalStatusEnum,
    RelationTypeEnum,
)
from app.models.records import (
    DeathRecord,
    Passport,
    PassportStatusEnum,
    VoterRegistration,
)
from app.models.user import RoleEnum, User

fake = Faker()

# ── Pakistani Name Pools ────────────────────────────────────────
MALE_FIRST_NAMES = [
    "Muhammad", "Ahmed", "Ali", "Hassan", "Hussain", "Usman", "Bilal",
    "Imran", "Kamran", "Farhan", "Zain", "Omar", "Saad", "Hamza",
    "Rizwan", "Tariq", "Shahid", "Khalid", "Naveed", "Asad", "Junaid",
    "Faisal", "Adnan", "Waqar", "Sohail", "Irfan", "Aamir", "Yasir",
    "Nasir", "Salman", "Kashif", "Shoaib", "Arsalan", "Nadeem", "Danish",
    "Rahim", "Faraz", "Atif", "Babar", "Majid", "Wahab", "Qadir",
    "Raza", "Safdar", "Tanveer", "Zahid", "Moeen", "Saeed", "Akbar",
]

FEMALE_FIRST_NAMES = [
    "Fatima", "Ayesha", "Khadija", "Maryam", "Zainab", "Sana", "Hira",
    "Amina", "Nadia", "Saira", "Bushra", "Rabia", "Iqra", "Mehwish",
    "Sidra", "Maham", "Alina", "Nimra", "Arooj", "Farah", "Samina",
    "Rubina", "Nargis", "Shabana", "Nasreen", "Tahira", "Zubaida",
    "Asma", "Uzma", "Parveen", "Shazia", "Farzana", "Naila", "Lubna",
    "Riffat", "Sajida", "Kiran", "Amber", "Sadia", "Humaira",
]

LAST_NAMES = [
    "Khan", "Ahmed", "Ali", "Hussain", "Shah", "Malik", "Butt",
    "Chaudhry", "Rana", "Sheikh", "Siddiqui", "Qureshi", "Hashmi",
    "Javed", "Akhtar", "Mirza", "Bhatti", "Gill", "Aslam", "Iqbal",
    "Raza", "Noor", "Mughal", "Abbasi", "Baig", "Durrani", "Khattak",
    "Yousafzai", "Afridi", "Shinwari", "Baloch", "Marri", "Mengal",
    "Leghari", "Soomro", "Shaikh", "Memon", "Brohi", "Rajput", "Gujjar",
]

CITIES = [
    ("Karachi", "Karachi", "Sindh"),
    ("Lahore", "Lahore", "Punjab"),
    ("Islamabad", "Islamabad", "Islamabad Capital Territory"),
    ("Rawalpindi", "Rawalpindi", "Punjab"),
    ("Faisalabad", "Faisalabad", "Punjab"),
    ("Multan", "Multan", "Punjab"),
    ("Peshawar", "Peshawar", "Khyber Pakhtunkhwa"),
    ("Quetta", "Quetta", "Balochistan"),
    ("Sialkot", "Sialkot", "Punjab"),
    ("Gujranwala", "Gujranwala", "Punjab"),
    ("Hyderabad", "Hyderabad", "Sindh"),
    ("Bahawalpur", "Bahawalpur", "Punjab"),
    ("Sukkur", "Sukkur", "Sindh"),
    ("Mardan", "Mardan", "Khyber Pakhtunkhwa"),
    ("Abbottabad", "Abbottabad", "Khyber Pakhtunkhwa"),
    ("Muzaffarabad", "Muzaffarabad", "Azad Kashmir"),
    ("Gilgit", "Gilgit", "Gilgit-Baltistan"),
    ("Sargodha", "Sargodha", "Punjab"),
    ("Larkana", "Larkana", "Sindh"),
    ("Dera Ismail Khan", "Dera Ismail Khan", "Khyber Pakhtunkhwa"),
]

RELIGIONS = ["Islam", "Christianity", "Hinduism", "Sikhism", "Other"]
RELIGION_WEIGHTS = [96, 1.5, 1.5, 0.5, 0.5]

CONSTITUENCIES = [
    "NA-1 Chitral", "NA-10 Buner", "NA-20 Mardan", "NA-50 Islamabad",
    "NA-100 Faisalabad", "NA-120 Lahore", "NA-150 Multan",
    "NA-200 Karachi", "NA-250 Karachi", "NA-260 Hyderabad",
    "PP-1 Rawalpindi", "PP-50 Lahore", "PP-100 Faisalabad",
    "PS-1 Karachi", "PS-50 Hyderabad", "PK-1 Peshawar", "PB-1 Quetta",
]

DEATH_CAUSES = [
    "Natural causes", "Cardiac arrest", "Road accident",
    "Respiratory failure", "Cancer", "Stroke", "Kidney failure",
    "Liver disease", "Diabetes complications", "Old age",
]

STREETS = [
    "Main Boulevard", "College Road", "GT Road", "Mall Road",
    "Allama Iqbal Road", "Jinnah Avenue", "Shahrah-e-Faisal",
    "University Road", "Cantt Road", "Garden Town", "Model Town",
    "Defence Road", "Gulberg Main Boulevard", "Tariq Road",
    "Burns Garden", "Saddar", "Clifton Road", "Korangi Road",
]


def generate_cnic(region_code: int | None = None) -> str:
    """Generate a realistic CNIC in format XXXXX-XXXXXXX-X."""
    if region_code is None:
        region_code = random.randint(10000, 99999)
    serial = random.randint(1000000, 9999999)
    check = random.randint(0, 9)
    return f"{region_code:05d}-{serial:07d}-{check}"


def generate_passport_number() -> str:
    """Generate a Pakistani passport number."""
    letters = "".join(random.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ", k=2))
    numbers = random.randint(1000000, 9999999)
    return f"{letters}{numbers}"


def generate_certificate_number() -> str:
    """Generate a death certificate number."""
    return f"DC-{random.randint(100000, 999999)}-{random.randint(2010, 2025)}"


async def seed():
    """Main seed function."""
    print("[SEED] Starting seed process...")
    print(f"   Database: {settings.DATABASE_URL.split('@')[-1]}")

    # Truncate all tables (Alembic manages schema creation)
    async with engine.begin() as conn:
        await conn.execute(text(
            "TRUNCATE TABLE audit_logs, refresh_tokens, family_relations, "
            "addresses, death_records, passports, voter_registrations, "
            "citizens, users RESTART IDENTITY CASCADE"
        ))
    print("[OK] Tables truncated")

    async with async_session() as session:
        # ── Create default API users ────────────────────────────
        default_users = [
            User(
                username="admin_user",
                email="admin@nadra-mock.pk",
                hashed_password=hash_password("admin12345"),
                role=RoleEnum.ADMIN,
            ),
            User(
                username="partner_user",
                email="partner@nadra-mock.pk",
                hashed_password=hash_password("partner12345"),
                role=RoleEnum.PARTNER,
            ),
            User(
                username="basic_user",
                email="basic@nadra-mock.pk",
                hashed_password=hash_password("basic12345"),
                role=RoleEnum.BASIC,
            ),
        ]
        session.add_all(default_users)
        await session.flush()
        print("[OK] Default API users created (admin_user / partner_user / basic_user)")

        # ── Generate citizens ───────────────────────────────────
        NUM_CITIZENS = 10000
        BATCH_SIZE = 500
        citizens = []
        used_cnics = set()

        print(f"[...] Generating {NUM_CITIZENS:,} citizens...")

        for i in range(NUM_CITIZENS):
            gender = random.choice([GenderEnum.MALE, GenderEnum.FEMALE])
            first_name = random.choice(
                MALE_FIRST_NAMES if gender == GenderEnum.MALE else FEMALE_FIRST_NAMES
            )
            last_name = random.choice(LAST_NAMES)
            father_first = random.choice(MALE_FIRST_NAMES)
            father_last = last_name  # Typically same last name

            # Generate unique CNIC
            cnic = generate_cnic()
            while cnic in used_cnics:
                cnic = generate_cnic()
            used_cnics.add(cnic)

            # Random DOB between 1940 and 2008
            year = random.randint(1940, 2008)
            month = random.randint(1, 12)
            day = random.randint(1, 28)
            dob = date(year, month, day)

            age = 2026 - year
            is_alive = True
            marital_status = MaritalStatusEnum.SINGLE

            if age > 18:
                marital_status = random.choices(
                    [MaritalStatusEnum.SINGLE, MaritalStatusEnum.MARRIED,
                     MaritalStatusEnum.DIVORCED, MaritalStatusEnum.WIDOWED],
                    weights=[20, 65, 10, 5],
                )[0]

            religion = random.choices(RELIGIONS, weights=RELIGION_WEIGHTS)[0]

            citizen = Citizen(
                cnic=cnic,
                first_name=first_name,
                last_name=last_name,
                father_name=f"{father_first} {father_last}",
                date_of_birth=dob,
                gender=gender,
                marital_status=marital_status,
                religion=religion,
                nationality="Pakistani",
                is_alive=is_alive,
            )
            citizens.append(citizen)

            if len(citizens) % BATCH_SIZE == 0:
                session.add_all(citizens[-BATCH_SIZE:])
                await session.flush()
                print(f"   ... {len(citizens):,} / {NUM_CITIZENS:,} citizens created")

        # Flush remaining
        remaining = len(citizens) % BATCH_SIZE
        if remaining:
            session.add_all(citizens[-remaining:])
            await session.flush()

        print(f"[OK] {len(citizens):,} citizens created")

        # ── Generate addresses ──────────────────────────────────
        print("[...] Generating addresses...")
        address_count = 0
        for batch_start in range(0, len(citizens), BATCH_SIZE):
            batch = citizens[batch_start:batch_start + BATCH_SIZE]
            addresses = []
            for citizen in batch:
                city, district, province = random.choice(CITIES)
                street = f"House {random.randint(1, 999)}, {random.choice(STREETS)}"
                postal_code = f"{random.randint(10000, 99999)}"

                # Permanent address
                addresses.append(Address(
                    citizen_id=citizen.id,
                    address_type=AddressTypeEnum.PERMANENT,
                    street=street,
                    city=city,
                    district=district,
                    province=province,
                    postal_code=postal_code,
                    is_active=True,
                    from_date=citizen.date_of_birth,
                ))

                # 60% have a current (different) address
                if random.random() < 0.6:
                    city2, district2, province2 = random.choice(CITIES)
                    street2 = f"Flat {random.randint(1, 50)}, {random.choice(STREETS)}"
                    postal_code2 = f"{random.randint(10000, 99999)}"
                    move_date = citizen.date_of_birth + timedelta(
                        days=random.randint(6570, 15000)
                    )
                    if move_date > date(2026, 1, 1):
                        move_date = date(2025, 1, 1)

                    addresses.append(Address(
                        citizen_id=citizen.id,
                        address_type=AddressTypeEnum.CURRENT,
                        street=street2,
                        city=city2,
                        district=district2,
                        province=province2,
                        postal_code=postal_code2,
                        is_active=True,
                        from_date=move_date,
                    ))

            session.add_all(addresses)
            await session.flush()
            address_count += len(addresses)

        print(f"[OK] {address_count:,} addresses created")

        # ── Generate death records (~5%) ────────────────────────
        print("[...] Generating death records...")
        deceased_citizens = random.sample(citizens, int(len(citizens) * 0.05))
        death_records = []
        used_certs = set()

        for citizen in deceased_citizens:
            min_death_year = max(citizen.date_of_birth.year + 20, 2000)
            if min_death_year > 2025:
                continue  # too young to have a plausible death record
            citizen.is_alive = False
            death_year = random.randint(min_death_year, 2025)
            death_date = date(death_year, random.randint(1, 12), random.randint(1, 28))
            city, _, _ = random.choice(CITIES)

            cert = generate_certificate_number()
            while cert in used_certs:
                cert = generate_certificate_number()
            used_certs.add(cert)

            death_records.append(DeathRecord(
                citizen_id=citizen.id,
                date_of_death=death_date,
                cause=random.choice(DEATH_CAUSES),
                place_of_death=city,
                certificate_number=cert,
            ))

        session.add_all(death_records)
        await session.flush()
        print(f"[OK] {len(death_records):,} death records created")

        # ── Generate passports (~70%) ───────────────────────────
        print("[...] Generating passports...")
        passport_citizens = random.sample(citizens, int(len(citizens) * 0.70))
        passports = []
        used_passport_nums = set()

        for citizen in passport_citizens:
            pp_num = generate_passport_number()
            while pp_num in used_passport_nums:
                pp_num = generate_passport_number()
            used_passport_nums.add(pp_num)

            issue_year = random.randint(2015, 2024)
            issue_date = date(issue_year, random.randint(1, 12), random.randint(1, 28))
            expiry_date = issue_date.replace(year=issue_date.year + 5)

            if expiry_date < date(2026, 3, 1):
                pp_status = random.choice([PassportStatusEnum.EXPIRED, PassportStatusEnum.ACTIVE])
            else:
                pp_status = PassportStatusEnum.ACTIVE

            passports.append(Passport(
                citizen_id=citizen.id,
                passport_number=pp_num,
                issue_date=issue_date,
                expiry_date=expiry_date,
                status=pp_status,
            ))

        # Batch insert passports
        for batch_start in range(0, len(passports), BATCH_SIZE):
            batch = passports[batch_start:batch_start + BATCH_SIZE]
            session.add_all(batch)
            await session.flush()

        print(f"[OK] {len(passports):,} passports created")

        # ── Generate voter registrations (~80%) ─────────────────
        print("[...] Generating voter registrations...")
        eligible = [c for c in citizens if (2026 - c.date_of_birth.year) >= 18]
        voter_citizens = random.sample(eligible, int(len(eligible) * 0.80))
        voter_regs = []

        for citizen in voter_citizens:
            reg_start = max(citizen.date_of_birth.year + 18, 2010)
            if reg_start > 2025:
                continue
            reg_year = random.randint(reg_start, 2025)
            voter_regs.append(VoterRegistration(
                citizen_id=citizen.id,
                constituency=random.choice(CONSTITUENCIES),
                registration_date=date(reg_year, random.randint(1, 12), random.randint(1, 28)),
                is_active=random.random() > 0.05,
            ))

        for batch_start in range(0, len(voter_regs), BATCH_SIZE):
            batch = voter_regs[batch_start:batch_start + BATCH_SIZE]
            session.add_all(batch)
            await session.flush()

        print(f"[OK] {len(voter_regs):,} voter registrations created")

        # ── Generate family relations ───────────────────────────
        print("[...] Generating family relations...")
        married = [c for c in citizens if c.marital_status == MaritalStatusEnum.MARRIED]
        family_rels = []
        paired = set()

        # Pair married citizens as spouses
        random.shuffle(married)
        males = [c for c in married if c.gender == GenderEnum.MALE]
        females = [c for c in married if c.gender == GenderEnum.FEMALE]
        pairs = min(len(males), len(females))

        for i in range(pairs):
            m = males[i]
            f = females[i]
            family_rels.append(FamilyRelation(
                citizen_id=m.id,
                related_citizen_id=f.id,
                relation_type=RelationTypeEnum.SPOUSE,
            ))
            family_rels.append(FamilyRelation(
                citizen_id=f.id,
                related_citizen_id=m.id,
                relation_type=RelationTypeEnum.SPOUSE,
            ))
            paired.add(m.id)
            paired.add(f.id)

            # Add 1-4 children per couple
            num_children = random.randint(1, 4)
            available_children = [
                c for c in citizens
                if c.id not in paired
                and c.last_name == m.last_name
                and c.date_of_birth > m.date_of_birth
            ][:num_children]

            for child in available_children:
                rel_type = (
                    RelationTypeEnum.SON
                    if child.gender == GenderEnum.MALE
                    else RelationTypeEnum.DAUGHTER
                )
                family_rels.append(FamilyRelation(
                    citizen_id=m.id,
                    related_citizen_id=child.id,
                    relation_type=rel_type,
                ))
                family_rels.append(FamilyRelation(
                    citizen_id=child.id,
                    related_citizen_id=m.id,
                    relation_type=RelationTypeEnum.FATHER,
                ))
                family_rels.append(FamilyRelation(
                    citizen_id=child.id,
                    related_citizen_id=f.id,
                    relation_type=RelationTypeEnum.MOTHER,
                ))
                paired.add(child.id)

        for batch_start in range(0, len(family_rels), BATCH_SIZE):
            batch = family_rels[batch_start:batch_start + BATCH_SIZE]
            session.add_all(batch)
            await session.flush()

        print(f"[OK] {len(family_rels):,} family relations created")

        # ── Generate duplicates (~2%) ───────────────────────────
        print("[...] Generating duplicate/alias records...")
        num_duplicates = int(len(citizens) * 0.02)
        source_citizens = random.sample(citizens, num_duplicates)
        duplicate_count = 0

        for src in source_citizens:
            dup_cnic = generate_cnic()
            while dup_cnic in used_cnics:
                dup_cnic = generate_cnic()
            used_cnics.add(dup_cnic)

            # Same name, same DOB, different CNIC (alias)
            dup = Citizen(
                cnic=dup_cnic,
                first_name=src.first_name,
                last_name=src.last_name,
                father_name=src.father_name,
                date_of_birth=src.date_of_birth,
                gender=src.gender,
                marital_status=src.marital_status,
                religion=src.religion,
                nationality="Pakistani",
                is_alive=src.is_alive,
            )
            session.add(dup)
            duplicate_count += 1

        await session.flush()
        print(f"[OK] {duplicate_count:,} duplicate/alias records created")

        await session.commit()
        print("\n[DONE] Seed complete!")
        print(f"   Total citizens: {len(citizens) + duplicate_count:,}")
        print(f"   Deaths: {len(death_records):,}")
        print(f"   Passports: {len(passports):,}")
        print(f"   Voter registrations: {len(voter_regs):,}")
        print(f"   Family relations: {len(family_rels):,}")
        print(f"   Duplicates: {duplicate_count:,}")
        print(f"\n   Default logins:")
        print(f"   admin_user / admin12345    (ADMIN)")
        print(f"   partner_user / partner12345 (PARTNER)")
        print(f"   basic_user / basic12345     (BASIC)")


if __name__ == "__main__":
    asyncio.run(seed())
