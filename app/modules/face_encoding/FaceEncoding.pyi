from typing import Any

from app.core.base_entity import BaseEntity


class FaceEncoding(BaseEntity):
    user_id: Any
    encoding: Any
    embedding_512: Any
    detection_box: Any
    detection_score: Any
    image_count: Any
    user: Any

    def __init__(self, **kwargs: Any) -> None: ...
