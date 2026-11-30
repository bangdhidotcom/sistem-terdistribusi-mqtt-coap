# Sistem Terdistribusi — Konversi MQTT ↔ CoAP

Tugas project kelompok, Fakultas Teknik Informatika, Universitas Muhammadiyah Malang.
Semester Ganjil 2026/2027 — Kelas Sistem Terdistribusi A.

## Topik

Replikasi gagasan utama artikel Sumadi dkk. (TELKOMNIKA 19(5), 2021,
DOI 10.12928/TELKOMNIKA.v19i5.20412) berupa **conversion server dua arah
MQTT ↔ CoAP** pada jaringan IP konvensional. Tidak memakai SDN, OpenFlow,
RYU, Mininet, maupun Open vSwitch.

## Anggota kelompok

- Muhammad Irfan Maulana — 202310370311480
- Hadrian Rakha Khosyi Javier — 202310370311483
- Bambang Adhi Nurbiyanto — 202310370311484

## Isi repository

- `src/` — enam peran logis: publisher, broker, subscriber, conversion server,
  CoAP server, dan CoAP client. Port/topik/default kampanye dibaca dari
  `config/config.json`; environment variable tetap dipakai untuk override saat
  menjalankan beberapa eksperimen secara paralel.
- `config/` — konfigurasi pusat (`config.json`) dan contoh konfigurasi broker
  eksternal (`amqtt.yaml`).
- `experiments/` — generator payload, runner matriks, peringkas hasil,
  plotting, dan utilitas rerun.
- `tests/` — unit test skema/broker/dedup **dan** `test_network_integration.py`
  yang menyalakan proses nyata, mengirim ID duplikat pada kedua arah, serta
  memeriksa `SKIP_DUP`, `POST_OK`, `DELIVER`, dan `BROKER_PUBLISH`.
- `data/raw/messages.csv` — 290.107 baris data per pesan, termasuk
  `payload_sha256`. `data/summary/lost_ids.csv` berisi daftar ID
  yang tidak terverifikasi beserta tahap kehilangannya.
- `data/summary/summary.csv` dan `aggregate.csv` — ringkasan per bucket menit
  elapsed dan agregat satu sumber angka untuk laporan, slide, dan grafik.
- `data/bukti_konektivitas/` — contoh log JSONL per arah, hasil uji blockwise,
  dan hasil verifikasi perbaikan (dedup, ready-order, broker publish).
  Log kampanye mentah seluruh 40 run (~276 MB) sengaja tidak diunggah;
  `messages.csv` cukup untuk menghitung ulang seluruh metrik.
- `data/grafik/` — grafik hasil eksperimen.
- `laporan/Laporan_Akhir_Sistem_Terdistribusi.pdf` dan `.docx`, serta
  `laporan/Diagram_Editabel_Word.docx`.
- `output-xml/` dan `output/` — sumber diagram/grafik editabel dan preview PNG.
  Jalur publisher → broker → converter → subscriber kini tampil eksplisit.
- `slide/Slide_Presentasi.pptx` — 12 slide presentasi.
- `panduan/` — demo cepat, verifikasi individu, QnA, dan panduan pengumpulan.
- `laporan/*.py`, `slide/build_slides.py`, `diagram_specs/`, dan `vendor/jump2/`
  — generator artefak ikut dipublikasikan agar seluruh angka dapat di-rebuild.

## Hasil ringkas

Seluruh 40 run campaign valid: 290.107 pesan terkirim dengan 289.571 pesan
terverifikasi (99,815%). Rincian per arah dan laju ada di
`data/summary/aggregate.csv`. Dataset 40 run dikumpulkan dengan harness lama,
sehingga laju aktualnya lebih rendah dari target 10/20 pesan/detik; penjelasan
dan laju terukur dicantumkan di laporan dan slide. Harness sudah diperbaiki
(ready-order + penjadwalan deadline) dan hasil verifikasinya ada di
`data/bukti_konektivitas/verifikasi_perbaikan/`.

## Menjalankan ulang pengujian

```powershell
python experiments/payload_gen.py --size 4096 --out data/payload_4096.bin
python -m unittest discover -s tests
python experiments/run_matrix.py --duration 15 --reps 1 --rate 10 --direction both --payload-size 4096
python experiments/summarize.py
python diagram_specs/build_diagrams.py
python diagram_specs/spec_flow.py
python laporan/chart_shapes.py
python laporan/build_laporan.py
python slide/build_slides.py
```

Kampanye penuh 40 run (dua arah × dua laju × sepuluh pengulangan × sepuluh
menit) sudah selesai dan tidak perlu diulang. Opsi `--packet-growth 10x`
tersedia bila ingin menjalankan tafsir alternatif kolom "10×" pada §4.1 tugas;
opsi ini tidak dipakai pada dataset yang dilaporkan.

## Tautan

https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap
