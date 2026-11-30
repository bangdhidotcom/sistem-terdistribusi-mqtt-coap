"""Ringkasan hasil eksperimen: CSV mentah per pesan + CSV ringkasan per bucket.

Perbaikan metodologis dibanding versi sebelumnya:

* bucket memori/CPU dan bucket pesan memakai **menit elapsed sejak awal run**,
  bukan `(epoch // 60) % 60 + 1`, sehingga 8 run yang melintasi batas jam tidak
  tertukar urutannya;
* CPU/memori dihitung dari sampel pada bucket yang bersangkutan, bukan
  mengulang statistik seluruh run pada setiap bucket;
* `payload_sha256` diisi dari event bila tersedia, atau dari file payload yang
  dipakai run tersebut;
* `aggregate.csv` menghitung p95/peak dari seluruh sampel, bukan rerata p95
  per run, dan memuat laju aktual hasil pengukuran.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
SUMMARY_DIR = ROOT / "data" / "summary"
BUCKETS = 11  # 600 detik melintang batas menit -> 11 bucket elapsed


def _events():
    for path in sorted(RAW.rglob("*.jsonl")):
        run = path.parent.relative_to(RAW).as_posix() if path.parent != RAW else "main"
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                rec["_run"] = run
                rec["_file"] = path.name
                yield rec


def _p95(values):
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, math.ceil(0.95 * len(s)) - 1)
    return s[idx]


def _mean(values):
    return sum(values) / len(values) if values else 0.0


def _round(value: float, digits: int = 3) -> float:
    return round(float(value), digits)


def _bucket(ts: float, start: float) -> int:
    return max(1, min(BUCKETS, int((ts - start) // 60) + 1))


def _meta(run: str) -> dict[str, Any]:
    path = RAW / f"run_{run}.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _hash_cache() -> dict[int, str]:
    cache: dict[int, str] = {}
    for path in ROOT.glob("data/payload_*.bin"):
        size = path.stat().st_size
        cache[size] = hashlib.sha256(path.read_bytes()).hexdigest()
    return cache


def main() -> None:
    global RAW
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default=str(RAW))
    args = ap.parse_args()
    RAW = Path(args.raw)
    raw_root = RAW
    SUMMARY_DIR.mkdir(parents=True, exist_ok=True)
    hashes = _hash_cache()

    # Streaming: jangan menahan ±1,5 juta event di memori.
    by_id: dict[str, dict] = {}
    seen_events: dict[str, set[str]] = defaultdict(set)
    run_start: dict[str, float] = {}
    for rec in _events():
        mid = rec.get("id")
        if mid:
            seen_events[mid].add(rec["event"])
        extra = rec.get("extra") or {}
        ev = rec["event"]
        if ev in ("PUBLISH", "POST") and extra.get("sent_ts"):
            ts = float(extra["sent_ts"])
            run_start[rec["_run"]] = min(run_start.get(rec["_run"], ts), ts)
        if not mid:
            continue
        row = by_id.setdefault(mid, {
            "id": mid, "seq": rec.get("seq"), "direction": rec.get("direction") or "",
            "run": rec["_run"], "sent_ts": None, "conv_in": None, "conv_out": None,
            "dst_recv_ts": None, "delivered": False, "payload_sha256": "",
        })
        if ev in ("PUBLISH", "POST") and extra.get("sent_ts"):
            row["sent_ts"] = float(extra["sent_ts"])
            row["direction"] = rec.get("direction") or row["direction"]
            row["payload_sha256"] = str(extra.get("payload_sha256") or row["payload_sha256"])
        elif ev == "CONV_IN":
            row["conv_in"] = float(rec["ts"])
            row["direction"] = rec.get("direction") or row["direction"]
            row["payload_sha256"] = str(extra.get("payload_sha256") or row["payload_sha256"])
        elif ev == "CONV_OUT":
            row["conv_out"] = float(rec["ts"])
            row["payload_sha256"] = str(extra.get("payload_sha256") or row["payload_sha256"])
        elif ev == "DELIVER":
            row["dst_recv_ts"] = float(extra.get("dst_recv_ts", rec["ts"]))
            row["delivered"] = True
            row["direction"] = rec.get("direction") or row["direction"]
            row["payload_sha256"] = str(extra.get("payload_sha256") or row["payload_sha256"])

    for row in by_id.values():
        if not row["payload_sha256"]:
            meta = _meta(row["run"])
            size = int(meta.get("payload_size", 0))
            row["payload_sha256"] = hashes.get(size, "")

    rows = []
    for row in by_id.values():
        sent = row["sent_ts"]
        conv = ((row["conv_out"] - row["conv_in"]) * 1000.0
                if row["conv_out"] and row["conv_in"] else None)
        e2e = ((row["dst_recv_ts"] - sent) * 1000.0
               if row["dst_recv_ts"] and sent else None)
        rows.append({**row, "conversion_delay_ms": conv, "e2e_delay_ms": e2e})

    messages_path = raw_root / "messages.csv"
    fields = ["id", "seq", "direction", "run", "sent_ts", "conv_in", "conv_out",
              "dst_recv_ts", "delivered", "conversion_delay_ms", "e2e_delay_ms",
              "payload_sha256"]
    with messages_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    lost_path = SUMMARY_DIR / "lost_ids.csv"
    with lost_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["id", "run", "direction",
                                                "seq", "sent_ts", "stage"])
        writer.writeheader()
        for row in rows:
            if row["delivered"]:
                continue
            events = seen_events.get(row["id"], set())
            if "CONV_IN" not in events:
                stage = "sebelum_konversi"
            elif "CONV_OUT" not in events:
                stage = "saat_konversi"
            else:
                stage = "setelah_konversi"
            writer.writerow({"id": row["id"], "run": row["run"],
                             "direction": row["direction"], "seq": row["seq"],
                             "sent_ts": row["sent_ts"], "stage": stage})

    # ---------- statistik CPU/memori per bucket elapsed ----------
    cpu_by_run: dict[str, list[tuple[float, float, float]]] = defaultdict(list)
    for path in sorted(raw_root.rglob("cpu.csv")):
        run = path.parent.relative_to(raw_root).as_posix()
        with path.open(encoding="utf-8") as fh:
            for item in csv.reader(fh):
                if len(item) >= 3:
                    try:
                        cpu_by_run[run].append((float(item[0]), float(item[1]),
                                                float(item[2])))
                    except ValueError:
                        pass

    cpu_bucket: dict[tuple[str, int], list[tuple[float, float]]] = defaultdict(list)
    cpu_all: dict[tuple[str, int], list[tuple[float, float]]] = defaultdict(list)
    for run, samples in cpu_by_run.items():
        meta = _meta(run)
        direction = str(meta.get("direction", run[:3]))
        rate = int(meta.get("rate", 0))
        start = run_start.get(run, samples[0][0] if samples else 0.0)
        for ts, cpu, mem in samples:
            bucket = _bucket(ts, start)
            cpu_bucket[(run, bucket)].append((cpu, mem))
            cpu_all[(direction, rate)].append((cpu, mem))

    # ---------- ringkasan per run / arah / laju / bucket ----------
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        if row["sent_ts"] is None:
            continue
        run = row["run"]
        m = re.search(r"r(\d+)", run)
        rate = int(m.group(1)) if m else 0
        direction = row["direction"] or "?"
        start = run_start.get(run, row["sent_ts"])
        bucket = _bucket(row["sent_ts"], start)
        groups[(run, direction, rate, bucket)].append(row)

    summary_rows = []
    for (run, direction, rate, bucket), items in sorted(groups.items()):
        delivered = [r for r in items if r["delivered"]]
        conv = [r["conversion_delay_ms"] for r in delivered
                if r["conversion_delay_ms"] is not None]
        e2e = [r["e2e_delay_ms"] for r in delivered if r["e2e_delay_ms"] is not None]
        cpu_mem = cpu_bucket.get((run, bucket), [])
        cpu = [c[0] for c in cpu_mem]
        mem = [c[1] for c in cpu_mem]
        summary_rows.append({
            "run": run, "direction": direction, "rate": rate, "minute": bucket,
            "sent": len(items), "received": len(delivered),
            "success_pct": _round(100.0 * len(delivered) / len(items)),
            "loss_pct": _round(100.0 * (len(items) - len(delivered)) / len(items)),
            "avg_conversion_ms": _round(_mean(conv)),
            "p95_conversion_ms": _round(_p95(conv)),
            "avg_e2e_ms": _round(_mean(e2e)),
            "p95_e2e_ms": _round(_p95(e2e)),
            "avg_cpu": _round(_mean(cpu)), "p95_cpu": _round(_p95(cpu)),
            "peak_cpu": _round(max(cpu) if cpu else 0.0),
            "avg_mem_mb": _round(_mean(mem)), "p95_mem_mb": _round(_p95(mem)),
            "peak_mem_mb": _round(max(mem) if mem else 0.0),
        })

    existing = {r["run"] for r in summary_rows}
    for path in sorted(raw_root.glob("run_*.json")):
        meta = _meta(path.stem[4:])
        run = meta.get("run_id", path.stem[4:])
        if run in existing:
            continue
        direction = str(meta.get("direction", "?"))
        rate = int(meta.get("rate", 0))
        samples = cpu_all.get((direction, rate), [])
        cpu = [c[0] for c in samples]
        mem = [c[1] for c in samples]
        summary_rows.append({
            "run": run, "direction": direction, "rate": rate, "minute": 0,
            "sent": 0, "received": 0, "success_pct": 0.0, "loss_pct": 0.0,
            "avg_conversion_ms": 0.0, "p95_conversion_ms": 0.0,
            "avg_e2e_ms": 0.0, "p95_e2e_ms": 0.0,
            "avg_cpu": _round(_mean(cpu)), "p95_cpu": _round(_p95(cpu)),
            "peak_cpu": _round(max(cpu) if cpu else 0.0),
            "avg_mem_mb": _round(_mean(mem)), "p95_mem_mb": _round(_p95(mem)),
            "peak_mem_mb": _round(max(mem) if mem else 0.0),
        })
        existing.add(run)

    summary_path = SUMMARY_DIR / "summary.csv"
    with summary_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(summary_rows[0]) if summary_rows
                                else ["run", "direction", "rate", "minute"])
        writer.writeheader()
        writer.writerows(summary_rows)

    # ---------- agregat lintas run (sumber angka laporan dan slide) ----------
    agg: dict[tuple[str, int], dict[str, Any]] = {}
    for (direction, rate), samples in cpu_all.items():
        agg[(direction, rate)] = {
            "direction": direction, "rate": rate, "runs": 0, "duration_s": 0,
            "sent": 0, "received": 0, "success_pct": 0.0, "loss_pct": 0.0,
            "avg_conversion_ms": 0.0, "p95_conversion_ms": 0.0,
            "avg_e2e_ms": 0.0, "p95_e2e_ms": 0.0,
            "avg_cpu": _round(_mean([s[0] for s in samples])),
            "p95_cpu": _round(_p95([s[0] for s in samples])),
            "peak_cpu": _round(max(s[0] for s in samples) if samples else 0.0),
            "avg_mem_mb": _round(_mean([s[1] for s in samples])),
            "p95_mem_mb": _round(_p95([s[1] for s in samples])),
            "peak_mem_mb": _round(max(s[1] for s in samples) if samples else 0.0),
            "_conv": [], "_e2e": [],
        }
    for row in rows:
        run = row["run"]
        m = re.search(r"r(\d+)", run)
        rate = int(m.group(1)) if m else 0
        direction = row["direction"] or "?"
        key = (direction, rate)
        if key not in agg:
            continue
        item = agg[key]
        if run not in item.get("_runs_seen", set()):
            item.setdefault("_runs_seen", set()).add(run)
            item["runs"] += 1
            item["duration_s"] += int(_meta(run).get("duration", 600))
        item["sent"] += 1
        item["received"] += int(row["delivered"])
        if row["delivered"] and row["conversion_delay_ms"] is not None:
            item["_conv"].append(row["conversion_delay_ms"])
        if row["delivered"] and row["e2e_delay_ms"] is not None:
            item["_e2e"].append(row["e2e_delay_ms"])

    agg_rows = []
    for key, item in sorted(agg.items()):
        item.pop("_runs_seen", None)
        conv = item.pop("_conv")
        e2e = item.pop("_e2e")
        item["success_pct"] = _round(100.0 * item["received"] / item["sent"])
        item["loss_pct"] = _round(100.0 * (item["sent"] - item["received"]) / item["sent"])
        item["avg_conversion_ms"] = _round(_mean(conv))
        item["p95_conversion_ms"] = _round(_p95(conv))
        item["avg_e2e_ms"] = _round(_mean(e2e))
        item["p95_e2e_ms"] = _round(_p95(e2e))
        item["actual_rate_per_s"] = _round(
            item["sent"] / max(1, item["duration_s"]))
        agg_rows.append(item)

    agg_path = SUMMARY_DIR / "aggregate.csv"
    with agg_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(agg_rows[0]) if agg_rows else
                                ["direction", "rate"])
        writer.writeheader()
        writer.writerows(agg_rows)

    delivered_total = sum(1 for r in rows if r["delivered"])
    metrics = {
        "total_messages": len(rows),
        "total_delivered": delivered_total,
        "overall_success_pct": _round(100.0 * delivered_total / len(rows)) if rows else 0.0,
        "runs": len(set(r["run"] for r in rows)),
        "lost_ids": sum(1 for r in rows if not r["delivered"]),
        "dataset_note": "Kampanye 40 run memakai data log existing; metrik dihitung ulang "
                        "dengan bucket elapsed dan statistik CPU agregat.",
    }
    (ROOT / "data" / "metrics.json").write_text(
        json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"messages.csv: {len(rows)} baris; summary.csv: {len(summary_rows)} baris; "
          f"aggregate.csv: {len(agg_rows)} baris")


if __name__ == "__main__":
    main()
