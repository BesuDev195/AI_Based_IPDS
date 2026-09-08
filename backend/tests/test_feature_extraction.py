"""Tests for Scan and DoS Feature Extraction.
"""

from app.core.normalizer import NormalizedEvent
from app.ml.feature_extractor import NetworkFeatureExtractor


def test_scanning_features_extraction():
    # Stealthy SYN scan event on SSH port 22
    scan_event = NormalizedEvent(
        source_ip="203.0.113.5",
        destination_ip="10.0.0.1",
        source_port=52341,
        destination_port=22,
        protocol="TCP",
        flow_duration=0.02,
        packet_count=1,
        byte_count=44,
        tcp_flags="SYN"
    )
    vector, feat_dict = NetworkFeatureExtractor.extract(scan_event)
    scan_feat = feat_dict["scan_features"]

    assert scan_feat["is_syn_only"] is True
    assert scan_feat["is_scan_target_port"] is True
    assert scan_feat["is_low_packet_count"] is True
    assert scan_feat["scan_heuristic_score"] >= 0.60
    assert len(vector) > 0


def test_dos_features_extraction():
    # Volumetric DoS flood event
    dos_event = NormalizedEvent(
        source_ip="198.51.100.8",
        destination_ip="10.0.0.1",
        source_port=44123,
        destination_port=80,
        protocol="TCP",
        flow_duration=0.2,
        packet_count=3500,
        byte_count=210000,
        tcp_flags="SYN",
        packet_rate=17500.0,
        byte_rate=1050000.0
    )
    vector, feat_dict = NetworkFeatureExtractor.extract(dos_event)
    dos_feat = feat_dict["dos_features"]

    assert dos_feat["is_syn_flood_signature"] is True
    assert dos_feat["is_volumetric_spike"] is True
    assert dos_feat["packet_rate"] >= 1000.0
    assert dos_feat["dos_heuristic_score"] >= 0.70
    assert len(vector) > 0
