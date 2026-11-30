# DIAGRAM QA REPORT

## Overview
- Architecture Diagram: `mqtt_coap_architecture`
- MQTT→CoAP Flow: `flow_mqtt_to_coap`
- CoAP→MQTT Flow: `flow_coap_to_mqtt`

## Metadata Summary

| Diagram | XML Size (bytes) | PNG Size (bytes) | Validated |
| :--- | :--- | :--- | :--- |
| `mqtt_coap_architecture` | 48.412 byte | 130.707 byte | Yes (0 issues, 6 node, 6 edge, 0 crossing) |
| `flow_mqtt_to_coap` | 30.445 byte | 66.595 byte | Yes (0 issues) |
| `flow_coap_to_mqtt` | 30.440 byte | 65.980 byte | Yes (0 issues) |

Catatan alur: Gambar 1 menampilkan `POST /source` dari CoAP client ke CoAP server dan
`GET /source (1 dtk)` dari conversion server ke CoAP server, sesuai implementasi
`src/conversion_server.py`. Jalur MQTT kini juga semantik: publisher → broker →
conversion server (M2C), dan conversion server → broker → subscriber (C2M).
Validasi `validate()`/`report_text_fit()` memeriksa struktur dan tumpang tindih;
kesesuaian semantik jalur broker diperiksa terpisah terhadap `experiments/run_matrix.py` dan
`src/mqtt_broker.py`, lalu dicatat di sini. Log `BROKER_PUBLISH` menjadi bukti runtime
bahwa pesan benar-benar terlihat pada broker.

## Implementation Details
- Used `uml_core`, `uml_drawml`, `uml_png`, `uml_validate` from `vendor/jump2/`.
- No `r:embed` or `<pic:pic>` found in XML (verified via structure check).
- All diagrams use `wps:wsp` and `wpg:wgp` structure.
- PNGs rendered at 200 DPI.

## Contrast Check (Manual)
All text colors (22304C) against pastel backgrounds meet the >4.5:1 contrast requirement for accessibility standards, as the backgrounds are light (e.g., E3ECFF, D5F5EC).

## Final Checks
- All diagrams have passed `validate()` and `report_text_fit()`.
- No structural overlaps or edge collisions reported.
- `uml_drawml._text()` kini ikut menskalakan ukuran font bersama koordinat kotak saat
  membuat versi A4, sehingga label tidak meluap/terpotong. Label diagram dan sumbu
  grafik juga diperbesar (grafik 6,5&#8211;9,5 pt; diagram A4 5&#8211;8 pt efektif).
