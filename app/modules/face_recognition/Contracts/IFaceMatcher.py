from abc import ABC, abstractmethod
from typing import List, Optional, Tuple

import numpy as np


class IFaceMatcher(ABC):
    """
    Algorithm 2 Interface: Face Matching.
    Matches a query face encoding against a database of enrolled encodings.
    """

    @abstractmethod
    def find_nearest_match(
        self, query_encoding: np.ndarray, enrolled_encodings: List[Tuple[str, np.ndarray]], threshold: float = 0.5
    ) -> Optional[Tuple[str, float]]:
        """
        Find the nearest match for a query encoding among enrolled encodings.

        Args:
            query_encoding: 128-d face encoding vector.
            enrolled_encodings: List of (student_id, encoding) tuples.
            threshold: Maximum Euclidean distance for a valid match.

        Returns:
            (student_id, confidence) tuple if match found, None otherwise.
        """
        pass
