"""Simulation and Testing Generator for AI-NIDPS.

Generates realistic synthetic network traffic events for:
- NORMAL / BENIGN authorized network operations
- Network Scanning reconnaissance sweeps
- Volumetric Denial of Service (DoS / DDoS) attacks

Used to test and demonstrate the complete backend detection and prevention pipeline
without requiring a live Target Server or external traffic generator.
"""

import random
from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.normalizer import NormalizedEvent
from app.schemas.common import AttackType, DetectionClass
from app.schemas.detection import DetectionResponse
from app.schemas.network_log import NetworkTrafficInput
from app.services.detection_service import DetectionService, get_detection_service


class SimulationService:
    """Generates synthetic network events and executes them through the detection pipeline."""

    COMMON_SCAN_TARGET_PORTS = [21, 22, 23, 25, 80, 443, 445, 1433, 3306, 3389, 8080]

    @classmethod
    def create_synthetic_normal(cls, src_ip: Optional[str] = None) -> NetworkTrafficInput:
        """Generates a realistic normal web or API interaction."""
        source_ip = src_ip or f"192.168.1.{random.randint(10, 200)}"
        dest_ip = f"10.0.0.{random.randint(1, 10)}"
        dst_port = random.choice([80, 443, 8080])
        pkt_count = random.randint(8, 30)
        byte_count = pkt_count * random.randint(150, 1200)
        duration = round(random.uniform(1.0, 5.0), 2)
        pkt_rate = round(pkt_count / duration, 2)
        byte_rate = round(byte_count / duration, 2)

        return NetworkTrafficInput(
            source_ip=source_ip,
            destination_ip=dest_ip,
            source_port=random.randint(30000, 65000),
            destination_port=dst_port,
            protocol="TCP",
            flow_duration=duration,
            packet_count=pkt_count,
            byte_count=byte_count,
            tcp_flags="ACK",
            packet_rate=pkt_rate,
            byte_rate=byte_rate
        )

    @classmethod
    def create_synthetic_scan(cls, src_ip: Optional[str] = None, target_port: Optional[int] = None) -> NetworkTrafficInput:
        """Generates a stealthy SYN port scanning probe."""
        source_ip = src_ip or f"203.0.113.{random.randint(10, 250)}"
        dest_ip = "10.0.0.1"
        dst_port = target_port or random.choice(cls.COMMON_SCAN_TARGET_PORTS)
        duration = round(random.uniform(0.01, 0.08), 3)

        return NetworkTrafficInput(
            source_ip=source_ip,
            destination_ip=dest_ip,
            source_port=random.randint(40000, 65000),
            destination_port=dst_port,
            protocol="TCP",
            flow_duration=duration,
            packet_count=1,
            byte_count=44,
            tcp_flags="SYN",
            packet_rate=round(1.0 / duration, 2),
            byte_rate=round(44.0 / duration, 2)
        )

    @classmethod
    def create_synthetic_dos(cls, src_ip: Optional[str] = None) -> NetworkTrafficInput:
        """Generates a volumetric SYN-flood Denial of Service flow."""
        source_ip = src_ip or f"198.51.100.{random.randint(10, 250)}"
        dest_ip = "10.0.0.1"
        duration = round(random.uniform(0.1, 0.6), 2)
        pkt_count = random.randint(2500, 7000)
        byte_count = pkt_count * random.randint(60, 120)
        pkt_rate = round(pkt_count / duration, 2)
        byte_rate = round(byte_count / duration, 2)

        return NetworkTrafficInput(
            source_ip=source_ip,
            destination_ip=dest_ip,
            source_port=random.randint(1024, 65535),
            destination_port=80,
            protocol="TCP",
            flow_duration=duration,
            packet_count=pkt_count,
            byte_count=byte_count,
            tcp_flags="SYN",
            packet_rate=pkt_rate,
            byte_rate=byte_rate
        )

    async def run_simulation(
        self,
        session: AsyncSession,
        event_type: str,
        count: int = 1,
        auto_prevent: Optional[bool] = None,
        detection_service: Optional[DetectionService] = None
    ) -> List[DetectionResponse]:
        """Executes synthetic events through the entire backend pipeline."""
        svc = detection_service or get_detection_service()
        results: List[DetectionResponse] = []
        clean_type = event_type.upper().strip()

        for _ in range(max(1, min(count, 50))):
            if clean_type in ("SCAN", "PORTSCAN"):
                traffic = self.create_synthetic_scan()
            elif clean_type in ("DOS", "DDOS"):
                traffic = self.create_synthetic_dos()
            else:
                traffic = self.create_synthetic_normal()

            res = await svc.analyze_event(
                session=session,
                traffic=traffic,
                auto_prevent=auto_prevent
            )
            results.append(res)

        return results


simulation_service = SimulationService()
