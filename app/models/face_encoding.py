from sqlalchemy import Column, Integer, ForeignKey, ARRAY, Float, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.core.database import Base
from app.core.base_entity import BaseEntity
import uuid

class FaceEncoding(BaseEntity):
    __tablename__ = "face_encodings"

    student_id = Column(
        UUID(as_uuid=True), 
        ForeignKey("students.id", ondelete="CASCADE"), 
        nullable=False, 
        index=True
    )
    
    encoding = Column(ARRAY(Float), nullable=False)
    
    image_count = Column(Integer, nullable=False, default=1)
    
    student = relationship("Student", back_populates="face_encodings")

    def __repr__(self):
        return f"<FaceEncoding(student_id={self.student_id}, image_count={self.image_count})>"