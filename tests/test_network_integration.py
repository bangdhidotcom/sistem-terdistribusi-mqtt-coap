"""Integrasi jaringan nyata: dedup dua arah, anti-loop, dan bukti broker.

Test ini menyalakan broker, CoAP server, conversion server, subscriber MQTT,
dan CoAP GET client pada port ephemeral dengan LOG_DIR terpisah. Ia mengirim
satu ID MQTT dua kali dan satu ID CoAP dua kali, lalu mensyaratkan masing-masing
hanya diproses dan di-deliver sekali.

Set `INTEGRATION_LOG_DIR` untuk menyimpan log hasil uji sebagai bukti.
"""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

import aiocoap
import paho.mqtt.client as mqtt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from common.schema import encode_message, make_message  # noqa: E402

PY = sys.executable
TOPIC_M2C = "iot/test_m2c"
TOPIC_C2M = "iot/test_c2m"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait(predicate, timeout: float = 20.0, interval: float = 0.2) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if predicate():
            return True
        time.sleep(interval)
    return predicate()


def _events(log_dir: Path, name: str) -> list[dict]:
    path = log_dir / name
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return out


class TestNetworkIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.persist = os.environ.get("INTEGRATION_LOG_DIR")
        cls.log_dir = (Path(cls.persist) if cls.persist
                       else Path(tempfile.mkdtemp(prefix="mqtt-coap-it-")))
        cls.log_dir.mkdir(parents=True, exist_ok=True)
        if not cls.persist:
            for path in cls.log_dir.glob("*"):
                if path.is_file():
                    path.unlink()
        cls.mqtt_port, cls.coap_port = _free_port(), _free_port()
        cls.env = os.environ.copy()
        cls.env.update({
            "LOG_DIR": str(cls.log_dir), "PYTHONUNBUFFERED": "1",
            "MQTT_HOST": "127.0.0.1", "MQTT_PORT": str(cls.mqtt_port),
            "COAP_HOST": "127.0.0.1", "COAP_PORT": str(cls.coap_port),
            "TOPIC_M2C": TOPIC_M2C, "TOPIC_C2M": TOPIC_C2M,
        })
        cls.procs: list[subprocess.Popen] = []
        cls.handles: list = []
        cls._start("mqtt_broker.py",
                   ["--host", "127.0.0.1", "--port", str(cls.mqtt_port),
                    "--log", str(cls.log_dir)])
        cls._start("coap_server.py",
                   ["--host", "127.0.0.1", "--port", str(cls.coap_port)])
        time.sleep(0.4)
        cls._start("conversion_server.py", [
            "--mqtt-host", "127.0.0.1", "--mqtt-port", str(cls.mqtt_port),
            "--coap-host", "127.0.0.1", "--coap-port", str(cls.coap_port),
            "--topic-m2c", TOPIC_M2C, "--topic-c2m", TOPIC_C2M,
            "--log-dir", str(cls.log_dir),
        ])
        cls._start("mqtt_subscriber.py", [
            "--host", "127.0.0.1", "--port", str(cls.mqtt_port),
            "--topic", TOPIC_C2M, "--duration", "30",
            "--log-dir", str(cls.log_dir),
        ])
        cls._start("coap_client.py", [
            "--mode", "get", "--host", "127.0.0.1", "--port", str(cls.coap_port),
            "--count", "1000", "--duration", "30",
            "--log-dir", str(cls.log_dir),
        ])

        def ready() -> bool:
            broker = _events(cls.log_dir, "mqtt_broker.jsonl")
            coap = _events(cls.log_dir, "coap_server.jsonl")
            conv = _events(cls.log_dir, "conversion_server.jsonl")
            sub = _events(cls.log_dir, "mqtt_subscriber.jsonl")
            get = _events(cls.log_dir, "coap_client.jsonl")
            return (any(e["event"] == "BROKER_READY" for e in broker)
                    and any(e["event"] == "COAP_READY" for e in coap)
                    and sum(e["event"] == "CONV_READY" for e in conv) >= 2
                    and any(e["event"] == "SUB_READY" for e in sub)
                    and any(e["event"] == "GET_READY" for e in get))

        if not _wait(ready, timeout=30):
            cls.tearDownClass()
            raise RuntimeError(f"komponen tidak READY; log di {cls.log_dir}")

    @classmethod
    def _start(cls, script: str, args: list[str]) -> None:
        handle = (cls.log_dir / "processes.log").open("a", encoding="utf-8")
        cls.handles.append(handle)
        cls.procs.append(subprocess.Popen(
            [PY, "-B", str(ROOT / "src" / script), *args],
            cwd=str(ROOT), env=cls.env,
            stdout=handle, stderr=subprocess.STDOUT,
        ))

    @classmethod
    def tearDownClass(cls) -> None:
        for proc in reversed(getattr(cls, "procs", [])):
            if proc.poll() is None:
                proc.terminate()
        for proc in getattr(cls, "procs", []):
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        for handle in getattr(cls, "handles", []):
            handle.close()
        if not getattr(cls, "persist", None):
            shutil.rmtree(cls.log_dir, ignore_errors=True)

    def test_01_duplicate_mqtt_id_only_reaches_coap_once(self) -> None:
        msg = make_message("integration-m2c", 1, b"DUPLICAT-M2C", "m2c")
        wire = encode_message(msg)
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="it-publisher")
        client.connect("127.0.0.1", self.mqtt_port, keepalive=60)
        client.loop_start()
        try:
            for _ in range(2):
                client.publish(TOPIC_M2C, wire, qos=0).wait_for_publish(timeout=5)
        finally:
            client.loop_stop()
            client.disconnect()

        def done() -> bool:
            conv = _events(self.log_dir, "conversion_server.jsonl")
            coap = _events(self.log_dir, "coap_server.jsonl")
            get = _events(self.log_dir, "coap_client.jsonl")
            return (sum(e.get("id") == msg["id"] and e["event"] == "CONV_IN"
                        for e in conv) == 1
                    and sum(e.get("id") == msg["id"] and e["event"] == "SKIP_DUP"
                            for e in conv) >= 1
                    and sum(e.get("id") == msg["id"] and e["event"] == "POST_OK"
                            for e in coap) == 1
                    and sum(e.get("id") == msg["id"] and e["event"] == "DELIVER"
                            for e in get) == 1)

        self.assertTrue(_wait(done, timeout=20), f"log: {self.log_dir}")
        broker = _events(self.log_dir, "mqtt_broker.jsonl")
        self.assertEqual(
            sum(e.get("id") == msg["id"] and e["event"] == "BROKER_PUBLISH"
                for e in broker), 2)

    def test_02_duplicate_coap_id_only_reaches_mqtt_once(self) -> None:
        msg = make_message("integration-c2m", 1, b"DUPLICAT-C2M", "c2m")
        wire = encode_message(msg)

        async def post_twice() -> None:
            context = await aiocoap.Context.create_client_context()
            uri = f"coap://127.0.0.1:{self.coap_port}/source"
            try:
                for _ in range(2):
                    req = aiocoap.Message(code=aiocoap.Code.POST,
                                          uri=uri, payload=wire)
                    response = await asyncio.wait_for(
                        context.request(req).response, timeout=5)
                    self.assertTrue(response.code.is_successful())
            finally:
                await context.shutdown()

        asyncio.run(post_twice())

        def done() -> bool:
            conv = _events(self.log_dir, "conversion_server.jsonl")
            sub = _events(self.log_dir, "mqtt_subscriber.jsonl")
            return (sum(e.get("id") == msg["id"] and e["event"] == "CONV_IN"
                        for e in conv) == 1
                    and sum(e.get("id") == msg["id"] and e["event"] == "SKIP_DUP"
                            for e in conv) >= 1
                    and sum(e.get("id") == msg["id"] and e["event"] == "DELIVER"
                            for e in sub) == 1)

        self.assertTrue(_wait(done, timeout=20), f"log: {self.log_dir}")
        conv = _events(self.log_dir, "conversion_server.jsonl")
        self.assertFalse(any(e.get("id") == msg["id"] and e["event"] == "SKIP_LOOP"
                             for e in conv))


if __name__ == "__main__":
    unittest.main()
