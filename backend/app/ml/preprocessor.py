"""Feature extraction and preprocessing pipeline for network traffic data.
"""

from typing import List, Dict, Any, Tuple
import numpy as np
from app.core.logging import logger
from app.schemas.network_log import NetworkTrafficInput

# Standard ordered feature names expected by the model pipeline
FEATURE_NAMES: List[str] = [
    "source_port",
    "destination_port",
    "protocol_num",
    "flow_duration",
    "packet_count",
    "byte_count",
    "bytes_per_packet",
    "packet_rate",
    "byte_rate",
    "is_syn",
    "is_ack",
    "is_fin",
    "is_rst",
]

PROTOCOL_MAP: Dict[str, int] = {
    "TCP": 0,
    "UDP": 1,
    "ICMP": 2,
    "OTHER": 3,
}


class TrafficPreprocessor:
    """Extracts, encodes, and normalizes flow features from NetworkTrafficInput."""

    def __init__(self, scaler: Any = None):
        self.scaler = scaler

    def extract_features(self, traffic: NetworkTrafficInput) -> Tuple[np.ndarray, Dict[str, Any]]:
        """Extracts a numerical feature vector and metadata dictionary from traffic input.

        Returns:
            Tuple of (numpy 1D array of features, dictionary of computed metrics)
        """
        # Derived metrics
        duration = max(float(traffic.flow_duration), 0.0001)  # avoid division by zero
        packet_count = max(int(traffic.packet_count), 1)
        byte_count = max(int(traffic.byte_count), 0)

        bytes_per_packet = byte_count / packet_count
        packet_rate = float(traffic.packet_rate) if traffic.packet_rate > 0 else (packet_count / duration)
        byte_rate = float(traffic.byte_rate) if traffic.byte_rate > 0 else (byte_count / duration)

        # Protocol encoding
        protocol_str = str(traffic.protocol.value if hasattr(traffic.protocol, "value") else traffic.protocol).upper()
        protocol_num = PROTOCOL_MAP.get(protocol_str, PROTOCOL_MAP["OTHER"])

        # Flag analysis
        flags = str(traffic.tcp_flags or "").upper()
        is_syn = 1 if "SYN" in flags or "S" in flags else 0
        is_ack = 1 if "ACK" in flags or "A" in flags else 0
        is_fin = 1 if "FIN" in flags or "F" in flags else 0
        is_rst = 1 if "RST" in flags or "R" in flags else 0

        raw_vector = [
            float(traffic.source_port),
            float(traffic.destination_port),
            float(protocol_num),
            float(duration),
            float(packet_count),
            float(byte_count),
            float(bytes_per_packet),
            float(packet_rate),
            float(byte_rate),
            float(is_syn),
            float(is_ack),
            float(is_fin),
            float(is_rst),
        ]

        feature_dict = {
            "source_port": traffic.source_port,
            "destination_port": traffic.destination_port,
            "protocol": protocol_str,
            "protocol_num": protocol_num,
            "flow_duration": duration,
            "packet_count": packet_count,
            "byte_count": byte_count,
            "bytes_per_packet": bytes_per_packet,
            "packet_rate": packet_rate,
            "byte_rate": byte_rate,
            "flags": flags,
        }

        # If extra features are supplied, include them in metadata
        if traffic.extra_features:
            feature_dict["extra"] = traffic.extra_features

        features_array = np.array(raw_vector, dtype=np.float32)

        # Apply scaler if available
        if self.scaler is not None:
            try:
                features_array = self.scaler.transform([features_array])[0]
            except Exception as exc:
                logger.warning(f"Feature scaler transformation failed, using raw features: {exc}")

        return features_array, feature_dict

    def extract_batch(self, events: List[NetworkTrafficInput]) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
        """Processes a list of network events into a 2D feature matrix."""
        vectors = []
        metadata_list = []
        for event in events:
            vec, meta = self.extract_features(event)
            vectors.append(vec)
            metadata_list.append(meta)
        return np.array(vectors, dtype=np.float32), metadata_list
