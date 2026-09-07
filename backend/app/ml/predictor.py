"""Inference execution engine for network intrusion prediction.
"""

from typing import Dict, List, Optional
from dataclasses import dataclass
import numpy as np
from app.core.logging import logger
from app.ml.model_loader import ModelLoader, ml_model_loader
from app.ml.preprocessor import TrafficPreprocessor
from app.schemas.common import AttackType
from app.schemas.network_log import NetworkTrafficInput


@dataclass
class PredictionResult:
    """Structured output from model inference."""
    predicted_class: AttackType
    confidence: float
    is_attack: bool
    probabilities: Dict[str, float]
    model_version: str
    is_fallback: bool


class MLPredictor:
    """Orchestrates feature extraction and ML model prediction."""

    def __init__(self, loader: Optional[ModelLoader] = None):
        self.loader = loader or ml_model_loader
        self.preprocessor = TrafficPreprocessor(scaler=self.loader.get_scaler())

    def predict(self, traffic: NetworkTrafficInput) -> PredictionResult:
        """Runs prediction on a single network traffic record."""
        features_vector, metadata = self.preprocessor.extract_features(traffic)
        model = self.loader.get_model()

        if model is not None:
            return self._predict_with_model(features_vector, metadata)
        else:
            return self._predict_with_heuristic_fallback(traffic, metadata)

    def predict_batch(self, events: List[NetworkTrafficInput]) -> List[PredictionResult]:
        """Runs prediction on a batch of network traffic records."""
        return [self.predict(event) for event in events]

    def _predict_with_model(self, features: np.ndarray, metadata: Dict) -> PredictionResult:
        """Invokes trained scikit-learn/compatible model for prediction."""
        model = self.loader.get_model()
        features_2d = np.array([features])

        try:
            # Predict class
            raw_pred = model.predict(features_2d)[0]
            # Predict probabilities if supported
            probabilities: Dict[str, float] = {}
            confidence = 0.85

            if hasattr(model, "predict_proba"):
                probs = model.predict_proba(features_2d)[0]
                classes = getattr(model, "classes_", [AttackType.BENIGN.value, AttackType.DOS.value, AttackType.PORT_SCAN.value])
                probabilities = {str(cls_name): float(prob) for cls_name, prob in zip(classes, probs)}
                confidence = float(np.max(probs))

            # Map raw prediction string/int to AttackType
            pred_str = str(raw_pred).upper()
            if "DOS" in pred_str or "DDOS" in pred_str:
                attack_type = AttackType.DOS
            elif "PORTSCAN" in pred_str or "SCAN" in pred_str:
                attack_type = AttackType.PORT_SCAN
            else:
                attack_type = AttackType.BENIGN

            is_attack = attack_type != AttackType.BENIGN

            return PredictionResult(
                predicted_class=attack_type,
                confidence=round(confidence, 4),
                is_attack=is_attack,
                probabilities=probabilities,
                model_version=self.loader.model_metadata.get("version", "1.0.0-trained"),
                is_fallback=False
            )
        except Exception as exc:
            logger.error(f"Error during ML model inference: {exc}. Falling back to heuristic.")
            # Fallback on unexpected runtime exception
            return self._predict_fallback_generic()

    def _predict_with_heuristic_fallback(self, traffic: NetworkTrafficInput, metadata: Dict) -> PredictionResult:
        """Heuristic decision engine for development/demonstration before model training.

        Detects standard indicators of DoS and PortScan attacks.
        """
        packet_rate = metadata.get("packet_rate", 0.0)
        byte_count = metadata.get("byte_count", 0)
        packet_count = metadata.get("packet_count", 1)
        flags = metadata.get("flags", "")
        dst_port = metadata.get("destination_port", 80)
        duration = metadata.get("flow_duration", 1.0)

        # 1. DoS Heuristics:
        # High packet rate (> 1500 pkts/s), massive packet count in short duration, or SYN flood pattern
        is_syn_flood = "SYN" in flags and "ACK" not in flags and packet_count > 50
        is_volumetric_dos = packet_rate > 1000 or (packet_count > 2000 and duration < 2.0)

        if is_syn_flood or is_volumetric_dos:
            confidence = 0.94 if is_syn_flood else 0.91
            return PredictionResult(
                predicted_class=AttackType.DOS,
                confidence=confidence,
                is_attack=True,
                probabilities={
                    AttackType.BENIGN.value: round(1.0 - confidence, 4),
                    AttackType.DOS.value: confidence,
                    AttackType.PORT_SCAN.value: 0.02
                },
                model_version="1.0.0-heuristic",
                is_fallback=True
            )

        # 2. PortScan Heuristics:
        # Scanning common sensitive ports with low packet counts (< 3 packets) and SYN-only flag
        is_scan_flag = "SYN" in flags and "ACK" not in flags and packet_count <= 4
        # Common scan ports or unusual ephemeral scanning
        unusual_port_scan = packet_count <= 2 and byte_count < 150 and (traffic.packet_rate > 10 or dst_port in [22, 23, 135, 139, 445, 1433, 3306, 3389, 8080])

        if is_scan_flag or unusual_port_scan:
            confidence = 0.88 if is_scan_flag else 0.82
            return PredictionResult(
                predicted_class=AttackType.PORT_SCAN,
                confidence=confidence,
                is_attack=True,
                probabilities={
                    AttackType.BENIGN.value: round(1.0 - confidence, 4),
                    AttackType.DOS.value: 0.04,
                    AttackType.PORT_SCAN.value: confidence
                },
                model_version="1.0.0-heuristic",
                is_fallback=True
            )

        # 3. Default: BENIGN Traffic
        confidence = 0.96
        return PredictionResult(
            predicted_class=AttackType.BENIGN,
            confidence=confidence,
            is_attack=False,
            probabilities={
                AttackType.BENIGN.value: confidence,
                AttackType.DOS.value: 0.02,
                AttackType.PORT_SCAN.value: 0.02
            },
            model_version="1.0.0-heuristic",
            is_fallback=True
        )

    def _predict_fallback_generic(self) -> PredictionResult:
        return PredictionResult(
            predicted_class=AttackType.BENIGN,
            confidence=0.90,
            is_attack=False,
            probabilities={
                AttackType.BENIGN.value: 0.90,
                AttackType.DOS.value: 0.05,
                AttackType.PORT_SCAN.value: 0.05
            },
            model_version="1.0.0-heuristic",
            is_fallback=True
        )
