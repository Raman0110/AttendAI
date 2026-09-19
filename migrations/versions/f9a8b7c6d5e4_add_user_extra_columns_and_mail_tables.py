"""add user extra columns and mail tables

Revision ID: f9a8b7c6d5e4
Revises: e3f4a5b6c7d8
Create Date: 2026-09-19

Fixes:
- auth.users missing password_salt, phone_number, parent_number, parent_email (model User.py defines them but initial migration did not)
- mail.email_settings and mail.email_templates tables never migrated though models exist (app/__init__.py now imports them)
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = 'f9a8b7c6d5e4'
down_revision: Union[str, None] = 'e3f4a5b6c7d8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- auth.users extra columns (idempotent) ---
    op.execute("ALTER TABLE auth.users ADD COLUMN IF NOT EXISTS password_salt VARCHAR(64)")
    op.execute("ALTER TABLE auth.users ADD COLUMN IF NOT EXISTS phone_number VARCHAR(50)")
    op.execute("ALTER TABLE auth.users ADD COLUMN IF NOT EXISTS parent_number VARCHAR(50)")
    op.execute("ALTER TABLE auth.users ADD COLUMN IF NOT EXISTS parent_email VARCHAR(100)")

    # --- mail schema and tables (idempotent) ---
    op.execute("CREATE SCHEMA IF NOT EXISTS mail")

    # mail.email_settings — mirrors app/modules/email_setting/EmailSetting.py + BaseEntity
    op.execute("""
        CREATE TABLE IF NOT EXISTS mail.email_settings (
            id UUID PRIMARY KEY,
            created_at TIMESTAMPTZ DEFAULT now(),
            updated_at TIMESTAMPTZ DEFAULT now(),
            is_deleted BOOLEAN DEFAULT false NOT NULL,
            provider VARCHAR(50) DEFAULT 'SMTP' NOT NULL,
            server VARCHAR(255) DEFAULT '' NOT NULL,
            port INTEGER DEFAULT 587 NOT NULL,
            sender_name VARCHAR(255) DEFAULT '' NOT NULL,
            sender_email VARCHAR(255) DEFAULT '' NOT NULL,
            username VARCHAR(255) DEFAULT '' NOT NULL,
            password VARCHAR(512)
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_mail_email_settings_id ON mail.email_settings (id)")

    # mail.email_templates — mirrors app/modules/email_template/EmailTemplate.py + BaseEntity
    op.execute("""
        CREATE TABLE IF NOT EXISTS mail.email_templates (
            id UUID PRIMARY KEY,
            created_at TIMESTAMPTZ DEFAULT now(),
            updated_at TIMESTAMPTZ DEFAULT now(),
            is_deleted BOOLEAN DEFAULT false NOT NULL,
            name VARCHAR(255) DEFAULT '' NOT NULL,
            template_type VARCHAR(50) DEFAULT 'notice' NOT NULL,
            subject VARCHAR(500) DEFAULT '' NOT NULL,
            body TEXT DEFAULT '' NOT NULL,
            is_active BOOLEAN DEFAULT true NOT NULL
        )
    """)
    op.execute("CREATE INDEX IF NOT EXISTS ix_mail_email_templates_id ON mail.email_templates (id)")
    op.execute("CREATE INDEX IF NOT EXISTS ix_mail_email_templates_template_type ON mail.email_templates (template_type)")


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS mail.email_templates")
    op.execute("DROP TABLE IF EXISTS mail.email_settings")
    # Keep user columns for downgrade safety; comment out to preserve data
    # op.execute("ALTER TABLE auth.users DROP COLUMN IF EXISTS parent_email")
    # op.execute("ALTER TABLE auth.users DROP COLUMN IF EXISTS parent_number")
    # op.execute("ALTER TABLE auth.users DROP COLUMN IF EXISTS phone_number")
    # op.execute("ALTER TABLE auth.users DROP COLUMN IF EXISTS password_salt")
    pass
