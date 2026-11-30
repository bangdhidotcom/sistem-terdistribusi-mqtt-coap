# Panduan Demo Cepat — Dua Arah

Panduan ini dipakai saat presentasi di kelas. Tujuannya: menunjukkan bahwa pesan
bisa bolak-balik antara MQTT dan CoAP. Baca dari atas ke bawah, lalu jalankan
perintah satu per satu. **Semua perintah dijalankan dari folder proyek** (folder
yang ada file `README.md`-nya).

## Apa yang akan kita tunjukkan?

Ada dua kejadian:

1. **MQTT → CoAP**: pesan dikirim dari MQTT, diterjemahkan, lalu sampai ke CoAP.
2. **CoAP → MQTT**: pesan dikirim dari CoAP, diterjemahkan, lalu sampai ke MQTT.

Kita memakai **port 1884** untuk MQTT dan **port 5684** untuk CoAP. Ini sengaja
berbeda dari port bawaan (1883/5683) supaya tidak bentrok kalau ada program lain
yang masih berjalan. **Jangan ganti port di tengah demo.**

## Sebelum mulai — cek dulu (1 menit)

- [ ] Terminal sudah berada di folder proyek. Cek: di jalur folder harus ada nama
      `sistem-terdistribusi-mqtt-coap`.
- [ ] Python tersedia. Cek dengan: `python --version`
- [ ] Paket pendukung sudah terpasang. Cukup sekali saja:
      `pip install -r requirements.txt`
- [ ] Siapkan **6 jendela PowerShell** dan beri nama di kepala: Terminal 1 sampai 6.
- [ ] Jangan menjalankan kampanye 40 run. Hasilnya sudah selesai dan tersimpan.

## Langkah 0 — Buat file isi pesan (payload)

Payload itu sekadar "isi pesan" yang dikirim. Kita pakai ukuran 4 KB, sama seperti
percobaan utama, supaya hasilnya sebanding.

**Jalankan di Terminal 6:**

```powershell
python experiments\payload_gen.py --size 4096 --out data\payload_4096.bin
```

**Yang harus muncul:** tulisan bahwa file berhasil dibuat.

**Cek cepat:**

```powershell
dir data\payload_4096.bin
```

Harus ada file `payload_4096.bin` berukuran sekitar 4 KB. Biarkan Terminal 6
tetap terbuka — nanti dipakai untuk mengirim pesan.

## Langkah 1 — Nyalakan tiga program utama

Buka Terminal 1, 2, dan 3. **Satu terminal untuk satu perintah.**
Jangan tutup ketiga jendela ini selama demo.

**Terminal 1 — broker MQTT** (tempat pesan MQTT masuk):

```powershell
python src\mqtt_broker.py --port 1884
```

Tunggu sampai muncul `BROKER_READY`.

**Terminal 2 — CoAP server** (tempat pesan CoAP masuk):

```powershell
python src\coap_server.py --port 5684
```

Tunggu sampai muncul `COAP_READY`.

**Terminal 3 — conversion server** (penerjemah dua arah):

```powershell
python src\conversion_server.py --mqtt-port 1884 --coap-port 5684
```

Tunggu sampai muncul **dua** tulisan `CONV_READY` (satu untuk sisi MQTT, satu
untuk sisi CoAP). Kalau belum muncul, jangan lanjut.

## Langkah 2 — Pasang penerima (verifier)

Penerima ini bertugas mengecek pesan yang sampai. Pasang **sebelum** mengirim
pesan, kalau tidak pesannya akan terlewat.

**Terminal 4 — menerima hasil di sisi MQTT:**

```powershell
python src\mqtt_subscriber.py --port 1884 --duration 60
```

**Terminal 5 — menerima hasil di sisi CoAP:**

```powershell
python src\coap_client.py --mode get --port 5684 --duration 60
```

Angka `60` berarti jendela ini aktif selama 60 detik. Kalau demo lebih lama,
jalankan lagi perintah yang sama.

## Langkah 3 — Demo arah MQTT → CoAP

**Jalankan di Terminal 6:**

```powershell
python src\mqtt_publisher.py --port 1884 --rate 10 --count 20 --payload-file data\payload_4096.bin
```

Artinya: kirim **20 pesan**, kecepatan **10 pesan per detik**, isinya diambil dari
file `payload_4096.bin`.

**Bukti yang harus ditunjukkan (ikutkan urutannya):**

1. `data\raw\mqtt_publisher.jsonl` → ada baris `PUBLISH`.
2. `data\raw\conversion_server.jsonl` → ada `CONV_IN`, lalu `CONV_OUT`.
3. `data\raw\coap_server.jsonl` → ada `POST_OK` dan `GET_OK`.
4. `data\raw\coap_client.jsonl` → ada `DELIVER` dengan `verified:true`.

`verified:true` artinya pesan yang sampai cocok dengan pesan yang dikirim.

## Langkah 4 — Demo arah CoAP → MQTT

Masih di **Terminal 6**, jalankan:

```powershell
python src\coap_client.py --mode post --port 5684 --rate 10 --count 20 --payload-file data\payload_4096.bin
```

Artinya: kirim **20 pesan** dari sisi CoAP dengan kecepatan **10 pesan per detik**.

**Bukti yang harus ditunjukkan:**

1. `data\raw\coap_client.jsonl` → ada baris `POST`.
2. `data\raw\conversion_server.jsonl` → ada `CONV_IN`, lalu `CONV_OUT`.
3. `data\raw\mqtt_subscriber.jsonl` → ada `DELIVER` dengan `verified:true`.

Tunjukkan juga bahwa **ID pesan dan isi payload sama** di kedua ujung.

## Langkah 5 — Matikan semua program

Jalankan di terminal mana pun:

```powershell
powershell -File scripts\stop_all.ps1
```

Kalau mau memastikan semua proses sudah mati:

```powershell
Get-Process python
```

Harus tidak ada proses Python yang tersisa dari demo.

## Kalau demo tidak jalan

| Masalah | Yang dilakukan |
|---|---|
| Ada tulisan "port sudah dipakai" | Jalankan `powershell -File scripts\stop_all.ps1`, lalu ulang dari Langkah 1. |
| Tidak muncul `CONV_IN` | Cek Terminal 3 masih terbuka dan tulisan `CONV_READY` sudah ada. |
| Tidak muncul `DELIVER` | Cek Terminal 4 dan 5 sudah dipasang **sebelum** pesan dikirim. Jalankan lagi perintahnya, lalu kirim ulang pesannya. |
| Ada baris `ERROR` di log | Baca baris tersebut, lalu tunjukkan data cadangan: `data\raw\messages.csv` dan `data\summary\summary.csv`. |
| Bingung urutannya | Ulang dari Langkah 1. **Jangan** menjalankan kampanye 40 run. |
| Ingin cek kesehatan proses | `python scripts\healthcheck.py` |

## Pembagian narasi saat presentasi

| Menit | Pembicara | Yang dijelaskan dengan bahasa sederhana |
|---|---|---|
| 0–2 | Irfan | Kenapa perlu penerjemah: MQTT memakai TCP dan sistem publish/subscribe, CoAP memakai UDP dan request/response. Kita hubungkan keduanya di IP biasa, tanpa SDN. |
| 2–5 | Hadrian | Enam peran: publisher, broker, subscriber, conversion server, CoAP server, CoAP client. Jelaskan port 1884/5684 dan alur pesan dua arah. |
| 5–10 | Bambang + Irfan | Praktik Langkah 0–4. Tunjukkan log satu per satu sampai muncul `verified:true`. |
| 10–13 | Hadrian + Bambang | Hasil 40 run: 290.107 pesan, 99,815% terverifikasi. Bandingkan dengan artikel, lalu sebutkan keterbatasan: kolom `payload_sha256` di CSV kosong, jadi bukti integritas ditunjukkan dari baris log `verified:true`. |
| 5–7 menit terakhir | Semua | Tanya jawab dan verifikasi individu. Buka `panduan\Verifikasi_Individu.md` kalau dosen meminta bukti per orang. |

## Checklist sebelum mulai presentasi

- [ ] Terminal 1–3 menyala dan tulisan `*_READY` sudah muncul.
- [ ] Terminal 4–5 siap menerima (jalankan lebih awal).
- [ ] File `data\payload_4096.bin` sudah ada.
- [ ] `data\raw\messages.csv` dan `data\summary\summary.csv` siap dibuka sebagai cadangan.
- [ ] Slide presentasi dibuka di layar.
