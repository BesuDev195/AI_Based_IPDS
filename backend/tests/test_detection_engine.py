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


def test_standardized_scan_result():
    predictor = MLPredictor()
    scan_event = NormalizedEvent(
        source_ip="203.0.113.77",
        destination_ip="10.0.0.1",
        source_port=60001,
        destination_port=22,
        protocol="TCP",
        flow_duration=0.03,
        packet_count=1,
        byte_count=44,
        tcp_flags="SYN"
    )
    res = predictor.predict(scan_event)
    assert res.standard_class == DetectionClass.SCAN
    assert res.is_attack is True
    assert res.confidence >= 0.75
    assert res.severity in (SeverityLevel.MEDIUM, SeverityLevel.HIGH)
    assert res.source_ip == "203.0.113.77"
    assert "scanning" in res.reason.lower() or "port" in res.reason.lower()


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
