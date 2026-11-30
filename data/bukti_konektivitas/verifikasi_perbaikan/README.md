# Verifikasi perbaikan (uji jaringan nyata)

Dihasilkan oleh `python -m unittest tests.test_network_integration -v` dengan
`INTEGRATION_LOG_DIR` pointing ke folder ini. Semua proses berjalan pada port
ephemeral dengan `LOG_DIR` terpisah dari kampanye 40 run.

## Hasil

| Pemeriksaan | Hasil |
| :--- | :--- |
| `BROKER_PUBLISH` | 4 event (2 PUBLISH m2c + 1 PUBLISH c2m dari converter + 1 relay c2m) |
| `CONV_IN` | 2 (satu per arah) |
| `SKIP_DUP` | 2 (satu per arah, untuk ID yang dikirim dua kali) |
| `CONV_OUT` | 2 |
| `ERROR` | 0 |
| `POST_OK` ke `/target` (m2c) | 1 untuk ID duplikat |
| `POST_OK` ke `/source` (c2m) | 2 (dua POST memang masuk antrean CoAP) |
| `DELIVER` m2c (`verified:true`) | 1 |
| `DELIVER` c2m (`verified:true`) | 1 |

Artinya: duplikat MQTT **tidak lagi** diteruskan dua kali ke CoAP server,
duplikat CoAP **tidak lagi** dipublish dua kali ke MQTT, dan broker benar-benar
mencatat setiap pesan yang lewat (`BROKER_PUBLISH`), bukan hanya `BROKER_READY`.

## File

- `mqtt_broker.jsonl` — `BROKER_READY` dan `BROKER_PUBLISH` dengan `id` asli.
- `mqtt_publisher` tidak dipakai; test memakai klien paho langsung agar dua
  PUBLISH dengan ID identik dapat dipaksa. Publisher produksi tetap memakai
  penjadwalan deadline absolut.
- `coap_server.jsonl`, `coap_client.jsonl`, `mqtt_subscriber.jsonl`,
  `conversion_server.jsonl`, `cpu.csv`, dan `processes.log`.
