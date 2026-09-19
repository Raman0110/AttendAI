import base64
import contextlib
import io
import logging
import math
import threading
from typing import Optional
import cv2
import numpy as np
import onnxruntime as ort
from insightface.app import FaceAnalysis

logger = logging.getLogger(__name__)


class FaceAnalyzer:
    _instance: Optional["FaceAnalyzer"] = None
    _lock = threading.Lock()

    def __init__(self):
        self._app: Optional[FaceAnalysis] = None

    @classmethod
    def get_instance(cls) -> "FaceAnalyzer":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def warmup(self):
        self._ensure_loaded()

    def _ensure_loaded(self):
        if self._app is not None:
            return
        logger.info("Initializing InsightFace FaceAnalysis (buffalo_l)...")
        available_providers = ort.get_available_providers()
        providers = (
            ["CUDAExecutionProvider", "CPUExecutionProvider"]
            if "CUDAExecutionProvider" in available_providers
            else ["CPUExecutionProvider"]
        )
        ctx_id = 0 if "CUDAExecutionProvider" in providers else -1
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self._app = FaceAnalysis(
                name="buffalo_l",
                allowed_modules=["detection", "recognition"],
                providers=providers,
            )
            self._app.prepare(ctx_id=ctx_id, det_size=(640, 640))
        logger.info("FaceAnalysis ready")

    def estimate_pose(self, image_base64: str, expected_pose: Optional[str] = None) -> dict:
        self._ensure_loaded()
        app = self._app
        if app is None:
            return {"pose_label": "none", "guidance": "Face model not ready", "yaw": 0, "pitch": 0, "roll": 0, "det_score": 0, "box": None, "quality_pass": False}
        img = self._decode_base64(image_base64)
        if img is None:
            return {"pose_label": "none", "guidance": "Could not decode image", "yaw": 0, "pitch": 0, "roll": 0, "det_score": 0, "box": None, "quality_pass": False}
        h, w = img.shape[:2]
        faces = app.get(img)
        if not faces:
            return {"pose_label": "none", "guidance": "No face detected — please center your face in the oval", "yaw": 0, "pitch": 0, "roll": 0, "det_score": 0, "box": None, "quality_pass": False}
        if len(faces) > 1:
            return {"pose_label": "multiple", "guidance": "Multiple faces detected — ensure only one person", "yaw": 0, "pitch": 0, "roll": 0, "det_score": float(faces[0].det_score), "box": faces[0].bbox.astype(float).tolist(), "quality_pass": False}
        face = faces[0]
        kps = getattr(face, "kps", None)
        bbox = face.bbox.astype(float)
        det_score = float(face.det_score)
        # Quality checks
        x1, y1, x2, y2 = bbox
        box_w, box_h = x2 - x1, y2 - y1
        box_area = box_w * box_h
        img_area = float(w * h)
        area_ratio = box_area / img_area if img_area > 0 else 0
        box_cx, box_cy = (x1 + x2) / 2, (y1 + y2) / 2
        center_dx = abs(box_cx - w / 2) / w
        center_dy = abs(box_cy - h / 2) / h
        # Roll from eyes
        roll_deg = 0
        yaw = 0
        pitch = 0
        pose_label = "front"
        try:
            if kps is not None and len(kps) >= 5:
                le, re, nose, lm, rm = kps[0], kps[1], kps[2], kps[3], kps[4]
                eye_dist = math.hypot(float(re[0] - le[0]), float(re[1] - le[1])) + 1e-6
                mid_eye_x = (float(le[0]) + float(re[0])) / 2
                mid_eye_y = (float(le[1]) + float(re[1])) / 2
                mouth_mid_x = (float(lm[0]) + float(rm[0])) / 2
                mouth_mid_y = (float(lm[1]) + float(rm[1])) / 2
                eye_mouth_dist = math.hypot(mouth_mid_x - mid_eye_x, mouth_mid_y - mid_eye_y) + 1e-6
                # Yaw: nose offset from eye midpoint normalized by eye distance
                yaw_ratio = (float(nose[0]) - mid_eye_x) / eye_dist
                # Pitch: nose vertical offset from eye-mouth midpoint
                pitch_ratio = (float(nose[1]) - mid_eye_y) / eye_mouth_dist
                roll_deg = math.degrees(math.atan2(float(re[1] - le[1]), float(re[0] - le[0])))
                # Determine pose - more lenient for front to allow easy straight capture
                if yaw_ratio < -0.30:
                    pose_label = "left"
                elif yaw_ratio > 0.30:
                    pose_label = "right"
                elif pitch_ratio < 0.38:
                    pose_label = "up"
                elif pitch_ratio > 0.68:
                    pose_label = "down"
                else:
                    # Check front requires both yaw and pitch centered and roll small - lenient
                    yaw_ok = abs(yaw_ratio) < 0.22
                    pitch_ok = 0.40 < pitch_ratio < 0.65
                    roll_ok = abs(roll_deg) < 15
                    if yaw_ok and pitch_ok and roll_ok:
                        pose_label = "front"
                    else:
                        # Fallback to dominant: if yaw dominates, keep left/right, else up/down
                        # But be lenient: if close to front, still consider front
                        if abs(yaw_ratio) < 0.22 and 0.40 < pitch_ratio < 0.65 and abs(roll_deg) < 15:
                            pose_label = "front"
                        elif abs(yaw_ratio) > abs(pitch_ratio - 0.53):
                            pose_label = "left" if yaw_ratio < 0 else "right" if yaw_ratio > 0 else "front"
                        else:
                            pose_label = "up" if pitch_ratio < 0.5 else "down"
                yaw = float(yaw_ratio * 45)  # approximate degrees
                pitch = float((pitch_ratio - 0.53) * 45)
            else:
                # No kps, use bbox center as fallback
                pose_label = "front"
        except Exception as e:
            logger.warning(f"pose estimation failed: {e}")
            pose_label = "front"

        # Quality gates - lenient for easy capture
        guidance = "Hold steady"
        quality_pass = True
        if det_score < 0.50:
            guidance = "Low confidence — improve lighting"
            quality_pass = False
        elif area_ratio < 0.06:
            guidance = "Move closer — fit face in oval"
            quality_pass = False
        elif area_ratio > 0.65:
            guidance = "Move back — face too large"
            quality_pass = False
        elif center_dx > 0.22 or center_dy > 0.22:
            guidance = "Center face in oval"
            quality_pass = False
        elif abs(roll_deg) > 18:
            guidance = "Keep head level"
            quality_pass = False
        else:
            # Pose-specific guidance
            if expected_pose and pose_label != expected_pose.lower():
                # Give direction to reach expected
                exp = expected_pose.lower()
                if exp == "left" and pose_label != "left":
                    guidance = "Turn head slightly left"
                    quality_pass = False
                elif exp == "right" and pose_label != "right":
                    guidance = "Turn head slightly right"
                    quality_pass = False
                elif exp == "up" and pose_label != "up":
                    guidance = "Tilt head slightly up"
                    quality_pass = False
                elif exp == "down" and pose_label != "down":
                    guidance = "Tilt head slightly down"
                    quality_pass = False
                elif exp == "front" and pose_label != "front":
                    guidance = "Look straight at camera"
                    quality_pass = False
                else:
                    guidance = "Hold steady"
            else:
                # No expected pose, just report current
                if pose_label != "front":
                    guidance = f"Detected {pose_label} — hold steady" if quality_pass else guidance
                else:
                    guidance = "Hold steady — capturing" if quality_pass else guidance

        return {
            "pose_label": pose_label,
            "guidance": guidance,
            "yaw": float(yaw),
            "pitch": float(pitch),
            "roll": float(roll_deg),
            "det_score": det_score,
            "box": bbox.tolist(),
            "quality_pass": bool(quality_pass),
        }

    def extract(self, image_base64: str) -> Optional[dict]:
        self._ensure_loaded()
        app = self._app
        if app is None:
            return None
        img = self._decode_base64(image_base64)
        if img is None:
            return None
        faces = app.get(img)
        if not faces:
            return None
        face = faces[0]
        embedding: np.ndarray = face.normed_embedding
        return {
            "embedding": embedding.tolist(),
            "box": face.bbox.astype(float).tolist(),
            "landmarks": face.kps.astype(float).tolist() if getattr(face, "kps", None) is not None else None,
            "det_score": float(face.det_score),
            "is_real": True,
        }

    def extract_batch(self, images_base64: list[str]) -> list[Optional[dict]]:
        self._ensure_loaded()
        app = self._app
        if app is None:
            return [None for _ in images_base64]
        results: list[Optional[dict]] = []
        for b64 in images_base64:
            img = self._decode_base64(b64)
            if img is None:
                results.append(None)
                continue
            faces = app.get(img)
            if not faces:
                results.append(None)
                continue
            face = faces[0]
            results.append({
                "embedding": face.normed_embedding.tolist(),
                "box": face.bbox.astype(float).tolist(),
                "landmarks": face.kps.astype(float).tolist() if getattr(face, "kps", None) is not None else None,
                "det_score": float(face.det_score),
                "is_real": True,
            })
        return results

    @staticmethod
    def _decode_base64(data: str) -> Optional[np.ndarray]:
        try:
            if not data:
                return None
            # Strip data URI prefix like data:image/jpeg;base64,<data>
            if data.strip().startswith("data:"):
                # Split on first comma: header, actual base64
                if "," in data:
                    data = data.split(",", 1)[1]
            # Remove whitespace/newlines that may have been introduced by frontend
            data = data.strip().replace("\n", "").replace("\r", "").replace(" ", "")
            # Fix missing padding if needed
            missing_padding = len(data) % 4
            if missing_padding:
                data += "=" * (4 - missing_padding)
            raw = base64.b64decode(data, validate=False)
            arr = np.frombuffer(raw, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if img is None:
                logger.warning("Failed to decode base64 image: cv2.imdecode returned None")
            return img
        except Exception as e:
            logger.warning("Failed to decode base64 image: %s", e)
            return None
