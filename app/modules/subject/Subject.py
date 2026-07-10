from sqlalchemy import Column, String, Integer
from app.core.base_entity import BaseEntity


class Subject(BaseEntity):
    __tablename__ = "subjects"
    __table_args__ = {"schema": "program"}

    name = Column(String(100), unique=True, nullable=False, index=True)
    code = Column(String(20), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    duration = Column(Integer, nullable=False, default=0)
