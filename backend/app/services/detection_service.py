"""Intrusion Detection Service orchestrating normalization, feature extraction,
ML prediction, decision engine evaluation, database persistence, and mitigation commands.
"""

from typing import List, Optional, Union, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings
from app.core.logging import logger
from app.core.normalizer import LogNormalizer, NormalizedEvent
from app.models.alert import Alert
from app.models.network_log import NetworkLog
from app.ml.feature_extractor import NetworkFeatureExtractor
from app.ml.predictor import MLPredictor, PredictionResult
from app.services.decision_engine import DecisionEngine, SecurityAction, MitigationDecision, decision_engine
from app.services.prevention_service import PreventionService, get_prevention_service
from app.schemas.common import AttackType, DetectionClass, ActionTaken, SeverityLevel
from app.schemas.detection import DetectionResponse, BatchDetectionResponse
from app.schemas.network_log import NetworkTrafficInput


class DetectionService:
    """End-to-end intrusion detection and prevention coordination service."""

    def __init__(
        self,
        predictor: Optional[MLPredictor] = None,
        prevention_service: Optional[PreventionService] = None,
        engine: Optional[DecisionEngine] = None
    ):
        self.predictor = predictor or MLPredictor()
        self.prevention_service = prevention_service or get_prevention_service()
        self.decision_engine = engine or decision_engine

    async def analyze_event(
        self,
        session: AsyncSession,
        traffic: Union[NetworkTrafficInput, Dict[str, Any], str],
        auto_prevent: Optional[bool] = None,
        agent_id: Optional[int] = None
    ) -> DetectionResponse:
        """Processes a single network event through the full AI-IPDS pipeline:

        1. Normalize raw input -> NormalizedEvent
        2. Feature Extraction (Scanning & DoS specific)
        3. Inference -> Standardized PredictionResult (NORMAL, SCAN, DOS)
        4. Decision Engine -> Evaluate policy (LOG_ONLY, ALERT, REQUEST_BLOCK)
        5. Persist NetworkLog, Alert, and PreventionCommand in Supabase
        6. Return standardized DetectionResponse
        """
        # 1. Normalization
        event: NormalizedEvent = LogNormalizer.normalize(traffic)

        # 2. Feature Extraction
        feature_vector, feature_dict = NetworkFeatureExtractor.extract(event)

        # 3. ML / Rule-based Detection
        prediction_result: PredictionResult = self.predictor.predict(event)

        # 4. Decision Engine Evaluation
        decision: MitigationDecision = self.decision_engine.evaluate(
            prediction=prediction_result,
            auto_prevent_override=auto_prevent
        )

        # 5. Persist NetworkLog in database
        network_log = NetworkLog(
            agent_id=agent_id,
            source_ip=event.source_ip,
            destination_ip=event.destination_ip,
            source_port=event.source_port,
            destination_port=event.destination_port,
            protocol=event.protocol,
            flow_duration=event.flow_duration,
            packet_count=event.packet_count,
            byte_count=event.byte_count,
            tcp_flags=event.tcp_flags,
            raw_log=event.raw_log,
            raw_features=feature_dict,
            prediction=prediction_result.predicted_class.value,
            confidence=prediction_result.confidence,
            is_attack=prediction_result.is_attack,
        )
        session.add(network_log)
        await session.flush()  # assign network_log.id

        action_taken = ActionTaken.NONE
        alert_id: Optional[int] = None
        blocked_id: Optional[int] = None
        command_id: Optional[int] = None

        # 6. Action Execution based on Decision Engine
        if decision.action == SecurityAction.REQUEST_BLOCK:
            # Create Security Alert
            alert = Alert(
                network_log_id=network_log.id,
                source_ip=event.source_ip,
                destination_ip=event.destination_ip,
                attack_type=prediction_result.predicted_class.value,
                severity=decision.severity.value if decision.severity else SeverityLevel.HIGH.value,
                confidence=prediction_result.confidence,
                action_taken=ActionTaken.BLOCKED.value,
                is_resolved=False,
                description=f"{prediction_result.reason}. Firewall block rule dispatched to IPDS Agent."
            )
            session.add(alert)
            await session.flush()
            alert_id = alert.id

            # Dispatch Prevention Command to Agent
            blocked_record, cmd = await self.prevention_service.block_ip(
                session=session,
                ip_address=event.source_ip,
                reason=decision.reason,
                attack_type=prediction_result.predicted_class,
                duration_minutes=decision.block_duration_minutes,
                auto_blocked=True,
                agent_id=agent_id,
                alert_id=alert_id
            )
            action_taken = ActionTaken.BLOCKED
            blocked_id = blocked_record.id
            command_id = cmd.id

        elif decision.action == SecurityAction.ALERT:
            # Create Security Alert (no block command dispatched)
            alert = Alert(
                network_log_id=network_log.id,
                source_ip=event.source_ip,
                destination_ip=event.destination_ip,
                attack_type=prediction_result.predicted_class.value,
                severity=decision.severity.value if decision.severity else SeverityLevel.MEDIUM.value,
                confidence=prediction_result.confidence,
                action_taken=ActionTaken.ALERT_ONLY.value,
                is_resolved=False,
                description=f"{prediction_result.reason}. Alert generated."
            )
            session.add(alert)
            await session.flush()
            alert_id = alert.id
            action_taken = ActionTaken.ALERT_ONLY

        else:
            action_taken = ActionTaken.NONE

        await session.commit()
        await session.refresh(network_log)

        # Message formulation
        if action_taken == ActionTaken.BLOCKED:
            msg = f"Attack '{prediction_result.standard_class.value}' detected. Mitigation command #{command_id} queued for target server agent."
        elif action_taken == ActionTaken.ALERT_ONLY:
            msg = f"Attack '{prediction_result.standard_class.value}' detected. Alert #{alert_id} generated."
        else:
            msg = f"Normal traffic from {event.source_ip} verified as NORMAL."

        return DetectionResponse(
            log_id=network_log.id,
            source_ip=event.source_ip,
            destination_ip=event.destination_ip,
            prediction=prediction_result.predicted_class,
            standard_class=prediction_result.standard_class,
            is_attack=prediction_result.is_attack,
            confidence=prediction_result.confidence,
            probabilities=prediction_result.probabilities,
            severity=decision.severity if prediction_result.is_attack else SeverityLevel.LOW,
            action_taken=action_taken,
            alert_id=alert_id,
            blocked_id=blocked_id,
            command_id=command_id,
            agent_id=agent_id,
            reason=prediction_result.reason,
            model_version=prediction_result.model_version,
            message=msg
        )

    async def analyze_batch(
        self,
        session: AsyncSession,
        events: List[Union[NetworkTrafficInput, Dict[str, Any], str]],
        auto_prevent: Optional[bool] = None,
        agent_id: Optional[int] = None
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
            res = await self.analyze_event(
                session=session,
                traffic=event,
                auto_prevent=auto_prevent,
                agent_id=agent_id
            )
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
