"""Feature Extraction Module for AI-NIDPS.

Extracts domain-specific feature metrics strictly tailored for:
1. Network Scanning detection
2. Denial of Service (DoS / DDoS) detection

Completely independent of the underlying machine learning model or architecture.
"""

from typing import Dict, Any, Tuple, List
import numpy as np
from app.core.normalizer import NormalizedEvent

# Standard ordered feature vector names for downstream models
ORDERED_FEATURE_NAMES: List[str] = [
    "source_port",
    "destination_port",
    "protocol_num",
    "flow_duration",
    "packet_count",
    "byte_count",
    "bytes_per_packet",
    "packet_rate",
    "byte_rate",
    "is_syn_only",
    "is_scan_target_port",
    "is_low_packet_count",
    "is_syn_flood_signature",
    "is_volumetric_spike",
]

COMMON_SCAN_PORTS = {
    21, 22, 23, 25, 53, 80, 110, 135, 139, 143, 443, 445,
    993, 995, 1433, 1521, 3306, 3389, 5432, 5900, 8000, 8080, 8443
}


class NetworkFeatureExtractor:
    """Extracts features focused specifically on Network Scanning and DoS patterns."""

    @classmethod
    def extract(cls, event: NormalizedEvent) -> Tuple[np.ndarray, Dict[str, Any]]:
        """Extracts numerical vector and categorized feature dictionary from a normalized event."""
        duration = max(event.flow_duration, 0.0001)
        pkt_count = max(event.packet_count, 1)
        byte_count = max(event.byte_count, 0)
        bytes_per_pkt = byte_count / pkt_count
        pkt_rate = event.packet_rate if event.packet_rate > 0 else (pkt_count / duration)
        byte_rate = event.byte_rate if event.byte_rate > 0 else (byte_count / duration)

        flags = (event.tcp_flags or "").upper()
        has_syn = "SYN" in flags or "S" in flags
        has_ack = "ACK" in flags or "A" in flags
        has_fin = "FIN" in flags or "F" in flags
        has_rst = "RST" in flags or "R" in flags

        # ----------------------------------------------------------------------
        # 1. Network Scanning Specific Features
        # ----------------------------------------------------------------------
        is_syn_only = 1.0 if (has_syn and not has_ack and not has_fin and not has_rst) else 0.0
        is_scan_target_port = 1.0 if event.destination_port in COMMON_SCAN_PORTS else 0.0
        is_low_packet_count = 1.0 if pkt_count <= 4 else 0.0
        is_tiny_payload = 1.0 if byte_count <= 180 else 0.0

        # Scan heuristic score calculation (independent indicator)
        scan_signals = [
            is_syn_only * 0.40,
            is_scan_target_port * 0.25,
            is_low_packet_count * 0.20,
            is_tiny_payload * 0.15,
        ]
        scan_score = round(float(sum(scan_signals)), 4)

        scan_features = {
            "is_syn_only": bool(is_syn_only),
            "is_scan_target_port": bool(is_scan_target_port),
            "is_low_packet_count": bool(is_low_packet_count),
            "is_tiny_payload": bool(is_tiny_payload),
            "scan_heuristic_score": scan_score,
        }

        # ----------------------------------------------------------------------
        # 2. DoS / DDoS Specific Features
        # ----------------------------------------------------------------------
        is_syn_flood_signature = 1.0 if (has_syn and not has_ack and pkt_count > 50) else 0.0
        is_volumetric_spike = 1.0 if (pkt_rate > 1000.0 or (pkt_count > 2000 and duration < 2.0)) else 0.0
        is_high_byte_rate = 1.0 if byte_rate > 500_000.0 else 0.0  # > 500 KB/s in single flow

        # DoS heuristic score calculation (independent indicator)
        dos_signals = [
            is_syn_flood_signature * 0.50,
            is_volumetric_spike * 0.35,
            is_high_byte_rate * 0.15,
        ]
        dos_score = round(float(min(sum(dos_signals), 1.0)), 4)

        dos_features = {
            "packet_rate": round(pkt_rate, 2),
            "byte_rate": round(byte_rate, 2),
            "bytes_per_packet": round(bytes_per_pkt, 2),
            "is_syn_flood_signature": bool(is_syn_flood_signature),
            "is_volumetric_spike": bool(is_volumetric_spike),
            "is_high_byte_rate": bool(is_high_byte_rate),
            "dos_heuristic_score": dos_score,
        }

        # ----------------------------------------------------------------------
        # Unified Feature Dictionary & Flat Array
        # ----------------------------------------------------------------------
        proto_map = {"TCP": 0.0, "UDP": 1.0, "ICMP": 2.0}
        proto_num = proto_map.get(event.protocol.upper(), 3.0)

        feature_dict = {
            "source_ip": event.source_ip,
            "destination_ip": event.destination_ip,
            "source_port": event.source_port,
            "destination_port": event.destination_port,
            "protocol": event.protocol,
            "flow_duration": duration,
            "packet_count": pkt_count,
            "byte_count": byte_count,
            "scan_features": scan_features,
            "dos_features": dos_features,
        }

        raw_vector = [
            float(event.source_port),
            float(event.destination_port),
            proto_num,
            float(duration),
            float(pkt_count),
            float(byte_count),
            float(bytes_per_pkt),
            float(pkt_rate),
            float(byte_rate),
            is_syn_only,
            is_scan_target_port,
            is_low_packet_count,
            is_syn_flood_signature,
            is_volumetric_spike,
        ]

        feature_vector = np.array(raw_vector, dtype=np.float32)
        return feature_vector, feature_dict
