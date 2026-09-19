from sqlalchemy import Column, Integer, ForeignKey, ARRAY, Float, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.core.base_entity import BaseEntity


class FaceEncoding(BaseEntity):
    __tablename__ = "face_encodings"
    __table_args__ = {"schema": "face_encoding"}

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("auth.users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    encoding = Column(ARRAY(Float), nullable=True)

    embedding_512 = Column(ARRAY(Float), nullable=True)

    detection_box = Column(ARRAY(Float), nullable=True)

    detection_score = Column(Float, nullable=True)

    image_count = Column(Integer, nullable=False, default=1)

    pose_label = Column(String(20), nullable=True, index=True)

    user = relationship("User")
