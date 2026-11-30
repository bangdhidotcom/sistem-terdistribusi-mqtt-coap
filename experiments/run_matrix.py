"""Orkestrator matriks eksperimen R1/R2.

Menjalankan enam peran logis sebagai proses terpisah untuk setiap kombinasi
(arah, laju, pengulangan). Perbaikan penting dibanding versi sebelumnya:

* konfigurasi port/topik/durasi dibaca dari `config/config.json`;
* verifier dan conversion server dinyatakan READY **sebelum** pengirim dimulai,
  sehingga tidak ada kehilangan saat warm-up;
* pengirim dijadwalkan dengan deadline absolut dan harness menunggu prosesnya
  selesai sebelum menghitung DELIVER, sehingga tidak ada ekor run yang terpotong;
* mode `--packet-growth 10x` tersedia untuk menafsirkan kolom 10× pada §4.1
  tugas. Mode default tetap `none` karena kampanye 40 run memakai laju tetap.

Aman di-resume: run dengan JSON valid dilewati.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from common.config import load_config, scenario  # noqa: E402
from common.net import wait_for_tcp  # noqa: E402

PY = sys.executable
CFG = load_config()
PORTS = {d: {"mqtt": scenario(CFG, d)["mqtt_port"],
             "coap": scenario(CFG, d)["coap_port"],
             "mqtt_host": scenario(CFG, d)["mqtt_host"],
             "coap_host": scenario(CFG, d)["coap_host"]}
         for d in ("m2c", "c2m")}
CAMPAIGN = CFG.get("campaign", {})


def _spawn(script: str, args: list[str], env: dict[str, str], log_path: Path):
    fh = log_path.open("a", encoding="utf-8")
    proc = subprocess.Popen([PY, "-B", str(ROOT / "src" / script), *args],
                            cwd=str(ROOT), env=env,
                            stdout=fh, stderr=subprocess.STDOUT)
    return proc, fh


def _marker_count(log_dir: Path, name: str, marker: str) -> int:
    path = log_dir / name
    if not path.exists():
        return 0
    return path.read_text(encoding="utf-8", errors="ignore").count(marker)


def _wait_ready(log_dir: Path, direction: str, timeout: float = 60.0) -> bool:
    """Tunggu READY broker, CoAP server, converter, dan verifier yang dipakai."""
    endpoint = PORTS[direction]
    deadline = time.time() + timeout
    while time.time() < deadline:
        checks = [
            _marker_count(log_dir, "mqtt_broker.jsonl", "BROKER_READY") >= 1 and
            wait_for_tcp(endpoint["mqtt_host"], endpoint["mqtt_port"], timeout=1.0),
            _marker_count(log_dir, "coap_server.jsonl", "COAP_READY") >= 1,
            _marker_count(log_dir, "conversion_server.jsonl", "CONV_READY") >= 2,
            _marker_count(log_dir, "mqtt_subscriber.jsonl", "SUB_READY") >= 1,
        ]
        if direction == "m2c":
            checks.append(_marker_count(log_dir, "coap_client.jsonl", "GET_READY") >= 1)
        if all(checks):
            return True
        time.sleep(0.5)
    return False


def _count_events(log_dir: Path, names: tuple[str, ...], event: str) -> int:
    total = 0
    for name in names:
        path = log_dir / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                if json.loads(line).get("event") == event:
                    total += 1
            except json.JSONDecodeError:
                pass
    return total


def run_one(direction: str, rate: int, rep: int, duration: int,
            payload_size: int, timeout: int,
            packet_growth: str = "none") -> dict:
    run_id = f"{direction}_r{rate}_s{rep:02d}"
    log_rel = f"data/raw/{run_id}"
    log_dir = ROOT / log_rel
    log_dir.mkdir(parents=True, exist_ok=True)
    out_json = ROOT / "data" / "raw" / f"run_{run_id}.json"
    if out_json.exists():
        try:
            data = json.loads(out_json.read_text(encoding="utf-8"))
            if data.get("status") in ("ok", "smoke-ok"):
                return data
        except json.JSONDecodeError:
            pass

    growth = packet_growth if packet_growth in ("none", "10x") else "none"
    planned_count = 1_000_000
    if growth == "10x":
        planned_count = max(1, int(duration) * rate * (10 ** (rep - 1)))
        duration = 0  # jumlah pesan menjadi pembatas, bukan durasi

    cfg = scenario(CFG, direction)
    env = os.environ.copy()
    env.update({
        "MQTT_HOST": cfg["mqtt_host"], "MQTT_PORT": str(cfg["mqtt_port"]),
        "COAP_HOST": cfg["coap_host"], "COAP_PORT": str(cfg["coap_port"]),
        "TOPIC_M2C": cfg["topic_m2c"], "TOPIC_C2M": cfg["topic_c2m"],
        "LOG_DIR": log_rel, "PYTHONUNBUFFERED": "1",
        "COAP_SOURCE_GET_MAX": "50", "COAP_TARGET_GET_MAX": "50",
    })
    payload_file = ROOT / "data" / f"payload_{payload_size}.bin"
    if not payload_file.exists():
        subprocess.run([PY, "-B", str(ROOT / "experiments" / "payload_gen.py"),
                        "--size", str(payload_size),
                        "--out", f"data/payload_{payload_size}.bin"],
                       cwd=str(ROOT), check=True)

    procs, handles = [], []

    def start(script: str, args: list[str]) -> subprocess.Popen:
        proc, fh = _spawn(script, args, env, log_dir / "processes.log")
        procs.append(proc)
        handles.append(fh)
        return proc

    # Tahap 1: infrastruktur dan verifier. Belum ada pesan yang dikirim.
    start("mqtt_broker.py", [])
    start("coap_server.py", [])
    time.sleep(0.5)
    start("conversion_server.py", [])
    start("mqtt_subscriber.py", ["--duration", str(duration + 30 if duration else 120)])
    if direction == "m2c":
        start("coap_client.py", ["--mode", "get", "--count", "1000000",
                                 "--duration", str(duration + 15 if duration else 120)])

    ready = _wait_ready(log_dir, direction)
    result = {
        "run_id": run_id, "direction": direction, "rate": rate, "rep": rep,
        "duration": duration, "payload_size": payload_size,
        "packet_growth": growth, "planned_count": planned_count,
        "ready": ready, "delivered": 0, "status": "ok" if ready else "not-ready",
        "ports": {"mqtt": cfg["mqtt_port"], "coap": cfg["coap_port"]},
        "finished_at": time.time(),
    }
    if not ready:
        _stop_all(procs, handles)
        out_json.write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result

    # Tahap 2: pengirim baru dimulai setelah READY.
    if direction == "m2c":
        source_args = ["--rate", str(rate), "--count", str(planned_count),
                       "--duration", str(duration), "--payload-file",
                       f"data/payload_{payload_size}.bin"]
        source_script = "mqtt_publisher.py"
    else:
        source_args = ["--mode", "post", "--rate", str(rate),
                       "--count", str(planned_count), "--duration", str(duration),
                       "--payload-file", f"data/payload_{payload_size}.bin"]
        source_script = "coap_client.py"
    source_started = time.time()
    source = start(source_script, source_args)
    try:
        source.wait(timeout=max(timeout, duration + 180))
    except subprocess.TimeoutExpired:
        source.kill()
        source.wait()
        result["status"] = "source-timeout"

    # Beri waktu singkat agar antrean CoAP/MQTT dikuras sebelum proses dihentikan.
    time.sleep(3)
    result["delivered"] = _count_events(
        log_dir, ("mqtt_subscriber.jsonl", "coap_client.jsonl"), "DELIVER")
    result["sent"] = _count_events(
        log_dir, ("mqtt_publisher.jsonl", "coap_client.jsonl"),
        "PUBLISH" if direction == "m2c" else "POST")
    elapsed = max(1.0, time.time() - source_started)
    result["actual_rate_per_s"] = round(result["sent"] / elapsed, 3)
    result["finished_at"] = time.time()
    _stop_all(procs, handles)
    out_json.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def _stop_all(procs: list[subprocess.Popen], handles: list) -> None:
    for proc in reversed(procs):
        if proc.poll() is None:
            proc.terminate()
    for proc in procs:
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
    for fh in handles:
        fh.close()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", default=",".join(str(x) for x in CAMPAIGN.get("rates", [10, 20])))
    ap.add_argument("--duration", type=int, default=int(CAMPAIGN.get("duration", 600)))
    ap.add_argument("--reps", type=int, default=int(CAMPAIGN.get("reps", 10)))
    ap.add_argument("--direction", choices=["both", "m2c", "c2m"], default="both")
    ap.add_argument("--payload-size", type=int, default=int(CAMPAIGN.get("payload_size", 4096)))
    ap.add_argument("--packet-growth", choices=["none", "10x"],
                    default=str(CAMPAIGN.get("packet_growth", "none")))
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--start-rep", type=int, default=1)
    args = ap.parse_args()
    rates = [int(x) for x in args.rate.split(",")]
    dirs = ["m2c", "c2m"] if args.direction == "both" else [args.direction]
    for direction in dirs:
        for rate in rates:
            for rep in range(args.start_rep, args.reps + 1):
                result = run_one(direction, rate, rep, args.duration,
                                 args.payload_size, args.timeout,
                                 args.packet_growth)
                print(json.dumps(result, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
