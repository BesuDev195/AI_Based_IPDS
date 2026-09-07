"""Intrusion Detection Service orchestrating preprocessing, ML prediction,

logging, alert generation, and automated prevention escalation.
"""

from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.core.logging import logger
from app.models.alert import Alert
from app.models.network_log import NetworkLog
from app.ml.predictor import MLPredictor, PredictionResult
from app.services.prevention_service import PreventionService, get_prevention_service
from app.schemas.common import AttackType, ActionTaken, SeverityLevel
from app.schemas.detection import DetectionResponse, BatchDetectionResponse
from app.schemas.network_log import NetworkTrafficInput


class DetectionService:
    """End-to-end intrusion detection and prevention coordination service."""

    def __init__(
        self,
        predictor: Optional[MLPredictor] = None,
        prevention_service: Optional[PreventionService] = None
    ):
        self.predictor = predictor or MLPredictor()
        self.prevention_service = prevention_service or get_prevention_service()

    async def analyze_event(
        self,
        session: AsyncSession,
        traffic: NetworkTrafficInput,
        auto_prevent: Optional[bool] = None
    ) -> DetectionResponse:
        """Processes a single network event through the AI-NIDPS pipeline."""
        # 1. ML Feature Extraction and Inference
        prediction_result: PredictionResult = self.predictor.predict(traffic)
        _, feature_dict = self.predictor.preprocessor.extract_features(traffic)

        # 2. Persist raw/processed network log to database
        network_log = NetworkLog(
            source_ip=traffic.source_ip,
            destination_ip=traffic.destination_ip,
            source_port=traffic.source_port,
            destination_port=traffic.destination_port,
            protocol=traffic.protocol.value if hasattr(traffic.protocol, "value") else str(traffic.protocol),
            flow_duration=traffic.flow_duration,
            packet_count=traffic.packet_count,
            byte_count=traffic.byte_count,
            tcp_flags=traffic.tcp_flags,
            raw_features=feature_dict,
            prediction=prediction_result.predicted_class.value,
            confidence=prediction_result.confidence,
            is_attack=prediction_result.is_attack,
        )
        session.add(network_log)
        await session.flush()  # assign network_log.id

        action_taken = ActionTaken.NONE
        severity: Optional[SeverityLevel] = None
        alert_id: Optional[int] = None
        blocked_id: Optional[int] = None

        # 3. If Attack Detected, escalate to Alert & Prevention
        if prediction_result.is_attack:
            # Map severity based on attack type
            if prediction_result.predicted_class == AttackType.DOS:
                severity = SeverityLevel.CRITICAL if prediction_result.confidence > 0.90 else SeverityLevel.HIGH
            elif prediction_result.predicted_class == AttackType.PORT_SCAN:
                severity = SeverityLevel.HIGH if prediction_result.confidence > 0.85 else SeverityLevel.MEDIUM
            else:
                severity = SeverityLevel.MEDIUM

            # Determine whether auto-blocking should trigger
            should_auto_prevent = (
                auto_prevent if auto_prevent is not None else settings.AUTO_PREVENTION_ENABLED
            )
            meets_threshold = (
                prediction_result.confidence >= settings.DETECTION_CONFIDENCE_THRESHOLD
            )

            if should_auto_prevent and meets_threshold:
                # Trigger IP blocking via PreventionService
                reason = (
                    f"Automated block: {prediction_result.predicted_class.value} detected "
                    f"with {prediction_result.confidence * 100:.1f}% confidence"
                )
                blocked_record, _ = await self.prevention_service.block_ip(
                    session=session,
                    ip_address=traffic.source_ip,
                    reason=reason,
                    attack_type=prediction_result.predicted_class,
                    duration_minutes=settings.DEFAULT_BLOCK_DURATION_MINUTES,
                    auto_blocked=True
                )
                action_taken = ActionTaken.BLOCKED
                blocked_id = blocked_record.id
            else:
                action_taken = ActionTaken.ALERT_ONLY

            # Create Security Alert record
            alert = Alert(
                network_log_id=network_log.id,
                source_ip=traffic.source_ip,
                destination_ip=traffic.destination_ip,
                attack_type=prediction_result.predicted_class.value,
                severity=severity.value,
                confidence=prediction_result.confidence,
                action_taken=action_taken.value,
                is_resolved=False,
                description=(
                    f"{prediction_result.predicted_class.value} detected from {traffic.source_ip} "
                    f"targeting port {traffic.destination_port}."
                )
            )
            session.add(alert)
            await session.flush()
            alert_id = alert.id

        await session.commit()
        await session.refresh(network_log)

        # Message formulation
        if action_taken == ActionTaken.BLOCKED:
            msg = f"Attack '{prediction_result.predicted_class.value}' detected. Source IP {traffic.source_ip} was blocked."
        elif action_taken == ActionTaken.ALERT_ONLY:
            msg = f"Attack '{prediction_result.predicted_class.value}' detected. Alert #{alert_id} generated."
        else:
            msg = f"Normal traffic from {traffic.source_ip} verified as BENIGN."

        return DetectionResponse(
            log_id=network_log.id,
            source_ip=traffic.source_ip,
            destination_ip=traffic.destination_ip,
            prediction=prediction_result.predicted_class,
            is_attack=prediction_result.is_attack,
            confidence=prediction_result.confidence,
            probabilities=prediction_result.probabilities,
            severity=severity,
            action_taken=action_taken,
            alert_id=alert_id,
            blocked_id=blocked_id,
            message=msg
        )

    async def analyze_batch(
        self,
        session: AsyncSession,
        events: List[NetworkTrafficInput],
        auto_prevent: Optional[bool] = None
    ) -> BatchDetectionResponse:
        """Processes a batch of traffic logs sequentially."""
        results: List[DetectionResponse] = []
        attacks_detected = 0
        benign_count = 0
        actions_summary = {
            ActionTaken.NONE.value: 0,
            ActionTaken.ALERT_ONLY.value: 0,
            ActionTaken.BLOCKED.value: 0,
        }

        for event in events:
            res = await self.analyze_event(session, event, auto_prevent=auto_prevent)
            results.append(res)
            if res.is_attack:
                attacks_detected += 1
            else:
                benign_count += 1
            actions_summary[res.action_taken.value] = actions_summary.get(res.action_taken.value, 0) + 1

        return BatchDetectionResponse(
            total_processed=len(events),
            attacks_detected=attacks_detected,
            benign_count=benign_count,
            actions_taken=actions_summary,
            results=results
        )


_detection_service_instance: Optional[DetectionService] = None


def get_detection_service() -> DetectionService:
    """Dependency provider for DetectionService singleton."""
    global _detection_service_instance
    if _detection_service_instance is None:
        _detection_service_instance = DetectionService()
    return _detection_service_instance
