"""Prepare model artifacts at deploy/build time.

Loads models/*.joblib with the installed scikit-learn/numpy; if they are
incompatible, retrains and saves them. Run this in the build step (e.g. Render
Build Command) so cold starts only *load* models instead of retraining them.

Usage (from the repo root):
    python scripts/build_models.py
"""

from pathlib import Path
import sys
import time

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

import src  # noqa: E402,F401  (registers the AgroIntel package alias)
from AgroIntel.src.models.artifact_manager import load_or_build_artifacts  # noqa: E402


def main() -> None:
    start = time.time()
    crop_engine, calibrator, _, _ = load_or_build_artifacts()
    print(
        f"[AgroIntel] Model artifacts ready in {time.time() - start:.1f}s "
        f"(classifier: {type(crop_engine).__name__}, calibrator: {type(calibrator).__name__})",
        flush=True,
    )


if __name__ == "__main__":
    main()
