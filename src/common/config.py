"""Pembaca konfigurasi pusat untuk seluruh peran dan harness.

Semua port, topik, ukuran payload, dan parameter kampanye dibaca dari
`config/config.json`. Environment variable masih dipakai sebagai override agar
eksperimen paralel dapat memakai port berbeda tanpa mengubah berkas config.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATH = ROOT / "config" / "config.json"


def load_config(path: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    """Baca config.json. Path relatif diartikan terhadap root repository."""
    target = Path(path or os.environ.get("PROJECT_CONFIG", DEFAULT_PATH))
    if not target.is_absolute():
        target = ROOT / target
    with target.open(encoding="utf-8-sig") as fh:
        data = json.load(fh)
    if "ports" not in data:
        raise ValueError(f"config {target} tidak memiliki kunci 'ports'")
    return data


def scenario(cfg: dict[str, Any], direction: str) -> dict[str, Any]:
    """Ambil host/port/topik untuk satu arah konversi."""
    ports = cfg["ports"][direction]
    topics = cfg.get("topics", {})
    return {
        "mqtt_host": os.environ.get("MQTT_HOST", ports.get("mqtt_host", cfg.get("mqtt_host", "127.0.0.1"))),
        "mqtt_port": int(os.environ.get("MQTT_PORT", ports.get("mqtt", 1883))),
        "coap_host": os.environ.get("COAP_HOST", ports.get("coap_host", cfg.get("coap_host", "127.0.0.1"))),
        "coap_port": int(os.environ.get("COAP_PORT", ports.get("coap", 5683))),
        "topic_m2c": os.environ.get("TOPIC_M2C", topics.get("m2c", "iot/mqtt_to_coap")),
        "topic_c2m": os.environ.get("TOPIC_C2M", topics.get("c2m", "iot/coap_to_mqtt")),
    }
