"""Inference and Detection Engine for AI-NIDPS.

Defines the pluggable BaseDetectionEngine interface, the transparent RuleBasedDetector
(fallback for development/testing), and the MLModelDetector for future trained models.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
import numpy as np
from app.core.logging import logger
from app.core.normalizer import NormalizedEvent, LogNormalizer
from app.ml.feature_extractor import NetworkFeatureExtractor
from app.ml.model_loader import ModelLoader, ml_model_loader
from app.schemas.common import AttackType, DetectionClass, SeverityLevel
from app.schemas.network_log import NetworkTrafficInput


@dataclass
class PredictionResult:
    """Standardized detection result returned by the Detection Engine."""
    predicted_class: AttackType
    standard_class: DetectionClass
    confidence: float
    severity: SeverityLevel
    reason: str
    source_ip: str
    model_version: str
    is_attack: bool
    probabilities: Dict[str, float] = field(default_factory=dict)
    is_fallback: bool = False


class BaseDetectionEngine(ABC):
    """Abstract interface for all intrusion detection engines."""

    @abstractmethod
    def predict(
        self,
        feature_vector: np.ndarray,
        feature_dict: Dict[str, Any],
        event: NormalizedEvent
    ) -> PredictionResult:
        """Evaluates extracted features and returns a standardized PredictionResult."""
        pass

    @abstractmethod
    def get_metadata(self) -> Dict[str, Any]:
        """Returns model metadata (name, version, supported classes)."""
        pass


class RuleBasedDetector(BaseDetectionEngine):
    """Transparent rule-based fallback detector for development and testing.
    
    Explicitly evaluates flow indicators without claiming to be a neural network/ML model.
    Activated when no trained model artifact is found on disk.
    """

    def __init__(self, version: str = "1.0.0-rule-fallback"):
        self.version = version

    def get_metadata(self) -> Dict[str, Any]:
        return {
            "name": "RuleBasedDetector",
            "version": self.version,
            "is_fallback": True,
            "classes": ["NORMAL", "SCAN", "DOS"],
            "description": "Deterministic rule-based heuristics fallback for dev/test."
        }

    def predict(
        self,
        feature_vector: np.ndarray,
        feature_dict: Dict[str, Any],
        event: NormalizedEvent
    ) -> PredictionResult:
        scan_feat = feature_dict.get("scan_features", {})
        dos_feat = feature_dict.get("dos_features", {})

        scan_score = scan_feat.get("scan_heuristic_score", 0.0)
        dos_score = dos_feat.get("dos_heuristic_score", 0.0)

        # ----------------------------------------------------------------------
        # 1. Evaluate DoS indicators
        # ----------------------------------------------------------------------
        is_syn_flood = dos_feat.get("is_syn_flood_signature", False)
        is_volumetric = dos_feat.get("is_volumetric_spike", False)
        pkt_rate = dos_feat.get("packet_rate", 0.0)

        if is_syn_flood or is_volumetric or dos_score >= 0.70:
            confidence = 0.94 if is_syn_flood else (0.91 if is_volumetric else round(0.75 + dos_score * 0.2, 4))
            severity = SeverityLevel.CRITICAL if confidence > 0.90 else SeverityLevel.HIGH
            reason = (
                f"Denial of Service (DoS) detected: SYN flood signature={is_syn_flood}, "
                f"packet rate={pkt_rate:.1f} pkts/s, volumetric spike={is_volumetric}"
            )
            return PredictionResult(
                predicted_class=AttackType.DOS,
                standard_class=DetectionClass.DOS,
                confidence=confidence,
                severity=severity,
                reason=reason,
                source_ip=event.source_ip,
                model_version=self.version,
                is_attack=True,
                probabilities={
                    DetectionClass.NORMAL.value: round(1.0 - confidence, 4),
                    DetectionClass.DOS.value: confidence,
                    DetectionClass.SCAN.value: 0.01
                },
                is_fallback=True
            )

        # ----------------------------------------------------------------------
        # 2. Evaluate Network Scanning indicators
        # ----------------------------------------------------------------------
        is_syn_only = scan_feat.get("is_syn_only", False)
        is_scan_port = scan_feat.get("is_scan_target_port", False)
        is_low_pkts = scan_feat.get("is_low_packet_count", False)

        if (is_syn_only and is_low_pkts) or (is_scan_port and is_syn_only) or scan_score >= 0.55:
            confidence = 0.88 if (is_syn_only and is_scan_port) else (0.82 if is_syn_only else 0.76)
            severity = SeverityLevel.HIGH if confidence > 0.85 else SeverityLevel.MEDIUM
            reason = (
                f"Network scanning reconnaissance detected: target port={event.destination_port}, "
                f"SYN-only={is_syn_only}, packet count={event.packet_count}"
            )
            return PredictionResult(
                predicted_class=AttackType.PORT_SCAN,
                standard_class=DetectionClass.SCAN,
                confidence=confidence,
                severity=severity,
                reason=reason,
                source_ip=event.source_ip,
                model_version=self.version,
                is_attack=True,
                probabilities={
                    DetectionClass.NORMAL.value: round(1.0 - confidence, 4),
                    DetectionClass.DOS.value: 0.02,
                    DetectionClass.SCAN.value: confidence
                },
                is_fallback=True
            )

        # ----------------------------------------------------------------------
        # 3. Default: NORMAL / BENIGN Traffic
        # ----------------------------------------------------------------------
        confidence = 0.95
        return PredictionResult(
            predicted_class=AttackType.BENIGN,
            standard_class=DetectionClass.NORMAL,
            confidence=confidence,
            severity=SeverityLevel.LOW,
            reason=f"Standard network flow from {event.source_ip}:{event.source_port} classified as NORMAL",
            source_ip=event.source_ip,
            model_version=self.version,
            is_attack=False,
            probabilities={
                DetectionClass.NORMAL.value: confidence,
                DetectionClass.DOS.value: 0.03,
                DetectionClass.SCAN.value: 0.02
            },
            is_fallback=True
        )


class MLModelDetector(BaseDetectionEngine):
    """Execution engine for trained AI / ML models (scikit-learn, joblib, etc.).
    
    Loaded automatically when model artifact is uploaded to app/ml/saved_models/.
    """

    def __init__(self, model: Any, scaler: Optional[Any] = None, metadata: Optional[Dict] = None):
        self.model = model
        self.scaler = scaler
        self.metadata = metadata or {}
        self.version = self.metadata.get("version", "1.0.0-trained")

    def get_metadata(self) -> Dict[str, Any]:
        return {
            "name": type(self.model).__name__,
            "version": self.version,
            "is_fallback": False,
            "classes": ["NORMAL", "SCAN", "DOS"],
            "model_metadata": self.metadata
        }

    def predict(
        self,
        feature_vector: np.ndarray,
        feature_dict: Dict[str, Any],
        event: NormalizedEvent
    ) -> PredictionResult:
        try:
            vec = feature_vector
            if self.scaler is not None:
                try:
                    vec = self.scaler.transform([vec])[0]
                except Exception as sc_err:
                    logger.warning(f"Scaler transformation failed: {sc_err}")

            features_2d = np.array([vec])
            raw_pred = self.model.predict(features_2d)[0]

            probabilities: Dict[str, float] = {}
            confidence = 0.85

            if hasattr(self.model, "predict_proba"):
                probs = self.model.predict_proba(features_2d)[0]
                classes = getattr(self.model, "classes_", ["NORMAL", "DOS", "SCAN"])
                probabilities = {str(cls_name): float(p) for cls_name, p in zip(classes, probs)}
                confidence = float(np.max(probs))

            pred_str = str(raw_pred).upper()
            if "DOS" in pred_str or "DDOS" in pred_str:
                attack_type = AttackType.DOS
                standard_class = DetectionClass.DOS
                severity = SeverityLevel.CRITICAL if confidence > 0.90 else SeverityLevel.HIGH
                reason = f"Trained AI model identified DoS pattern with {confidence*100:.1f}% confidence."
            elif "SCAN" in pred_str or "PORTSCAN" in pred_str:
                attack_type = AttackType.PORT_SCAN
                standard_class = DetectionClass.SCAN
                severity = SeverityLevel.HIGH if confidence > 0.85 else SeverityLevel.MEDIUM
                reason = f"Trained AI model identified Port Scanning with {confidence*100:.1f}% confidence."
            else:
                attack_type = AttackType.BENIGN
                standard_class = DetectionClass.NORMAL
                severity = SeverityLevel.LOW
                reason = f"Trained AI model verified flow as NORMAL with {confidence*100:.1f}% confidence."

            is_attack = (standard_class != DetectionClass.NORMAL)

            return PredictionResult(
                predicted_class=attack_type,
                standard_class=standard_class,
                confidence=round(confidence, 4),
                severity=severity,
                reason=reason,
                source_ip=event.source_ip,
                model_version=self.version,
                is_attack=is_attack,
                probabilities=probabilities,
                is_fallback=False
            )
        except Exception as exc:
            logger.error(f"Error during AI model inference: {exc}. Safe fallback to rule detector.")
            # Fail safely: use RuleBasedDetector on exception
            return RuleBasedDetector().predict(feature_vector, feature_dict, event)


class MLPredictor:
    """Coordinates log normalization, feature extraction, and detection engine execution."""

    def __init__(self, loader: Optional[ModelLoader] = None):
        self.loader = loader or ml_model_loader
        self.rule_detector = RuleBasedDetector()
        self._ml_detector: Optional[MLModelDetector] = None

    def _get_active_engine(self) -> BaseDetectionEngine:
        model = self.loader.get_model()
        if model is not None:
            if self._ml_detector is None or self._ml_detector.model is not model:
                self._ml_detector = MLModelDetector(
                    model=model,
                    scaler=self.loader.get_scaler(),
                    metadata=self.loader.get_status()
                )
            return self._ml_detector
        return self.rule_detector

    def predict(self, raw_input: Union[NormalizedEvent, NetworkTrafficInput, Dict[str, Any], str]) -> PredictionResult:
        """Processes any supported input into NormalizedEvent, extracts features, and runs inference."""
        # 1. Normalize
        if isinstance(raw_input, NormalizedEvent):
            event = raw_input
        else:
            event = LogNormalizer.normalize(raw_input)

        # 2. Extract domain features
        feature_vector, feature_dict = NetworkFeatureExtractor.extract(event)

        # 3. Predict with active engine
        engine = self._get_active_engine()
        return engine.predict(feature_vector, feature_dict, event)

    def predict_batch(self, events: List[Any]) -> List[PredictionResult]:
        return [self.predict(e) for e in events]
