"""Primary Novelty: Uncertainty-Calibrated, Risk-Aware Crop Selection Engine.

Implements:
S(c) = alpha * P(c) + beta * L(c) - gamma * R(c) - delta * U(c)

Where:
- P(c): Calibrated suitability probability [0, 1]
- L(c): Normalized conservative yield estimate (conformal lower bound q_10) [0, 1]
- R(c): Normalized climate risk score [0, 1]
- U(c): Normalized uncertainty penalty (interval width q_90 - q_10) [0, 1]
- alpha, beta, gamma, delta: Validated decision weights

Features:
- Candidate min-max normalization to eliminate dimensional distortion.
- Hard agronomic constraints filtering.
- Sensitivity analysis across Risk-Averse, Balanced, and Yield-Maximizing postures.
- Explicit comparison against Baseline Probability-Only and Expected-Yield-Only rankings.
"""

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple
import numpy as np


@dataclass
class CandidateCropAssessment:
    crop: str
    suitability_prob: float
    expected_yield: float
    conservative_yield: float  # Calibrated Lower bound
    optimistic_yield: float    # Calibrated Upper bound
    interval_width: float
    climate_risk_score: float
    risk_category: str
    soil_ph_compatible: bool = True
    water_compatible: bool = True


@dataclass
class RankedCropResult:
    rank: int
    crop: str
    decision_score: float
    suitability_prob: float
    expected_yield: float
    conservative_yield: float
    interval_width: float
    climate_risk_score: float
    risk_category: str
    prob_rank: int
    yield_rank: int
    rank_change_vs_prob: int
    explanation: str


class RiskAwareDecisionEngine:
    """Multi-criteria decision engine for ranking crop alternatives under uncertainty and climate risk."""

    POSTURES = {
        "Balanced": {"alpha": 0.30, "beta": 0.35, "gamma": 0.20, "delta": 0.15},
        "Risk_Averse": {"alpha": 0.20, "beta": 0.25, "gamma": 0.35, "delta": 0.20},
        "Yield_Maximizing": {"alpha": 0.25, "beta": 0.55, "gamma": 0.10, "delta": 0.10},
    }

    def __init__(self, posture: str = "Balanced", custom_weights: Optional[Dict[str, float]] = None):
        if custom_weights:
            total = sum(custom_weights.values())
            self.weights = {k: v / total for k, v in custom_weights.items()}
            self.posture = "Custom"
        else:
            self.posture = posture
            self.weights = self.POSTURES.get(posture, self.POSTURES["Balanced"])

    @staticmethod
    def _min_max_scale(values: List[float]) -> np.ndarray:
        arr = np.array(values, dtype=float)
        val_min, val_max = arr.min(), arr.max()
        if np.isclose(val_max, val_min):
            return np.ones_like(arr) * 0.5
        return (arr - val_min) / (val_max - val_min)

    def rank_candidates(
        self,
        candidates: List[CandidateCropAssessment],
        min_probability_threshold: float = 0.02,
    ) -> List[RankedCropResult]:
        """Filters hard constraints, normalizes indicators, computes S(c), and ranks crops."""
        # 1. Apply Hard Constraints
        feasible = [
            c for c in candidates
            if c.suitability_prob >= min_probability_threshold
            and c.soil_ph_compatible
            and c.water_compatible
        ]

        if not feasible:
            # Fallback to all candidates if hard constraints eliminate everything
            feasible = candidates

        # 2. Extract and Normalize Ranking Dimensions
        p_raw = [c.suitability_prob for c in feasible]
        l_raw = [c.conservative_yield for c in feasible]
        r_raw = [c.climate_risk_score for c in feasible]
        u_raw = [c.interval_width for c in feasible]
        y_exp_raw = [c.expected_yield for c in feasible]

        p_norm = self._min_max_scale(p_raw)
        l_norm = self._min_max_scale(l_raw)
        r_norm = np.array(r_raw)  # Already scaled in [0, 1]
        u_norm = self._min_max_scale(u_raw)

        # Baseline Rankings for Comparison
        prob_ranks = {
            c.crop: rank + 1
            for rank, c in enumerate(sorted(feasible, key=lambda x: x.suitability_prob, reverse=True))
        }
        yield_ranks = {
            c.crop: rank + 1
            for rank, c in enumerate(sorted(feasible, key=lambda x: x.expected_yield, reverse=True))
        }

        # 3. Compute Composite Score S(c)
        scores = []
        alpha = self.weights["alpha"]
        beta = self.weights["beta"]
        gamma = self.weights["gamma"]
        delta = self.weights["delta"]

        for i, cand in enumerate(feasible):
            score = (
                alpha * p_norm[i]
                + beta * l_norm[i]
                - gamma * r_norm[i]
                - delta * u_norm[i]
            )
            scores.append((score, cand))

        # Sort descending by decision score
        scores.sort(key=lambda item: item[0], reverse=True)

        # 4. Generate Structured Results & Explainability
        results = []
        for rank_idx, (score, cand) in enumerate(scores):
            rank = rank_idx + 1
            p_rank = prob_ranks[cand.crop]
            y_rank = yield_ranks[cand.crop]
            rank_change = p_rank - rank  # Positive means promoted, negative means demoted

            # Explain reasoning
            reasons = []
            if rank_change > 0:
                reasons.append(f"Promoted {rank_change} positions due to higher conservative yield ({round(cand.conservative_yield, 2)} t/ha) and lower climate risk.")
            elif rank_change < 0:
                reasons.append(f"Demoted {abs(rank_change)} positions due to higher climate sensitivity ({cand.risk_category} risk) or wide yield uncertainty.")
            else:
                reasons.append("Maintains top recommendation status balancing suitability and resilience.")

            explanation = " ".join(reasons)

            results.append(
                RankedCropResult(
                    rank=rank,
                    crop=cand.crop,
                    decision_score=round(float(score), 4),
                    suitability_prob=round(cand.suitability_prob, 4),
                    expected_yield=round(cand.expected_yield, 2),
                    conservative_yield=round(cand.conservative_yield, 2),
                    interval_width=round(cand.interval_width, 2),
                    climate_risk_score=round(cand.climate_risk_score, 3),
                    risk_category=cand.risk_category,
                    prob_rank=p_rank,
                    yield_rank=y_rank,
                    rank_change_vs_prob=rank_change,
                    explanation=explanation,
                )
            )

        return results

    def sensitivity_analysis(
        self, candidates: List[CandidateCropAssessment]
    ) -> Dict[str, List[RankedCropResult]]:
        """Evaluates ranking stability across Balanced, Risk-Averse, and Yield-Maximizing profiles."""
        sensitivity_results = {}
        for posture_name in self.POSTURES:
            engine = RiskAwareDecisionEngine(posture=posture_name)
            sensitivity_results[posture_name] = engine.rank_candidates(candidates)
        return sensitivity_results
