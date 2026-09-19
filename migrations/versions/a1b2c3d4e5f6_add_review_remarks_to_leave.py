"""add review_remarks to leave_requests

Revision ID: a1b2c3d4e5f6
Revises: 9f8a1b2c3d4e
Create Date: 2026-09-06

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '9f8a1b2c3d4e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    op.add_column('leave_requests', sa.Column('review_remarks', sa.Text(), nullable=True), schema='attendance')

def downgrade() -> None:
    op.drop_column('leave_requests', 'review_remarks', schema='attendance')
