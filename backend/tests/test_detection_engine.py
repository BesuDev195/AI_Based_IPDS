"""Tests for Detection Engine and standardized results.
"""

from app.core.normalizer import NormalizedEvent
from app.ml.predictor import MLPredictor, RuleBasedDetector
from app.schemas.common import DetectionClass, AttackType, SeverityLevel


def test_standardized_normal_result():
    predictor = MLPredictor()
    normal_event = NormalizedEvent(
        source_ip="192.168.1.100",
        destination_ip="10.0.0.1",
        source_port=51234,
        destination_port=443,
        protocol="TCP",
        flow_duration=3.0,
        packet_count=15,
        byte_count=3000,
        tcp_flags="ACK"
    )
    res = predictor.predict(normal_event)
    assert res.standard_class == DetectionClass.NORMAL
    assert res.is_attack is False
    assert res.confidence >= 0.80
    assert res.severity == SeverityLevel.LOW
    assert res.source_ip == "192.168.1.100"
    assert "NORMAL" in res.reason or "normal" in res.reason.lower()
    assert res.model_version != ""





def test_standardized_dos_result():
    predictor = MLPredictor()
    dos_event = NormalizedEvent(
        source_ip="198.51.100.33",
        destination_ip="10.0.0.1",
        source_port=49999,
        destination_port=80,
        protocol="TCP",
        flow_duration=0.3,
        packet_count=4000,
        byte_count=240000,
        tcp_flags="SYN",
        packet_rate=13333.0
    )
    res = predictor.predict(dos_event)
    assert res.standard_class == DetectionClass.DOS
    assert res.is_attack is True
    assert res.confidence >= 0.85
    assert res.severity in (SeverityLevel.HIGH, SeverityLevel.CRITICAL)
    assert res.source_ip == "198.51.100.33"
    assert "dos" in res.reason.lower()
