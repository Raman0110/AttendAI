"""
Logistic Regression from scratch using only numpy (no sklearn).
For viva: sigmoid, hypothesis, cost, gradient, update.

Features for at-risk:
  X = [bias, attendance_rate, late_rate]  (or [bias, present/total, late/total])
Label y = 1 if at-risk (percentage < 75) else 0 (derived from same dashboard logic, synthetic for demo).
Trained via gradient descent: theta -= lr * (X^T (h - y) / m)
"""
import numpy as np
from typing import Tuple


def sigmoid(z: np.ndarray) -> np.ndarray:
    # clip for numerical stability
    z = np.clip(z, -500, 500)
    return 1.0 / (1.0 + np.exp(-z))


def add_bias(X: np.ndarray) -> np.ndarray:
    """Add bias column (1) to X: X shape (m, n) -> (m, n+1)"""
    if X.ndim == 1:
        X = X.reshape(-1, 1)
    m = X.shape[0]
    return np.hstack([np.ones((m, 1)), X])


def compute_cost(h: np.ndarray, y: np.ndarray) -> float:
    m = y.shape[0]
    eps = 1e-15
    h = np.clip(h, eps, 1 - eps)
    return float(-np.mean(y * np.log(h) + (1 - y) * np.log(1 - h)))


def train(
    X: np.ndarray,
    y: np.ndarray,
    lr: float = 0.5,
    epochs: int = 1000,
    verbose: bool = False,
) -> Tuple[np.ndarray, list]:
    """
    Train logistic regression via batch gradient descent.
    X: (m, n) without bias, y: (m,) 0/1
    Returns theta: (n+1,) and cost history
    """
    m, n = X.shape
    Xb = add_bias(X)  # (m, n+1)
    theta = np.zeros(Xb.shape[1])  # (n+1,)
    costs = []
    for i in range(epochs):
        z = Xb.dot(theta)  # (m,)
        h = sigmoid(z)  # (m,)
        cost = compute_cost(h, y)
        costs.append(cost)
        grad = Xb.T.dot(h - y) / m  # (n+1,)
        theta -= lr * grad
        if verbose and i % 200 == 0:
            print(f"epoch {i} cost {cost:.4f} theta {theta}")
    return theta, costs


def predict_proba(X: np.ndarray, theta: np.ndarray) -> np.ndarray:
    Xb = add_bias(X)
    return sigmoid(Xb.dot(theta))


def predict(X: np.ndarray, theta: np.ndarray, threshold: float = 0.5) -> np.ndarray:
    return (predict_proba(X, theta) >= threshold).astype(int)


def evaluate(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    tn = int(np.sum((y_true == 0) & (y_pred == 0)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))
    acc = (tp + tn) / max(1, len(y_true))
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    return {"accuracy": round(float(acc), 3), "precision": round(float(prec), 3), "recall": round(float(rec), 3), "tp": tp, "tn": tn, "fp": fp, "fn": fn}
