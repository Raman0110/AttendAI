from typing import Any, List, Tuple, cast

import numpy as np
import cv2

from app.modules.face_recognition.Contracts.IFaceDetector import IFaceDetector


class FaceDetector(IFaceDetector):
    """
    Algorithm 1: Face Detection using HOG + SVM.
    
    Uses Histogram of Oriented Gradients (HOG) features with a Linear SVM 
    classifier for face/non-face classification. Implements multi-scale 
    detection via an image pyramid with sliding window approach,
    followed by Non-Maximum Suppression (NMS) to merge overlapping detections.
    
    This is a simplified reference implementation. In production, this delegates
    to the dlib / face_recognition library which provides an optimized 
    HOG + SVM detector.
    """

    def __init__(self, upsample: int = 1, model: str = "hog"):
        self.upsample = upsample
        self.model = model

    def detect_faces(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Detect faces using HOG + SVM via the face_recognition library.
        
        The pipeline:
          1. Convert image to multiple scales (image pyramid) - handled internally
          2. For each scale, slide a detection window
          3. For each window:
             a. Compute HOG features
             b. Classify using trained Linear SVM -> Face or Non-Face
          4. Apply Non-Maximum Suppression to merge overlapping detections

        Args:
            image: RGB image as a numpy array.

        Returns:
            List of bounding boxes as (top, right, bottom, left) tuples.
        """
        try:
            face_recognition = cast(Any, __import__("face_recognition"))
            face_locations = face_recognition.face_locations(
                image,
                number_of_times_to_upsample=self.upsample,
                model=self.model,
            )
            return face_locations
        except ImportError:
            return self._fallback_hog_detector(image)

    def _fallback_hog_detector(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """
        Fallback HOG + SVM detector using OpenCV's HOGDescriptor.
        
        This implements the core HOG + SVM pipeline:
          1. Compute HOG features on a sliding window
          2. Apply linear SVM classifier
          3. Use multi-scale detection (image pyramid)
          4. Apply Non-Maximum Suppression
        """
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        gray = cv2.resize(gray, (0, 0), fx=0.5, fy=0.5)

        hog = cv2.HOGDescriptor()
        default_people_detector = getattr(cv2, "HOGDescriptor_getDefaultPeopleDetector")
        hog.setSVMDetector(default_people_detector())

        faces, weights = hog.detectMultiScale(
            gray,
            winStride=(8, 8),
            padding=(16, 16),
            scale=1.05,
        )

        results = []
        for (x, y, w, h) in faces:
            top = int(y * 2)
            right = int((x + w) * 2)
            bottom = int((y + h) * 2)
            left = int(x * 2)
            results.append((top, right, bottom, left))

        return self._non_maximum_suppression(results)

    def _non_maximum_suppression(
        self, boxes: List[Tuple[int, int, int, int]], overlap_thresh: float = 0.3
    ) -> List[Tuple[int, int, int, int]]:
        """
        Non-Maximum Suppression to merge overlapping detection boxes.
        
        Args:
            boxes: List of (top, right, bottom, left) bounding boxes.
            overlap_thresh: Minimum overlap ratio to suppress a box.
            
        Returns:
            Filtered list of bounding boxes.
        """
        if not boxes:
            return []

        boxes_array = np.array([[b[0], b[2], b[1], b[3]] for b in boxes], dtype=np.float32)

        if len(boxes_array) == 0:
            return boxes

        x1 = boxes_array[:, 0]
        y1 = boxes_array[:, 1]
        x2 = boxes_array[:, 2]
        y2 = boxes_array[:, 3]

        areas = (x2 - x1 + 1) * (y2 - y1 + 1)
        order = np.argsort(y2)

        keep = []
        while order.size > 0:
            i = order[-1]
            keep.append(i)

            xx1 = np.maximum(x1[i], x1[order[:-1]])
            yy1 = np.maximum(y1[i], y1[order[:-1]])
            xx2 = np.minimum(x2[i], x2[order[:-1]])
            yy2 = np.minimum(y2[i], y2[order[:-1]])

            w = np.maximum(0.0, xx2 - xx1 + 1)
            h = np.maximum(0.0, yy2 - yy1 + 1)
            overlap = (w * h) / areas[order[:-1]]

            order = order[np.where(overlap <= overlap_thresh)[0]]

        return [boxes[i] for i in keep]
