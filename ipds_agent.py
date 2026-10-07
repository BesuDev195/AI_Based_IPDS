import os
import re
import time
import json
import urllib.request
import urllib.error

# --- CONFIGURATION ---
# The URL to your AI-NIDPS backend API
API_URL = "http://127.0.0.1:8000/api/v1/detection/analyze"

# The Agent API Key generated from the IPDS Dashboard
AGENT_API_KEY = os.environ.get("IPDS_AGENT_KEY", "ipds_agent_WmMa5J9uVI1VRwSZCSO1RikYGT_CposEO3DB0ysSH_s")

# The log file to monitor (UFW logs usually go to syslog, kern.log, or ufw.log)
UFW_LOG_FILE = "/var/log/syslog"

# --- REGEX FOR UFW LOG PARSING ---
# Example line: ... [UFW BLOCK] IN=eth0 OUT= SRC=1.2.3.4 DST=5.6.7.8 ... PROTO=TCP SPT=1234 DPT=80 ...
UFW_REGEX = re.compile(
    r"\[UFW (?:BLOCK|AUDIT|ALLOW)\]\s+.*?"
    r"SRC=(?P<src>[\d\.]+)\s+DST=(?P<dst>[\d\.]+)\s+.*?"
    r"PROTO=(?P<proto>\w+)\s+(?:SPT=(?P<spt>\d+)\s+DPT=(?P<dpt>\d+))?"
)

def send_to_ipds(payload):
    """Sends the parsed network log to the AI-NIDPS backend."""
    data = json.dumps(payload).encode('utf-8')
    req = urllib.request.Request(
        API_URL,
        data=data,
        headers={
            "Content-Type": "application/json",
            "X-Agent-Key": AGENT_API_KEY
        },
        method="POST"
    )
    
    try:
        with urllib.request.urlopen(req) as response:
            if response.status in (200, 201):
                print(f"[SUCCESS] Sent packet: {payload['source_ip']}:{payload['source_port']} -> {payload['destination_ip']}:{payload['destination_port']}")
    except urllib.error.HTTPError as e:
        print(f"[ERROR] HTTP {e.code}: {e.read().decode('utf-8')}")
    except Exception as e:
        print(f"[ERROR] Failed to connect to IPDS: {e}")

def send_heartbeat():
    """Pings the server so the agent stays ACTIVE even without logs."""
    req = urllib.request.Request(
        API_URL.replace("/analyze", "/heartbeat"),
        headers={"X-Agent-Key": AGENT_API_KEY},
        method="POST"
    )
    try:
        urllib.request.urlopen(req)
    except Exception:
        pass

def tail_and_parse(log_file):
    """Tails the UFW log file and parses lines continuously."""
    print(f"Monitoring UFW logs on {log_file}...")
    last_heartbeat_time = 0
    try:
        with open(log_file, "r") as f:
            # Move to the end of the file
            f.seek(0, 2)
            while True:
                # Send heartbeat every 30 seconds
                current_time = time.time()
                if current_time - last_heartbeat_time > 30:
                    send_heartbeat()
                    last_heartbeat_time = current_time

                line = f.readline()
                if not line:
                    time.sleep(0.5)
                    continue
                
                if "[UFW" in line:
                    match = UFW_REGEX.search(line)
                    if match:
                        data = match.groupdict()
                        payload = {
                            "source_ip": data['src'],
                            "destination_ip": data['dst'],
                            "source_port": int(data['spt']) if data['spt'] else 0,
                            "destination_port": int(data['dpt']) if data['dpt'] else 0,
                            "protocol": data['proto'].upper(),
                            "flow_duration": 0.1,
                            "packet_count": 1,
                            "byte_count": 64
                        }
                        # Add basic TCP flags if present
                        flags = []
                        for flag in ["SYN", "ACK", "FIN", "RST", "URG", "PSH"]:
                            if f" {flag} " in line:
                                flags.append(flag)
                        if flags:
                            payload["tcp_flags"] = ",".join(flags)

                        send_to_ipds(payload)

    except PermissionError:
        print(f"Permission denied to read {log_file}. Run this script as root/sudo.")
    except FileNotFoundError:
        print(f"Log file not found: {log_file}")
    except KeyboardInterrupt:
        print("\nStopping IPDS Agent.")

if __name__ == "__main__":
    if AGENT_API_KEY == "YOUR_API_KEY_HERE":
        print("WARNING: Please set your AGENT_API_KEY before running.")
    tail_and_parse(UFW_LOG_FILE)
