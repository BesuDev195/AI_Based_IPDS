"""Tests for Decision Engine security policy and threshold evaluation.
"""

from app.ml.predictor import PredictionResult
from app.schemas.common import AttackType, DetectionClass, SeverityLevel
from app.services.decision_engine import DecisionEngine, SecurityAction


def test_whitelist_protection():
    engine = DecisionEngine(auto_prevent=True)
    pred = PredictionResult(
        predicted_class=AttackType.DOS,
        standard_class=DetectionClass.DOS,
        confidence=0.99,
        severity=SeverityLevel.CRITICAL,
        reason="DoS detected",
        source_ip="127.0.0.1",
        model_version="test",
        is_attack=True
    )
    decision = engine.evaluate(pred)
    assert decision.action == SecurityAction.LOG_ONLY
    assert decision.should_block is False
    assert decision.should_alert is False
    assert "whitelist" in decision.reason.lower()


def test_normal_traffic_log_only():
    engine = DecisionEngine(auto_prevent=True)
    pred = PredictionResult(
        predicted_class=AttackType.BENIGN,
        standard_class=DetectionClass.NORMAL,
        confidence=0.95,
        severity=SeverityLevel.LOW,
        reason="Normal traffic",
        source_ip="192.168.1.10",
        model_version="test",
        is_attack=False
    )
    decision = engine.evaluate(pred)
    assert decision.action == SecurityAction.LOG_ONLY
    assert decision.should_block is False


def test_alert_only_when_auto_prevent_disabled():
    engine = DecisionEngine(auto_prevent=False, alert_threshold=0.50, block_threshold=0.80)
    pred = PredictionResult(
        predicted_class=AttackType.PORT_SCAN,
        standard_class=DetectionClass.SCAN,
        confidence=0.88,
        severity=SeverityLevel.HIGH,
        reason="Scan detected",
        source_ip="203.0.113.55",
        model_version="test",
        is_attack=True
    )
    decision = engine.evaluate(pred)
    assert decision.action == SecurityAction.ALERT
    assert decision.should_alert is True
    assert decision.should_block is False


def test_request_block_when_auto_prevent_enabled():
    engine = DecisionEngine(auto_prevent=True, alert_threshold=0.50, block_threshold=0.80)
    pred = PredictionResult(
        predicted_class=AttackType.DOS,
        standard_class=DetectionClass.DOS,
        confidence=0.92,
        severity=SeverityLevel.CRITICAL,
        reason="High confidence DoS",
        source_ip="198.51.100.44",
        model_version="test",
        is_attack=True
    )
    decision = engine.evaluate(pred)
    assert decision.action == SecurityAction.REQUEST_BLOCK
    assert decision.should_alert is True
    assert decision.should_block is True
    assert decision.block_duration_minutes > 0
