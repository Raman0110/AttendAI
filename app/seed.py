import logging

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.modules.auth.Role import Role
from app.modules.auth.User import User
from app.modules.auth.UserRole import UserRole
from app.modules.program.Program import Program
from app.modules.semester.Semester import Semester
from app.modules.program_semester.ProgramSemester import ProgramSemester
from app.modules.subject.Subject import Subject

logger = logging.getLogger(__name__)

DEFAULT_ROLES = [
    {"name": "admin", "description": "Administrator with full access"},
    {"name": "student", "description": "Student with basic access"},
    {"name": "teacher", "description": "Teacher with grading access"},
]

DEFAULT_ADMIN = {
    "username": "admin",
    "email": "admin@attendai.com",
    "password": "admin123",
    "full_name": "System Admin",
}

SAMPLE_PROGRAMS = [
    {"name": "Computer Science", "code": "CS", "description": "Bachelor of Computer Science"},
    {"name": "Information Technology", "code": "IT", "description": "Bachelor of Information Technology"},
    {"name": "Software Engineering", "code": "SE", "description": "Bachelor of Software Engineering"},
]

SAMPLE_SEMESTERS = [
    {"name": "Semester 1", "code": "SEM1", "description": "First Semester", "sort_order": 1},
    {"name": "Semester 2", "code": "SEM2", "description": "Second Semester", "sort_order": 2},
    {"name": "Semester 3", "code": "SEM3", "description": "Third Semester", "sort_order": 3},
    {"name": "Semester 4", "code": "SEM4", "description": "Fourth Semester", "sort_order": 4},
    {"name": "Semester 5", "code": "SEM5", "description": "Fifth Semester", "sort_order": 5},
    {"name": "Semester 6", "code": "SEM6", "description": "Sixth Semester", "sort_order": 6},
]

PROGRAM_SEMESTER_MAP = {
    "CS": ["SEM1", "SEM2", "SEM3", "SEM4", "SEM5", "SEM6"],
    "IT": ["SEM1", "SEM2", "SEM3", "SEM4", "SEM5", "SEM6"],
    "SE": ["SEM1", "SEM2", "SEM3", "SEM4", "SEM5", "SEM6"],
}


def seed_roles(db: Session) -> dict[str, Role]:
    roles = {}
    for r in DEFAULT_ROLES:
        existing = db.query(Role).filter(Role.name == r["name"], Role.is_deleted == False).first()
        if existing:
            roles[r["name"]] = existing
            logger.info(f"Role '{r['name']}' already exists")
        else:
            role = Role(name=r["name"], description=r["description"])
            db.add(role)
            db.flush()
            roles[r["name"]] = role
            logger.info(f"Created role '{r['name']}'")
    return roles


def seed_admin(db: Session, roles: dict[str, Role]) -> None:
    existing = db.query(User).filter(User.username == DEFAULT_ADMIN["username"], User.is_deleted == False).first()
    if existing:
        logger.info(f"Admin user '{DEFAULT_ADMIN['username']}' already exists")
        return

    admin = User(
        username=DEFAULT_ADMIN["username"],
        email=DEFAULT_ADMIN["email"],
        password_hash=hash_password(DEFAULT_ADMIN["password"]),
        full_name=DEFAULT_ADMIN["full_name"],
        is_active=True,
        is_superuser=True,
    )
    db.add(admin)
    db.flush()

    user_role = UserRole(user_id=admin.id, role_id=roles["admin"].id)
    db.add(user_role)
    db.flush()
    logger.info(f"Created admin user '{DEFAULT_ADMIN['username']}'")


def seed_programs(db: Session) -> dict[str, Program]:
    programs = {}
    for p in SAMPLE_PROGRAMS:
        existing = db.query(Program).filter(Program.code == p["code"], Program.is_deleted == False).first()
        if existing:
            programs[p["code"]] = existing
            logger.info(f"Program '{p['code']}' already exists")
        else:
            program = Program(name=p["name"], code=p["code"], description=p["description"])
            db.add(program)
            db.flush()
            programs[p["code"]] = program
            logger.info(f"Created program '{p['code']}'")
    return programs


def seed_semesters(db: Session) -> dict[str, Semester]:
    semesters = {}
    for s in SAMPLE_SEMESTERS:
        existing = db.query(Semester).filter(Semester.code == s["code"], Semester.is_deleted == False).first()
        if existing:
            semesters[s["code"]] = existing
            logger.info(f"Semester '{s['code']}' already exists")
        else:
            semester = Semester(
                name=s["name"],
                code=s["code"],
                description=s["description"],
                sort_order=s["sort_order"],
            )
            db.add(semester)
            db.flush()
            semesters[s["code"]] = semester
            logger.info(f"Created semester '{s['code']}'")
    return semesters


def seed_program_semesters(db: Session, programs: dict[str, Program], semesters: dict[str, Semester]) -> None:
    for prog_code, sem_codes in PROGRAM_SEMESTER_MAP.items():
        program = programs.get(prog_code)
        if not program:
            continue
        for sem_code in sem_codes:
            semester = semesters.get(sem_code)
            if not semester:
                continue
            existing = (
                db.query(ProgramSemester)
                .filter(
                    ProgramSemester.program_id == program.id,
                    ProgramSemester.semester_id == semester.id,
                    ProgramSemester.is_deleted == False,
                )
                .first()
            )
            if existing:
                continue
            ps = ProgramSemester(program_id=program.id, semester_id=semester.id)
            db.add(ps)
            db.flush()
    logger.info("Program-semester associations seeded")


SAMPLE_SUBJECTS = [
    {"name": "Mathematics", "code": "MATH", "description": "Advanced Mathematics", "duration": 30},
    {"name": "Physics", "code": "PHY", "description": "Fundamental Physics", "duration": 30},
    {"name": "Computer Programming", "code": "PROG", "description": "Introduction to Programming", "duration": 30},
    {"name": "Data Structures", "code": "DS", "description": "Data Structures and Algorithms", "duration": 30},
    {"name": "Database Systems", "code": "DB", "description": "Database Management Systems", "duration": 30},
    {"name": "General", "code": "LEGACY", "description": "Default subject for legacy records", "duration": 0},
]


def seed_subjects(db: Session) -> dict[str, Subject]:
    subjects = {}
    for s in SAMPLE_SUBJECTS:
        existing = db.query(Subject).filter(Subject.code == s["code"], Subject.is_deleted == False).first()
        if existing:
            subjects[s["code"]] = existing
            logger.info(f"Subject '{s['code']}' already exists")
        else:
            subject = Subject(name=s["name"], code=s["code"], description=s["description"], duration=s["duration"])
            db.add(subject)
            db.flush()
            subjects[s["code"]] = subject
            logger.info(f"Created subject '{s['code']}'")
    return subjects


def seed():
    db = SessionLocal()
    try:
        roles = seed_roles(db)
        seed_admin(db, roles)
        programs = seed_programs(db)
        semesters = seed_semesters(db)
        seed_program_semesters(db, programs, semesters)
        seed_subjects(db)
        db.commit()
        logger.info("Seed completed successfully")
    except Exception as e:
        db.rollback()
        logger.error(f"Seed failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    seed()