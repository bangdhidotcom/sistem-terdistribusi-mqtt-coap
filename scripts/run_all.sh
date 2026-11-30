#!/usr/bin/env bash
# Demo enam peran. Semua verifier dan conversion server dinyatakan READY
# sebelum publisher/CoAP POST client dijalankan.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export LOG_DIR="${LOG_DIR:-data/raw}"
export MQTT_HOST=127.0.0.1
export MQTT_PORT=1884
export COAP_HOST=127.0.0.1
export COAP_PORT=5684
export TOPIC_M2C=iot/mqtt_to_coap
export TOPIC_C2M=iot/coap_to_mqtt
PY="${PY:-python}"

mkdir -p "$LOG_DIR"

$PY src/mqtt_broker.py --host "$MQTT_HOST" --port "$MQTT_PORT" --log "$LOG_DIR" &
BROKER_PID=$!
$PY src/coap_server.py --host "$COAP_HOST" --port "$COAP_PORT" &
COAP_PID=$!
sleep 1
$PY src/conversion_server.py \
  --mqtt-host "$MQTT_HOST" --mqtt-port "$MQTT_PORT" \
  --coap-host "$COAP_HOST" --coap-port "$COAP_PORT" \
  --topic-m2c "$TOPIC_M2C" --topic-c2m "$TOPIC_C2M" \
  --log-dir "$LOG_DIR" &
CONV_PID=$!
$PY src/mqtt_subscriber.py --host "$MQTT_HOST" --port "$MQTT_PORT" \
  --topic "$TOPIC_C2M" --duration 120 --log-dir "$LOG_DIR" &
SUB_PID=$!
$PY src/coap_client.py --mode get --host "$COAP_HOST" --port "$COAP_PORT" \
  --count 1000 --duration 120 --log-dir "$LOG_DIR" &
GET_PID=$!

cleanup() {
  kill "$BROKER_PID" "$COAP_PID" "$CONV_PID" "$SUB_PID" "$GET_PID" 2>/dev/null || true
}
trap cleanup EXIT

for attempt in $(seq 1 60); do
  if $PY scripts/healthcheck.py >/dev/null 2>&1; then
    echo "Semua peran READY. Menjalankan pengirim uji..."
    $PY src/mqtt_publisher.py --host "$MQTT_HOST" --port "$MQTT_PORT" \
      --topic "$TOPIC_M2C" --rate 10 --count 20 \
      --payload-file data/payload_4096.bin --log-dir "$LOG_DIR"
    $PY src/coap_client.py --mode post --host "$COAP_HOST" --port "$COAP_PORT" \
      --rate 10 --count 20 --payload-file data/payload_4096.bin \
      --log-dir "$LOG_DIR"
    sleep 5
    echo "Selesai. Log ada di $LOG_DIR"
    exit 0
  fi
  sleep 1
done

echo "ERROR: komponen tidak READY dalam 60 detik. Cek $LOG_DIR" >&2
exit 1
