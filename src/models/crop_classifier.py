"""Crop Suitability Classifier Suite for AgroIntel.

Implements and evaluates:
- Random Forest Classifier
- Decision Tree Classifier
- K-Nearest Neighbors (KNN)
- Support Vector Machine (SVM)
- XGBoost Classifier

Metrics:
- Accuracy, Macro-Precision, Macro-Recall, Macro-F1
- Balanced Accuracy
- Top-3 and Top-5 Hit Rate / Recall
- Expected Calibration Error (ECE)
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
import xgboost as xgb


@dataclass
class ClassificationMetrics:
    model_name: str
    accuracy: float
    balanced_accuracy: float
    macro_precision: float
    macro_recall: float
    macro_f1: float
    top3_recall: float
    top5_recall: float
    ece: float


def compute_ece(probs: np.ndarray, y_true: np.ndarray, n_bins: int = 10) -> float:
    """Computes Expected Calibration Error (ECE) for multi-class predictions."""
    confidences = np.max(probs, axis=1)
    predictions = np.argmax(probs, axis=1)
    accuracies = predictions == y_true

    bin_boundaries = np.linspace(0, 1, n_bins + 1)
    ece = 0.0

    for i in range(n_bins):
        in_bin = (confidences > bin_boundaries[i]) & (confidences <= bin_boundaries[i + 1])
        prop_in_bin = np.mean(in_bin)

        if prop_in_bin > 0:
            accuracy_in_bin = np.mean(accuracies[in_bin])
            avg_confidence_in_bin = np.mean(confidences[in_bin])
            ece += np.abs(avg_confidence_in_bin - accuracy_in_bin) * prop_in_bin

    return float(ece)


def top_k_accuracy(probs: np.ndarray, y_true: np.ndarray, k: int) -> float:
    """Computes top-k accuracy (recall@k)."""
    top_k_preds = np.argsort(probs, axis=1)[:, -k:]
    hits = [y in top_k_preds[i] for i, y in enumerate(y_true)]
    return float(np.mean(hits))


class CropSuitabilityEngine:
    """Manages training, evaluation, probability calibration and inference for crop recommendation."""

    FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]

    def __init__(self, random_state: int = 42):
        self.random_state = random_state
        self.label_encoder = LabelEncoder()
        self.models: Dict[str, object] = {}
        self.calibrated_rf: Optional[CalibratedClassifierCV] = None

    def fit_primary(self, train_df: pd.DataFrame):
        """Quickly fits the primary calibrated Random Forest model for API inference."""
        X_train = train_df[self.FEATURES].values
        y_train = self.label_encoder.fit_transform(train_df["crop"])

        rf = RandomForestClassifier(
            n_estimators=100, max_depth=15, random_state=self.random_state, n_jobs=1
        )
        rf.fit(X_train, y_train)
        self.models["Random_Forest"] = rf
        self.calibrated_rf = rf
        return rf

    def fit_and_evaluate_all(
        self,
        train_df: pd.DataFrame,
        test_df: pd.DataFrame,
    ) -> Tuple[Dict[str, ClassificationMetrics], object]:
        """Trains all candidate models and benchmarks on the test set."""
        X_train = train_df[self.FEATURES].values
        y_train = self.label_encoder.fit_transform(train_df["crop"])
        X_test = test_df[self.FEATURES].values
        y_test = self.label_encoder.transform(test_df["crop"])

        # Define candidate classifiers
        candidates = {
            "Random_Forest": RandomForestClassifier(
                n_estimators=100, max_depth=15, random_state=self.random_state, n_jobs=1
            ),
            "Decision_Tree": DecisionTreeClassifier(
                max_depth=12, random_state=self.random_state
            ),
            "KNN": Pipeline([
                ("scaler", StandardScaler()),
                ("knn", KNeighborsClassifier(n_neighbors=5, n_jobs=1))
            ]),
            "SVM": Pipeline([
                ("scaler", StandardScaler()),
                ("svm", SVC(probability=True, kernel="rbf", C=10.0, random_state=self.random_state))
            ]),
            "XGBoost": xgb.XGBClassifier(
                n_estimators=100,
                max_depth=6,
                learning_rate=0.1,
                random_state=self.random_state,
                n_jobs=1,
                eval_metric="mlogloss",
            ),
        }

        results = {}

        for name, clf in candidates.items():
            clf.fit(X_train, y_train)
            self.models[name] = clf

            probs = clf.predict_proba(X_test)
            preds = np.argmax(probs, axis=1)

            metrics = ClassificationMetrics(
                model_name=name,
                accuracy=float(accuracy_score(y_test, preds)),
                balanced_accuracy=float(balanced_accuracy_score(y_test, preds)),
                macro_precision=float(precision_score(y_test, preds, average="macro", zero_division=0)),
                macro_recall=float(recall_score(y_test, preds, average="macro", zero_division=0)),
                macro_f1=float(f1_score(y_test, preds, average="macro", zero_division=0)),
                top3_recall=top_k_accuracy(probs, y_test, k=3),
                top5_recall=top_k_accuracy(probs, y_test, k=5),
                ece=compute_ece(probs, y_test),
            )
            results[name] = metrics

        # Fit probability calibrator on Random Forest with 3-fold cross-validation
        self.calibrated_rf = CalibratedClassifierCV(
            estimator=self.models["Random_Forest"], method="sigmoid", cv=3
        )
        self.calibrated_rf.fit(X_train, y_train)

        return results, self.models["Random_Forest"]

    def predict_top_k(
        self, feature_dict: Dict[str, float], k: int = 5
    ) -> List[Tuple[str, float]]:
        """Predicts top-K crop candidates with calibrated posterior probabilities."""
        x = np.array([[feature_dict[feat] for feat in self.FEATURES]])
        
        clf = self.calibrated_rf if self.calibrated_rf else self.models.get("Random_Forest")
        if clf is None:
            raise ValueError("Model is not fitted yet.")

        probs = clf.predict_proba(x)[0]
        top_indices = np.argsort(probs)[-k:][::-1]

        recommendations = [
            (self.label_encoder.inverse_transform([idx])[0], float(probs[idx]))
            for idx in top_indices
        ]
        return recommendations
