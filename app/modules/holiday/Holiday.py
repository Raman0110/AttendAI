from sqlalchemy import Column, String, Date, Boolean, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.audit_entity import AuditEntity


class Holiday(AuditEntity):
    __tablename__ = "holidays"
    __table_args__ = {"schema": "attendance"}

    date = Column(Date, nullable=False, index=True)
    title = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    program_id = Column(UUID(as_uuid=True), ForeignKey("program.programs.id", ondelete="SET NULL"), nullable=True, index=True)
    is_recurring = Column(Boolean, nullable=False, default=False, server_default="false")

    program = relationship("Program", foreign_keys=[program_id])
