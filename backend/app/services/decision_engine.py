"""Decision Engine for AI-NIDPS.

Evaluates intrusion detection outputs against system security policies and thresholds
to determine whether an event should:
1. Only be logged (LOG_ONLY)
2. Generate a security incident alert (ALERT)
3. Request automated firewall IP mitigation (REQUEST_BLOCK)
"""

from dataclasses import dataclass
from enum import Enum
from typing import Optional
from app.config import settings
from app.core.logging import logger
from app.core.security import is_whitelisted_ip
from app.ml.predictor import PredictionResult
from app.schemas.common import DetectionClass, SeverityLevel


class SecurityAction(str, Enum):
    """Enforcement decisions determined by the Decision Engine."""
    LOG_ONLY = "LOG_ONLY"
    ALERT = "ALERT"
    REQUEST_BLOCK = "REQUEST_BLOCK"


@dataclass
class MitigationDecision:
    """Structured enforcement decision returned by DecisionEngine."""
    action: SecurityAction
    reason: str
    should_alert: bool
    should_block: bool
    block_duration_minutes: int
    severity: Optional[SeverityLevel]


class DecisionEngine:
    """Configurable decision policy evaluator with fail-safe protections."""

    def __init__(
        self,
        alert_threshold: Optional[float] = None,
        block_threshold: Optional[float] = None,
        auto_prevent: Optional[bool] = None,
        default_block_duration: Optional[int] = None
    ):
        self.alert_threshold = alert_threshold if alert_threshold is not None else settings.ALERT_CONFIDENCE_THRESHOLD
        self.block_threshold = block_threshold if block_threshold is not None else settings.BLOCK_CONFIDENCE_THRESHOLD
        self.auto_prevent = auto_prevent if auto_prevent is not None else settings.AUTO_PREVENTION_ENABLED
        self.default_block_duration = default_block_duration if default_block_duration is not None else settings.DEFAULT_BLOCK_DURATION_MINUTES

    def evaluate(
        self,
        prediction: PredictionResult,
        auto_prevent_override: Optional[bool] = None
    ) -> MitigationDecision:
        """Evaluates detection result against security policies."""
        try:
            source_ip = prediction.source_ip

            # ------------------------------------------------------------------
            # Safeguard 1: Whitelist Protection (never block localhost / internal)
            # ------------------------------------------------------------------
            if is_whitelisted_ip(source_ip):
                return MitigationDecision(
                    action=SecurityAction.LOG_ONLY,
                    reason=f"Whitelisted IP address {source_ip} is exempt from mitigation.",
                    should_alert=False,
                    should_block=False,
                    block_duration_minutes=0,
                    severity=SeverityLevel.LOW
                )

            # ------------------------------------------------------------------
            # Safeguard 2: Normal Traffic
            # ------------------------------------------------------------------
            if not prediction.is_attack or prediction.standard_class == DetectionClass.NORMAL:
                return MitigationDecision(
                    action=SecurityAction.LOG_ONLY,
                    reason=f"Traffic verified as NORMAL from {source_ip}.",
                    should_alert=False,
                    should_block=False,
                    block_duration_minutes=0,
                    severity=SeverityLevel.LOW
                )

            # ------------------------------------------------------------------
            # Safeguard 3: Attack Confidence Thresholds
            # ------------------------------------------------------------------
            if prediction.confidence < self.alert_threshold:
                return MitigationDecision(
                    action=SecurityAction.LOG_ONLY,
                    reason=(
                        f"{prediction.standard_class.value} detected with sub-threshold confidence "
                        f"({prediction.confidence:.2f} < {self.alert_threshold:.2f}). Logged for audit."
                    ),
                    should_alert=False,
                    should_block=False,
                    block_duration_minutes=0,
                    severity=SeverityLevel.LOW
                )

            # Determine whether auto-blocking is allowed
            effective_auto_prevent = (
                auto_prevent_override if auto_prevent_override is not None else self.auto_prevent
            )

            # Check if block confidence threshold is met
            meets_block_threshold = (prediction.confidence >= self.block_threshold)

            if effective_auto_prevent and meets_block_threshold:
                reason = (
                    f"High-confidence {prediction.standard_class.value} intrusion detected "
                    f"({prediction.confidence*100:.1f}% >= threshold {self.block_threshold*100:.1f}%). "
                    f"Auto-prevention block rule queued."
                )
                return MitigationDecision(
                    action=SecurityAction.REQUEST_BLOCK,
                    reason=reason,
                    should_alert=True,
                    should_block=True,
                    block_duration_minutes=self.default_block_duration,
                    severity=prediction.severity
                )

            # Alert-only escalation (auto-prevention disabled or below block threshold)
            reason = (
                f"{prediction.standard_class.value} intrusion alert generated "
                f"({prediction.confidence*100:.1f}% confidence)."
            )
            return MitigationDecision(
                action=SecurityAction.ALERT,
                reason=reason,
                should_alert=True,
                should_block=False,
                block_duration_minutes=0,
                severity=prediction.severity
            )

        except Exception as exc:
            # ------------------------------------------------------------------
            # Safeguard 4: Fail-Safe Handling (Never block on evaluation failure)
            # ------------------------------------------------------------------
            logger.error(f"DecisionEngine evaluation error: {exc}. Safe fallback to LOG_ONLY.")
            return MitigationDecision(
                action=SecurityAction.LOG_ONLY,
                reason="Fail-safe: Evaluation failed; logged safely without automated blocking.",
                should_alert=False,
                should_block=False,
                block_duration_minutes=0,
                severity=SeverityLevel.LOW
            )


# Global singleton instance
decision_engine = DecisionEngine()
