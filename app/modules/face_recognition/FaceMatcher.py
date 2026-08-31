import math
from typing import List, Optional, Tuple

import numpy as np

from app.modules.face_recognition.Contracts.IFaceMatcher import IFaceMatcher


class FaceMatcher(IFaceMatcher):
    """
    Algorithm 2: Face Matching using Nearest Neighbour.
    
    Computes Euclidean distance between a query 128-d face encoding and
    all enrolled encodings. Uses linear search O(n) to find the nearest
    neighbour and a threshold-based decision boundary to accept or reject
    the match.
    
    Distance formula: d = sqrt(sum((q_i - s_i)^2)) for i = 1..128
    """

    def __init__(self, default_threshold: float = 0.5):
        self.default_threshold = default_threshold

    def find_nearest_match(
        self,
        query_encoding: np.ndarray,
        enrolled_encodings: List[Tuple[str, np.ndarray]],
        threshold: float | None = None,
    ) -> Optional[Tuple[str, float]]:
        """
        Find the nearest match using Euclidean distance (Nearest Neighbour).
        
        Algorithm:
          1. Initialize min_distance = infinity
          2. For each stored encoding:
             a. Compute Euclidean distance: d = sqrt(sum((q_i - s_i)^2))
             b. If d < min_distance -> update min_distance and matched_identity
          3. If min_distance < threshold -> Accept match
          4. Otherwise -> Return None (Unknown)
        
        Args:
            query_encoding: 128-d face encoding vector.
            enrolled_encodings: List of (student_id, encoding) tuples.
            threshold: Maximum Euclidean distance for a valid match.
            
        Returns:
            (student_id, confidence) tuple if match found, None otherwise.
        """
        threshold = threshold if threshold is not None else self.default_threshold

        if not enrolled_encodings:
            return None

        query = np.array(query_encoding, dtype=np.float64).flatten()
        min_distance = float("inf")
        matched_id: str | None = None

        for student_id, stored_encoding in enrolled_encodings:
            stored = np.array(stored_encoding, dtype=np.float64).flatten()

            d = self._euclidean_distance(query, stored)

            if d < min_distance:
                min_distance = d
                matched_id = student_id

        if min_distance < threshold and matched_id is not None:
            confidence = self._distance_to_confidence(min_distance, threshold)
            return (matched_id, confidence)

        return None

    def _euclidean_distance(self, a: np.ndarray, b: np.ndarray) -> float:
        """
        Compute Euclidean distance between two 128-d vectors.
        
        Formula: d = sqrt(sum((a_i - b_i)^2)) for i = 1..128
        """
        return float(np.sqrt(np.sum((a - b) ** 2)))

    def _distance_to_confidence(self, distance: float, threshold: float) -> float:
        """
        Convert Euclidean distance to a confidence score.
        
        Confidence = 1 - (distance / threshold), clamped to [0, 1].
        A distance of 0 gives confidence 1.0.
        A distance at threshold gives confidence 0.0.
        """
        confidence = 1.0 - (distance / threshold)
        return max(0.0, min(1.0, confidence))
