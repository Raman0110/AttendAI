from abc import ABC, abstractmethod
from typing import List, Tuple

import numpy as np


class IFaceDetector(ABC):
    """
    Algorithm 1 Interface: Face Detection.
    Detects face locations in an image.
    """

    @abstractmethod
    def detect_faces(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect faces in the given image.

        Args:
            image: RGB image as a numpy array.

        Returns:
            List of bounding boxes as (top, right, bottom, left) tuples.
        """
        pass
