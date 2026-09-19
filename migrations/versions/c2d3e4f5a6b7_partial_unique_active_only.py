"""partial unique indexes for soft-delete (active-only)

Revision ID: c2d3e4f5a6b7
Revises: b1c2d3e4f5a6
Create Date: 2026-09-19

Deleted = gone (soft-delete kept, never reactivated).
Uniqueness enforced only for is_deleted=false so a new row may reuse
the same username/email/code/etc as a deleted row.

Covers: users (username, email, phone), roles, programs, semesters,
subjects, modules, permissions, teacher_assignments, program_semesters,
class_sessions, attendance_records.
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'c2d3e4f5a6b7'
down_revision: Union[str, None] = 'b1c2d3e4f5a6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- Drop old full uniques (idempotent) ---
    op.execute("DROP INDEX IF EXISTS auth.ix_auth_users_username")
    op.execute("DROP INDEX IF EXISTS auth.ix_auth_users_email")
    op.execute("DROP INDEX IF EXISTS auth.ix_auth_roles_name")
    op.execute("DROP INDEX IF EXISTS program.ix_program_programs_code")
    op.execute("DROP INDEX IF EXISTS program.ix_program_programs_name")
    op.execute("DROP INDEX IF EXISTS semester.ix_semester_semesters_code")
    op.execute("DROP INDEX IF EXISTS semester.ix_semester_semesters_name")
    op.execute("DROP INDEX IF EXISTS program.ix_program_subjects_code")
    op.execute("DROP INDEX IF EXISTS program.ix_program_subjects_name")
    op.execute('ALTER TABLE "authorization"."module" DROP CONSTRAINT IF EXISTS module_name_key')
    op.execute('ALTER TABLE "authorization"."permission" DROP CONSTRAINT IF EXISTS permission_name_key')
    op.execute("ALTER TABLE auth.teacher_assignments DROP CONSTRAINT IF EXISTS uq_teacher_program_semester_subject")
    op.execute("ALTER TABLE auth.teacher_assignments DROP CONSTRAINT IF EXISTS uq_teacher_program_semester")
    op.execute("ALTER TABLE program.program_semesters DROP CONSTRAINT IF EXISTS uq_program_semester")
    op.execute("ALTER TABLE attendance.class_sessions DROP CONSTRAINT IF EXISTS uq_class_session_date")
    op.execute("ALTER TABLE attendance.attendance_records DROP CONSTRAINT IF EXISTS uq_attendance_user_date_subject")
    op.execute("ALTER TABLE attendance.attendance_records DROP CONSTRAINT IF EXISTS uq_attendance_user_date")

    # --- Create partial uniques (active-only) ---
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_users_username_active ON auth.users (username) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_users_email_active ON auth.users (email) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_users_phone_active ON auth.users (phone_number) WHERE is_deleted = false AND phone_number IS NOT NULL AND phone_number <> ''")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_roles_name_active ON auth.roles (name) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_programs_code_active ON program.programs (code) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_programs_name_active ON program.programs (name) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_semesters_code_active ON semester.semesters (code) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_semesters_name_active ON semester.semesters (name) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_subjects_code_active ON program.subjects (code) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_subjects_name_active ON program.subjects (name) WHERE is_deleted = false")
    op.execute('CREATE UNIQUE INDEX IF NOT EXISTS uq_module_name_active ON "authorization"."module" (name) WHERE is_deleted = false')
    op.execute('CREATE UNIQUE INDEX IF NOT EXISTS uq_permission_name_active ON "authorization"."permission" (name) WHERE is_deleted = false')
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_teacher_program_semester_subject_active ON auth.teacher_assignments (teacher_id, program_id, semester_id, subject_id) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_program_semester_active ON program.program_semesters (program_id, semester_id) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_class_session_date_active ON attendance.class_sessions (program_id, semester_id, subject_id, date) WHERE is_deleted = false")
    op.execute("CREATE UNIQUE INDEX IF NOT EXISTS uq_attendance_user_date_subject_active ON attendance.attendance_records (user_id, date, subject_id) WHERE is_deleted = false")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS auth.uq_users_username_active")
    op.execute("DROP INDEX IF EXISTS auth.uq_users_email_active")
    op.execute("DROP INDEX IF EXISTS auth.uq_users_phone_active")
    op.execute("DROP INDEX IF EXISTS auth.uq_roles_name_active")
    op.execute("DROP INDEX IF EXISTS program.uq_programs_code_active")
    op.execute("DROP INDEX IF EXISTS program.uq_programs_name_active")
    op.execute("DROP INDEX IF EXISTS semester.uq_semesters_code_active")
    op.execute("DROP INDEX IF EXISTS semester.uq_semesters_name_active")
    op.execute("DROP INDEX IF EXISTS program.uq_subjects_code_active")
    op.execute("DROP INDEX IF EXISTS program.uq_subjects_name_active")
    op.execute('DROP INDEX IF EXISTS "authorization".uq_module_name_active')
    op.execute('DROP INDEX IF EXISTS "authorization".uq_permission_name_active')
    op.execute("DROP INDEX IF EXISTS auth.uq_teacher_program_semester_subject_active")
    op.execute("DROP INDEX IF EXISTS program.uq_program_semester_active")
    op.execute("DROP INDEX IF EXISTS attendance.uq_class_session_date_active")
    op.execute("DROP INDEX IF EXISTS attendance.uq_attendance_user_date_subject_active")
    # NOTE: old full uniques are not recreated on downgrade on purpose;
    # re-run earlier migrations if full restore needed.
