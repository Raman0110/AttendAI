import base64
import contextlib
import io
import logging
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
            })
        return results

    @staticmethod
    def _decode_base64(data: str) -> Optional[np.ndarray]:
        try:
            raw = base64.b64decode(data)
            arr = np.frombuffer(raw, dtype=np.uint8)
            return cv2.imdecode(arr, cv2.IMREAD_COLOR)
        except Exception as e:
            logger.warning("Failed to decode base64 image: %s", e)
            return None
