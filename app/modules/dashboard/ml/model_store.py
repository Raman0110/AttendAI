import pickle
from pathlib import Path
import numpy as np
from typing import Optional

MODEL_DIR = Path(__file__).resolve().parents[4] / "ml_models"
MODEL_DIR.mkdir(exist_ok=True)
MODEL_PATH = MODEL_DIR / "logistic_at_risk.pkl"

def save_model(theta: np.ndarray, meta: Optional[dict] = None):
    data = {"theta": theta, "meta": meta or {}}
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(data, f)
    return str(MODEL_PATH)

def load_model() -> Optional[dict]:
    if not MODEL_PATH.exists():
        return None
    try:
        with open(MODEL_PATH, "rb") as f:
            return pickle.load(f)
    except Exception:
        return None

def model_exists() -> bool:
    return MODEL_PATH.exists()
