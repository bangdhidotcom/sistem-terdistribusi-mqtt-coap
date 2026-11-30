"""Cek kesiapan port dan log READY untuk kedua skenario dari config/config.json."""
from __future__ import annotations

import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from common.config import load_config  # noqa: E402


def tcp_open(host: str, port: int) -> bool:
    try:
        with socket.create_connection((host, port), timeout=1):
            return True
    except OSError:
        return False


def main() -> int:
    cfg = load_config()
    log_dir = ROOT / cfg.get("log_dir", "data/raw")
    ok = True
    for direction, ports in cfg["ports"].items():
        host = ports.get("mqtt_host", cfg.get("mqtt_host", "127.0.0.1"))
        mqtt_port = int(ports.get("mqtt", cfg.get("mqtt_port", 1883)))
        coap_port = int(ports.get("coap", cfg.get("coap_port", 5683)))
        tcp_ok = tcp_open(host, mqtt_port)
        ok &= tcp_ok
        print(f"{direction} TCP {host}:{mqtt_port} = {'READY' if tcp_ok else 'DOWN'}")
        print(f"{direction} CoAP {host}:{coap_port} = UDP "
              f"(dicek lewat log COAP_READY)")
    for name, marker in [("mqtt_broker.jsonl", "BROKER_READY"),
                         ("coap_server.jsonl", "COAP_READY"),
                         ("conversion_server.jsonl", "CONV_READY")]:
        path = log_dir / name
        marker_ok = path.exists() and marker in path.read_text(
            encoding="utf-8", errors="ignore")
        ok &= marker_ok
        print(f"{name}: {marker} = {'OK' if marker_ok else 'WAITING'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
