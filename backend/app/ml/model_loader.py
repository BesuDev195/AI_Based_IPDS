"""Model Loader module for loading serialized ML artifacts or activating fallback simulation.
"""

import os
from typing import Any, Optional, Dict
import joblib
from app.config import settings
from app.core.logging import logger


class ModelLoader:
    """Singleton-friendly loader for ML model and scaler artifacts."""

    def __init__(self):
        self.model: Optional[Any] = None
        self.scaler: Optional[Any] = None
        self.model_metadata: Dict[str, Any] = {
            "loaded": False,
            "version": "1.0.0-fallback",
            "is_fallback": True,
            "model_type": "HeuristicSimulator",
            "classes": ["BENIGN", "DoS", "PortScan"],
            "model_path": settings.ML_MODEL_PATH,
        }

    def load(self) -> None:
        """Attempts to load the trained model and optional scaler from disk."""
        model_path = settings.ML_MODEL_PATH
        scaler_path = settings.ML_SCALER_PATH

        if os.path.exists(model_path):
            try:
                logger.info(f"Loading trained ML model from: {model_path}")
                self.model = joblib.load(model_path)
                self.model_metadata["loaded"] = True
                self.model_metadata["is_fallback"] = False
                self.model_metadata["version"] = "1.0.0-trained"
                self.model_metadata["model_type"] = type(self.model).__name__
                logger.info(f"Trained model '{type(self.model).__name__}' loaded successfully.")
            except Exception as exc:
                logger.error(f"Failed to load model file at {model_path}: {exc}. Activating fallback.")
                self.model = None
                self.model_metadata["is_fallback"] = True
        else:
            logger.warning(
                f"No trained model found at '{model_path}'. "
                "AI-NIDPS will run using realistic heuristic inference fallback. "
                "Place your trained model in 'app/ml/saved_models/' when ready."
            )
            self.model = None
            self.model_metadata["is_fallback"] = True

        # Attempt to load scaler if available
        if os.path.exists(scaler_path):
            try:
                self.scaler = joblib.load(scaler_path)
                logger.info(f"Feature scaler loaded from {scaler_path}")
            except Exception as exc:
                logger.warning(f"Could not load feature scaler: {exc}")
                self.scaler = None
        else:
            self.scaler = None

    def get_model(self) -> Optional[Any]:
        return self.model

    def get_scaler(self) -> Optional[Any]:
        return self.scaler

    def get_status(self) -> Dict[str, Any]:
        return self.model_metadata


# Global model loader instance
ml_model_loader = ModelLoader()
