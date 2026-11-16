"""Tests for Log Normalization across heterogeneous formats.
"""

import pytest
from app.core.normalizer import LogNormalizer, NormalizedEvent, MalformedLogError
from app.schemas.network_log import NetworkTrafficInput


def test_normalize_network_traffic_input():
    traffic = NetworkTrafficInput(
        source_ip="192.168.1.50",
        destination_ip="10.0.0.1",
        source_port=54321,
        destination_port=80,
        protocol="TCP",
        flow_duration=1.5,
        packet_count=10,
        byte_count=1500,
        tcp_flags="SYN ACK"
    )
    event = LogNormalizer.normalize(traffic)
    assert isinstance(event, NormalizedEvent)
    assert event.source_ip == "192.168.1.50"
    assert event.destination_ip == "10.0.0.1"
    assert event.source_port == 54321
    assert event.destination_port == 80
    assert event.protocol == "TCP"
    assert event.packet_count == 10
    assert event.tcp_flags == "SYN ACK"


def test_normalize_raw_ufw_syslog():
    raw_ufw = (
        "kernel: [ 1234.567890] [UFW BLOCK] IN=eth0 OUT= "
        "MAC=00:11:22:33:44:55:66:77:88:99:aa:bb:08:00 "
        "SRC=203.0.113.42 DST=198.51.100.10 LEN=48 TOS=0x00 PREC=0x00 TTL=115 ID=32104 DF "
        "PROTO=TCP SPT=49152 DPT=22 WINDOW=65535 RES=0x00 SYN URGP=0"
    )
    event = LogNormalizer.normalize(raw_ufw)
    assert event.source_ip == "203.0.113.42"
    assert event.destination_ip == "198.51.100.10"
    assert event.source_port == 49152
    assert event.destination_port == 22
    assert event.protocol == "TCP"
    assert event.byte_count == 48
    assert "SYN" in event.tcp_flags


def test_normalize_raw_iptables_syslog():
    raw_iptables = (
        "iptables-dropped: IN=ens3 OUT= SRC=198.51.100.99 DST=10.0.0.2 "
        "LEN=60 PROTO=TCP SPT=55555 DPT=443 SYN"
    )
    event = LogNormalizer.normalize(raw_iptables)
    assert event.source_ip == "198.51.100.99"
    assert event.destination_ip == "10.0.0.2"
    assert event.source_port == 55555
    assert event.destination_port == 443
    assert event.protocol == "TCP"
    assert "SYN" in event.tcp_flags


def test_normalize_invalid_input_raises_malformed():
    with pytest.raises(MalformedLogError):
        LogNormalizer.normalize("kernel: invalid text with no ip addresses")

    with pytest.raises(MalformedLogError):
        LogNormalizer.normalize({"source_ip": "999.999.999.999"})
