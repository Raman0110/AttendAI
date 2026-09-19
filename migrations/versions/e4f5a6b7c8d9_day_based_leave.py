"""day-based leave: subject optional

Revision ID: e4f5a6b7c8d9
Revises: d3e4f5a6b7c8
Create Date: 2026-09-20

Leave is per-day (whole day), not per-subject. Requests go to teachers
of the student's program+semester. subject_id kept nullable so old
per-subject rows stay readable; new rows store NULL.
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'e4f5a6b7c8d9'
down_revision: Union[str, None] = 'd3e4f5a6b7c8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE attendance.leave_requests ALTER COLUMN subject_id DROP NOT NULL")


def downgrade() -> None:
    # Only safe when no NULL-subject rows exist
    op.execute(
        "ALTER TABLE attendance.leave_requests ALTER COLUMN subject_id SET NOT NULL"
    )
