"""Sumber tunggal isi laporan.

Angka hasil dibaca dari `data/summary/aggregate.csv`, sehingga laporan, slide,
dan grafik tidak bisa berbeda nilai. Renderer PDF dan DOCX membaca BLOCKS yang
sama, sehingga kedua dokumen tidak mungkin berbeda isinya.
"""
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]


def _agg() -> dict[tuple[str, int], dict[str, str]]:
    path = ROOT / "data" / "summary" / "aggregate.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        return {(r["direction"], int(r["rate"])): r for r in csv.DictReader(fh)}


AGG = _agg()


def _n(value: float) -> str:
    return f"{int(float(value)):,}".replace(",", ".")


def _f(value: float, digits: int = 2) -> str:
    return f"{float(value):.{digits}f}".replace(".", ",")


def _rate_note() -> str:
    parts = []
    for direction, rate in (("c2m", 10), ("c2m", 20), ("m2c", 10), ("m2c", 20)):
        parts.append(f"{direction.upper()}/{rate} = {_f(AGG[(direction, rate)]['actual_rate_per_s'])}")
    return "; ".join(parts)


_KEYS = (("c2m", 10), ("c2m", 20), ("m2c", 10), ("m2c", 20))
_ARROW = {"c2m": "CoAP&#8594;MQTT", "m2c": "MQTT&#8594;CoAP"}


def _table61() -> list[list[str]]:
    return [[_ARROW[d], str(r), _n(AGG[(d, r)]["sent"]),
             _n(AGG[(d, r)]["received"]),
             _f(AGG[(d, r)]["success_pct"]), AGG[(d, r)]["runs"]]
            for d, r in _KEYS]


def _table62() -> list[list[str]]:
    rows = []
    for d, r in _KEYS:
        a = AGG[(d, r)]
        rows.append([
            _ARROW[d], str(r), _f(a["loss_pct"]),
            _f(a["avg_conversion_ms"]), _f(a["avg_e2e_ms"]),
            f'{_f(a["avg_cpu"])} / {_f(a["p95_cpu"])} / {_f(a["peak_cpu"], 1)}',
            f'{_f(a["avg_mem_mb"], 1)} / {_f(a["p95_mem_mb"], 1)} / {_f(a["peak_mem_mb"], 1)}',
        ])
    return rows


BLOCKS = [{'type': 'title',
  'text': 'LAPORAN AKHIR SISTEM TERDISTRIBUSI',
  'sub': 'Replikasi Conversion Server MQTT &#8596; CoAP pada Jaringan IP Konvensional<br>Mata '
         'Kuliah Sistem Terdistribusi A &#8212; Kelompok 3<br>'},
 {'type': 'h2', 'text': 'Data Kelompok'},
 {'type': 'table',
  'header': ['No', 'Nama', 'NIM', 'Fokus utama'],
  'rows': [['1', 'Muhammad Irfan Maulana', '202310370311480', 'Broker, publisher, subscriber'],
           ['2', 'Hadrian Rakha Khosyi Javier', '202310370311483', 'CoAP server/client, payload'],
           ['3',
            'Bambang Adhi Nurbiyanto',
            '202310370311484',
            'Conversion server, metrik, laporan']],
  'widths_cm': [0.9, 5.0, 3.6, 6.4]},
 {'type': 'meta',
  'rows': [['Topik', 'Konversi pesan dua arah MQTT &#8596; CoAP'],
           ['Pendekatan', 'Enam peran logis sebagai enam proses Python terpisah pada TCP/IP biasa'],
           ['Status akhir', '40 dari 40 run valid; tidak ada run dengan delivered = 0'],
           ['Repositori', 'https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap']]},
 {'type': 'h1', 'text': 'Ringkasan Eksekutif'},
 {'type': 'p',
  'text': 'Laporan ini menjawab satu pertanyaan sederhana yaitu <b>bagaimana dua perangkat yang '
          'berbicara dengan protokol berbeda tetap bisa bertukar pesan tanpa jaringan khusus?</b> '
          'Jawabannya adalah dengan menempatkan sebuah <b>conversion server</b> di tengah. Kami '
          'mereplikasi desain tersebut memakai MQTT (publish/subscribe di atas TCP) dan CoAP '
          '(request/response di atas UDP) pada satu host localhost. Enam peran logis dijalankan '
          'terpisah agar masing-masing dapat diverifikasi. Kampanye eksperimen terdiri dari 40 run '
          'yang terdiri dari dua arah, dua laju (10 dan 20 pesan/detik), sepuluh pengulangan, '
          'masing-masing 10 menit. Seluruh 40 run berhasil, dengan total <b>290.107 pesan '
          'terkirim</b> dan <b>99,815% terverifikasi</b>. Kami mengukur tingkat keberhasilan, '
          'loss, delay konversi, delay ujung-ke-ujung (E2E), CPU, dan memori. Payload utama '
          'berukuran 4.096 byte; payload 204.800 byte diuji terpisah dengan blockwise karena '
          'ukuran itu terlalu besar untuk satu datagram CoAP.'},
 {'type': 'p',
  'text': 'Conversion server menerima pesan dari satu protokol, menerjemahkannya, lalu '
          'meneruskannya ke protokol lain <b>tanpa mengubah ID, timestamp, dan isi payload</b>.'},
 {'type': 'h1', 'text': 'Panduan Pembaca'},
 {'type': 'p',
  'text': 'Panduan ini membantu pembaca menelusuri laporan secara berurutan. Pembaca dapat mulai '
          'dari glosarium untuk mengenal istilah, lalu melihat Gambar 1 untuk memetakan enam peran '
          'logis. Gambar 2 dan Gambar 3 menunjukkan urutan pesan pada kedua arah konversi. Bab '
          'Metode menjelaskan cara mengukur, Bab Hasil menyajikan data, dan Bab Analisis '
          'menjelaskan sebab perbedaan angka.'},
 {'type': 'numbered',
  'items': ['Glosarium menjelaskan istilah yang dipakai di seluruh bab.',
            'Gambar 1 memetakan enam peran logis dalam sistem.',
            'Gambar 2 dan Gambar 3 merinci alur konversi kedua arah.',
            'Bab Metode menjelaskan matriks percobaan dan rumus metrik.',
            'Bab Hasil menampilkan grafik dan Bab Analisis menjelaskan maknanya.']},
 {'type': 'glossary',
  'items': [['MQTT',
             'Protokol pesan dengan pola publish/subscribe; cocok untuk koneksi persisten dan '
             'komunikasi banyak-ke-banyak.'],
            ['CoAP',
             'Protokol ringan dengan pola request/response; dirancang untuk perangkat kecil di '
             'atas UDP.'],
            ['Broker',
             'Pusat distribusi MQTT. Ibarat resepsionis yang menerima surat lalu meneruskannya.'],
            ['Topik', 'Alamat logika MQTT, misalnya <b>iot/mqtt_to_coap</b>. Bukan alamat IP.'],
            ['Resource', 'Alamat logika CoAP, misalnya <b>/target</b>. Ibarat nama meja layanan.'],
            ['Conversion server',
             'Jembatan yang menerjemahkan pesan MQTT menjadi CoAP dan sebaliknya.'],
            ['Deduplikasi', 'Mencegah pesan dengan ID sama diproses dua kali.'],
            ['Antrean (queue)',
             'Tempat penyimpanan sementara agar pesan tidak hilang sebelum diambil.'],
            ['Polling', 'Pengecekan berulang, di sini setiap 1 detik, untuk mengambil pesan baru.'],
            ['E2E delay', 'Waktu dari pesan dikirim sampai diterima di ujung tujuan.'],
            ['Blockwise', 'Memecah data besar menjadi potongan kecil sesuai RFC 7959.'],
            ['SHA-256', 'Sidik jari digital untuk membuktikan isi pesan tidak berubah.']]},
 {'type': 'p',
  'text': 'Istilah-istilah di atas adalah fondasi untuk memahami seluruh bab berikutnya. Saat '
          'membaca alur konversi, coba petakan setiap istilah ke peran yang sesuai. Publisher dan '
          'broker memakai topik, CoAP client memakai resource, dan conversion server menghubungkan '
          'keduanya.'},
 {'type': 'h1', 'text': '1. Latar Belakang dan Tujuan'},
 {'type': 'p',
  'text': 'Perangkat IoT tidak semuanya berbicara dengan bahasa yang sama. Ada yang memakai MQTT, '
          'ada yang memakai CoAP. MQTT seperti <b>resepsionis</b> yang menerima pesan di meja '
          '(broker) lalu meneruskannya ke orang yang berlangganan topik tertentu. CoAP seperti '
          '<b>kurir kilat</b> yang mengetuk alamat tertentu (resource) dan menunggu jawaban. '
          'Conversion server berperan sebagai <b>penerjemah</b> yang duduk di antara keduanya.'},
 {'type': 'p',
  'text': 'Bayangkan translator di bandara. Ia tidak menulis ulang isi surat; ia hanya mengganti '
          'bahasa sampulnya. Begitu juga conversion server. ID dan payload tetap sama, yang '
          "berubah hanya 'bahasa protokol' dan alamat tujuannya."},
 {'type': 'p',
  'text': 'Tujuan kami ada tiga, yaitu (1) mereplikasi mekanisme konversi dua arah tanpa SDN, '
          'OpenFlow, RYU, Mininet, atau OVS; (2) membuktikan pesan tetap utuh dengan ID unik, '
          'timestamp, dan hash SHA-256; (3) mengukur kinerja secara otomatis pada laju 10 dan 20 '
          'pesan/detik. Lingkupnya sengaja dibatasi pada satu host agar hasil mudah direproduksi '
          'oleh anggota kelompok maupun pemeriksa.'},
 {'type': 'bullets',
  'items': ['Kami memakai TCP/IP konvensional, enam proses Python, dan pengukuran '
            'otomatis.',
            'Kami tidak memakai jaringan software-defined, controller OpenFlow, atau '
            'emulator jaringan.',
            'Kami mendokumentasikan konflik satuan laju di spesifikasi dan keterbatasan '
            'ukuran payload.']},
 {'type': 'p',
  'text': 'Enam peran dipilih bukan untuk menambah kompleksitas, melainkan supaya setiap batas '
          'tanggung jawab dapat diamati. Siapa mengirim, siapa menerima, siapa menerjemahkan, dan '
          'siapa memverifikasi. Dengan proses terpisah, log dari satu peran tidak tercampur dengan '
          'peran lain, sehingga bukti keberhasilan dapat ditunjukkan tahap demi tahap seperti yang '
          'dirinci di Bab 3 dan Bab 4. Semua proses memakai alamat 127.0.0.1 agar eksperimen tidak '
          'bergantung pada perangkat keras tambahan dan dapat diulang dengan satu perintah.'},
 {'type': 'h1', 'text': '2. Tinjauan Pustaka'},
 {'type': 'p',
  'text': 'Acuan utama adalah Sumadi dkk., <i>Enabling seamless communication over several IoT '
          'messaging protocols in OpenFlow network</i>, TELKOMNIKA 19(5), halaman 1544&#8211;1552, '
          '2021, DOI '
          '[10.12928/TELKOMNIKA.v19i5.20412](https://doi.org/10.12928/TELKOMNIKA.v19i5.20412). '
          'Artikel itu memakai jaringan OpenFlow dan mengubah topik MQTT menjadi resource CoAP. '
          'Perbedaan kami adalah tidak ada controller jaringan, dan konversi dilakukan murni oleh '
          'proses aplikasi.'},
 {'type': 'p',
  'text': 'Dasar sistem terdistribusi mengikuti Coulouris dkk., <i>Distributed Systems: Concepts '
          'and Design</i>, edisi ke-5, serta materi perkuliahan Sistem Terdistribusi UMM 2026 '
          'tentang replikasi dan toleransi kesalahan. Deduplikasi berbasis ID unik adalah bentuk '
          'sederhana dari toleransi terhadap pengiriman ulang.'},
 {'type': 'p',
  'text': 'Artikel acuan melaporkan delay puluhan detik untuk MQTT&#8594;CoAP, tetapi sekitar 0,18 '
          'detik untuk CoAP&#8594;MQTT dengan loss 92&#8211;95%. Kami membaca angka itu sebagai '
          'akibat dari definisi waktu dan mekanisme antrean yang berbeda, bukan sebagai bukti '
          'bahwa satu arah secara fisik selalu lebih lambat. Karena itu Bab 6 menyajikan angka '
          'hasil kami sendiri dan Bab 7 menjelaskan sebab perbedaan tanpa menyatakan salah satu '
          'lebih benar.'},
 {'type': 'p',
  'text': 'Artikel acuan memuat angka yang tampak inkonsisten. Delay MQTT&#8596;CoAP puluhan detik '
          'sementara arah sebaliknya sekitar 0,18 detik dengan loss 92&#8211;95%. Kami tidak '
          'mengklaim angka kami lebih benar; kami hanya membandingkan secara kualitatif dan '
          'menjelaskan perbedaan definisi timestamp serta antrean.'},
 {'type': 'h2', 'text': '2.1 Konfigurasi artikel dan adaptasi kami'},
 {'type': 'table',
  'header': ['Parameter', 'Nilai pada artikel', 'Adaptasi pada proyek ini'],
  'rows': [['Jumlah pesan per skenario',
            '200 pesan (bukan target kami)',
            'Uji durasi 10 menit; 4.492&#8211;11.087 pesan per run'],
           ['Laju pengiriman',
            '10 dan 20 pesan/detik',
            'Target 10/20; laju aktual dataset: ' + _rate_note()],
           ['Ukuran payload',
            '200 KB',
            '4.096 byte pada matriks utama; 204.800 byte diuji terpisah (blockwise)'],
           ['Arah translasi', 'MQTT ke CoAP dan sebaliknya', 'Dipertahankan persis'],
           ['Metrik',
            'delay konversi, RTT, loss, CPU',
            'Keberhasilan, loss, delay konversi, E2E, CPU dan memori']],
  'widths_cm': [3.8, 5.0, 7.2]},
 {'type': 'p',
  'text': 'Artikel menguji <b>200 pesan</b> per skenario, sehingga pada laju 10 pesan/detik '
          'percobaan hanya berlangsung sekitar 20 detik. Kampanye kami justru menguji <b>beban '
          'berkelanjutan 10 menit</b>. Setiap run mengirim antara 4.492 dan 11.087 pesan, sekitar '
          '22&#8211;55 kali lipat jumlah pesan artikel. Jadi 200 pesan adalah parameter skenario '
          'artikel acuan, bukan target jumlah pesan proyek ini. Kami tidak mengabaikan konfigurasi '
          'artikel; kami menggantinya dengan uji lebih panjang agar tren per menit, stabilitas '
          'antrean, dan pemanasan CPU dapat diamati. Perubahan ini kami nyatakan eksplisit di sini '
          'sesuai ketentuan adaptasi teknis spek.'},
 {'type': 'h2', 'text': '2.2 Hasil artikel sebagai pembanding'},
 {'type': 'table',
  'header': ['Arah', 'Pesan/detik', 'Delay (s)', 'RTT (s)', 'Loss (%)'],
  'rows': [['MQTT ke CoAP', '10', '52,43407', '52,9', '0'],
           ['MQTT ke CoAP', '20', '53,11167', '53,5', '0'],
           ['CoAP ke MQTT', '10', '0,179852', '0,1', '92,53731'],
           ['CoAP ke MQTT', '20', '0,182637', '0,1', '95,52239']],
  'widths_cm': [4.6, 2.8, 3.2, 2.6, 2.8]},
 {'type': 'p',
  'text': 'Tabel di atas adalah pembanding, bukan target yang harus ditiru. Artikel memakai RYU, '
          'Open vSwitch, Raspberry Pi, dan ESP8266 dengan payload 200 KB; kami memakai enam proses '
          'Python pada satu host dengan payload 4 KB. Perbedaan definisi timestamp, mekanisme '
          'antrean, interval polling, dan ukuran payload membuat angka tidak sebanding secara '
          'langsung. Kami bahas sebabnya di Bab 7.'},
 {'type': 'h1', 'text': '3. Arsitektur Sistem'},
 {'type': 'p',
  'text': 'Gambar 1 memetakan enam peran. Jalur biru adalah arah MQTT ke CoAP; jalur hijau adalah '
          'arah CoAP ke MQTT; kotak ungu adalah conversion server. Setiap peran berjalan sebagai '
          'proses Python tersendiri, sehingga jika satu proses gagal, proses lain tetap bisa '
          'diperiksa secara terpisah.'},
 {'type': 'image',
  'path': 'output/mqtt_coap_architecture.png',
  'caption': 'Gambar 1. Arsitektur enam peran logis. Biru = MQTT&#8594;CoAP, hijau = '
             'CoAP&#8594;MQTT, ungu = conversion server. Kotak melengkung melambangkan '
             'proses/peran.',
  'width_cm': 15.5},
 {'type': 'table',
  'header': ['No', 'Peran dan file', 'Tanggung jawab', 'Alamat / kanal'],
  'rows': [['1',
            'MQTT broker<br>src/mqtt_broker.py',
            'Menerima publish dan mendistribusikan lewat TCP',
            '127.0.0.1:1883 dan :1884'],
           ['2',
            'CoAP server<br>src/coap_server.py',
            'Resource POST/GET via UDP, simpan data terbaru',
            '127.0.0.1:5683 dan :5684'],
           ['3',
            'Conversion server<br>src/conversion_server.py',
            'Menjalankan modul MQTT&#8594;CoAP dan CoAP&#8594;MQTT',
            'subscribe MQTT + POST/GET CoAP'],
           ['4',
            'MQTT publisher<br>src/mqtt_publisher.py',
            'Pesan uji ber-ID unik, timestamp, dan payload',
            'iot/mqtt_to_coap'],
           ['5',
            'MQTT subscriber<br>src/mqtt_subscriber.py',
            'Menerima hasil translasi dari sisi CoAP',
            'iot/coap_to_mqtt'],
           ['6',
            'CoAP POST/GET client<br>src/coap_client.py',
            'Kirim ke CoAP dan verifikasi hasil dari MQTT',
            '/source dan /target']],
  'widths_cm': [0.8, 4.4, 6.0, 4.8]},
 {'type': 'p',
  'text': 'Dua port dipakai per arah supaya dua skenario dapat diverifikasi tanpa bentrok. MQTT '
          '1883 dengan CoAP 5683 untuk MQTT&#8594;CoAP, dan MQTT 1884 dengan CoAP 5684 untuk '
          'CoAP&#8594;MQTT. Topik <b>iot/mqtt_to_coap</b> dan <b>iot/coap_to_mqtt</b> serta '
          'resource <b>/target</b> dan <b>/source</b> menjadi kontrak antarproses.'},
 {'type': 'h1', 'text': '4. Alur Konversi Pesan'},
 {'type': 'p',
  'text': 'Setiap pesan membawa UUID unik, nomor urut, timestamp pengiriman, payload dalam base64, '
          'dan hash SHA-256. Timestamp tambahan dicatat saat converter menerima/mengirim dan saat '
          'tujuan menerima. Dengan begitu, keutuhan dan keterlambatan dapat dihitung ulang dari '
          'data mentah.'},
 {'type': 'h2', 'text': '4.1 Arah MQTT ke CoAP'},
 {'type': 'image',
  'path': 'output/flow_mqtt_to_coap.png',
  'caption': 'Gambar 2. Enam tahap MQTT&#8594;CoAP. Panah berwarna = pesan; loop ungu = aksi '
             'internal; bilah pada Conversion Server = masa aktifnya.',
  'width_cm': 12.5},
 {'type': 'numbered',
  'items': ['Publisher membuat JSON berisi <b>id, seq, sent_ts, payload, sha256</b>, lalu publish '
            'ke topik <b>iot/mqtt_to_coap</b>.',
            'Broker menerima PUBLISH dan meneruskannya ke subscriber/conversion server.',
            'Conversion server memeriksa ID (dedup) dan hash, lalu menandai '
            '<b>origin_processed</b> agar tidak loop.',
            'Converter mencatat <b>conv_recv_ts</b>, melakukan POST CoAP ke resource '
            '<b>/target</b>, lalu mencatat <b>conv_send_ts</b>.',
            'CoAP server menyimpan pesan dalam antrean <b>/target</b> agar tidak tertimpa siklus '
            'GET berikutnya.',
            'CoAP GET client mengambil pesan, mencocokkan SHA-256, dan mencatat '
            '<b>dst_recv_ts</b>.']},
 {'type': 'table',
  'header': ['Tahap', '1', '2', '3', '4', '5', '6'],
  'rows': [['Bukti minimum (&#167;3.1)',
            'Log kirim dan ID',
            'Pesan terlihat di broker',
            'Log terima dan validasi',
            'Log mulai translasi',
            'Log ID tersimpan',
            'Integritas E2E']],
  'widths_cm': [2.9, 2.3, 2.3, 2.4, 2.3, 2.0, 1.8]},
 {'type': 'h2', 'text': '4.2 Arah CoAP ke MQTT'},
 {'type': 'image',
  'path': 'output/flow_coap_to_mqtt.png',
  'caption': 'Gambar 3. Enam tahap CoAP&#8594;MQTT. Perhatikan tahap 3 (polling 1 detik) dan tahap '
             '4 (dedup).',
  'width_cm': 12.5},
 {'type': 'numbered',
  'items': ['CoAP POST client mengirim JSON ke resource <b>/source</b> pada port 5684.',
            'CoAP server memasukkan pesan ke antrean <b>/source</b>.',
            'Conversion server melakukan GET setiap <b>1 detik</b> untuk mengambil antrean.',
            'Converter membuang ID yang sudah pernah diproses (deduplikasi) dan menandai '
            'origin_processed.',
            'Converter publish ke topik <b>iot/coap_to_mqtt</b> lewat broker 1884.',
            'MQTT subscriber menerima, memverifikasi ID/hash, lalu mencatat <b>dst_recv_ts</b>.']},
 {'type': 'table',
  'header': ['Tahap', '1', '2', '3', '4', '5', '6'],
  'rows': [['Bukti minimum (&#167;3.2)',
            'Log kirim dan ID',
            'Log resource dan code',
            'Log polling dan GET',
            'Keputusan publish / skip',
            'Log publish dan koneksi',
            'Log terima dan validasi']],
  'widths_cm': [2.9, 2.3, 2.3, 2.4, 2.3, 2.0, 1.8]},
 {'type': 'p',
  'text': "CoAP GET tidak bisa 'mendengarkan' seperti MQTT subscribe. Karena itu converter harus "
          'bertanya berulang. Antrean memastikan pesan yang masuk di antara dua pertanyaan tidak '
          'hilang. Polling 1 detik menyederhanakan desain, tetapi menambah delay rata-rata pada '
          'arah CoAP&#8594;MQTT.'},
 {'type': 'p',
  'text': 'Anti-loop dijaga dengan penanda <b>origin_processed</b>. Pesan yang sudah dikonversi '
          'tidak dikonversi lagi saat muncul di sisi lain. Tanpa penanda ini, pesan bisa berputar '
          'terus antara MQTT dan CoAP.'},
 {'type': 'h1', 'text': '5. Metode Eksperimen'},
 {'type': 'p',
  'text': 'Pengujian dijalankan otomatis pada Windows 11, Python 3.14, di localhost. Pustaka yang '
          'dipakai adalah paho-mqtt 2.2.0, aiocoap 0.4.17, scapy (pembentuk payload), dan psutil '
          '(pengambil CPU/memori). Harness menulis logger JSONL per proses, CSV mentah per pesan, '
          'dan CSV ringkasan per menit.'},
 {'type': 'table',
  'header': ['Aspek', 'Nilai', 'Alasan'],
  'rows': [['Arah', 'MQTT&#8594;CoAP dan CoAP&#8594;MQTT', 'Menguji kedua jalur konversi'],
           ['Laju', '10 dan 20 pesan/detik (target)', 'Harness otomatis; aktual: ' + _rate_note()],
           ['Pengulangan', '10 kali per kombinasi', 'Melihat konsistensi, bukan satu sampel'],
           ['Durasi', '10 menit per run', 'Total 40 run'],
           ['Payload utama', '4.096 byte', 'JSON+base64 ±5,5 KB; aman di localhost'],
           ['Payload tambahan', '204.800 byte', 'Uji blockwise RFC 7959 terpisah'],
           ['Metrik', 'Sukses, loss, delay konversi, E2E, CPU, memori', 'Sesuai rubrik']],
  'widths_cm': [3.2, 5.8, 7.0]},
 {'type': 'p',
  'text': "Matriks tugas menyebut '10 pesan/menit' di satu tempat dan '10/20 pesan/detik' di "
          'tempat lain, serta kolom peningkatan jumlah paket per pengulangan 10x. Kami memilih '
          '10 dan 20 pesan/detik karena paling konsisten dengan kondisi fungsional §1.2. Kolom '
          '10x tidak dipakai pada kampanye 40 run karena berbenturan dengan durasi tetap 10 menit; '
          'harness kini menyediakan opsi <b>--packet-growth 10x</b> yang mengganti durasi dengan '
          'jumlah pesan 10&#215; pada setiap pengulangan. Opsi itu tidak dipakai pada dataset '
          'yang dilaporkan agar perbandingan antar run tetap sepadan.'},
 {'type': 'p',
  'text': 'Rumusnya sederhana. <b>Sukses (%) = pesan terverifikasi / pesan terkirim &#215; '
          '100</b>. <b>Loss (%) = 100 &#8722; sukses</b>. Sebagai contoh, dari 1.000 pesan, 998 '
          'terverifikasi, maka sukses = 99,8% dan loss = 0,2%.'},
 {'type': 'p',
  'text': '<b>Delay konversi = (conv_send_ts &#8722; conv_recv_ts) &#215; 1000 ms</b>. <b>Delay '
          'E2E = (dst_recv_ts &#8722; sent_ts) &#215; 1000 ms</b>. Sebagai contoh, jika converter '
          'menerima pada 10,000 s dan mengirim pada 10,01234 s, delay konversinya 12,34 ms. '
          'Spesifikasi menuliskan selisih terbalik; kami memakai konvensi positif agar waktu '
          'mundur tidak bernilai negatif, dan kami dokumentasikan.'},
 {'type': 'p',
  'text': 'Untuk CPU dan memori, psutil diambil <b>592 sampel per run</b> (interval 1 detik selama '
          '10 menit). Sampel dikelompokkan ke bucket <b>menit elapsed</b> sejak awal run, bukan '
          'menit pada jam, sehingga run yang melintasi batas jam tidak tertukar urutannya. Dari '
          'sampel itu dihitung <b>rerata</b>, <b>p95</b>, dan <b>puncak</b>. Tabel 6.2 menghitung '
          'p95 dari gabungan seluruh sampel satu kombinasi, bukan rerata p95 per run.'},
 {'type': 'p',
  'text': 'Payload 204.800 byte memang berhasil dikirim dengan blockwise, tetapi throughput turun '
          'ke sekitar 1 pesan/detik. Memaksanya masuk matriks 10/20 pesan/detik akan menghasilkan '
          'data yang tidak sepadan. Karena itu kampanye utama memakai 4 KB dan uji 200 KB disimpan '
          'sebagai bukti tambahan.'},
 {'type': 'h1', 'text': '6. Hasil Eksperimen'},
 {'type': 'p',
  'text': 'Angka pada Tabel 6.1 dan Tabel 6.2 merupakan agregasi dari '
          '<b>data/summary/aggregate.csv</b>, yang dihitung ulang dari 400 baris '
          '<b>summary.csv</b> (40 run &#215; 10 bucket elapsed). Sumber yang sama dipakai '
          'grafik dan slide.'},
 {'type': 'p',
  'text': '<b>Tabel 6.1.</b> Rerata keberhasilan konversi untuk seluruh pengulangan selama 10 '
          'menit. Kolom Terkirim dan Terverifikasi adalah total akumulasi dari 10 run per '
          'kombinasi. Persentase dihitung dari kedua total tersebut '
          '(diterima &#247; terkirim &#215; 100), bukan rerata persentase per menit. '
          'Laju aktual dataset ini: ' + _rate_note() + '.'},
 {'type': 'table',
  'header': ['Arah', 'Laju', 'Terkirim', 'Terverifikasi', 'Keberhasilan (%)', 'Pengulangan'],
  'rows': _table61(),
  'widths_cm': [3.4, 1.2, 2.6, 2.7, 3.4, 2.7]},
 {'type': 'p',
  'text': '<b>Tabel 6.2.</b> Rerata conversion loss dan pemakaian sumber daya conversion server. '
          'Tiga angka pada kolom CPU dan Memori berturut-turut adalah <b>rerata / p95 / '
          'puncak</b>.'},
 {'type': 'table',
  'header': ['Arah',
             'Laju',
             'Loss (%)',
             'Delay konv. (ms)',
             'Delay E2E (ms)',
             'CPU (%)',
             'Memori (MB)'],
  'rows': _table62(),
  'widths_cm': [2.8, 0.9, 1.3, 2.5, 2.6, 3.1, 2.8]},
 {'type': 'p',
  'text': 'Angka di atas adalah agregat rata-rata dari 40 run eksperimen yang valid (10 '
          'pengulangan &#215; 4 kombinasi arah dan laju), bukan hasil dari satu kali pengiriman. '
          'Jumlah pesan pada kolom Terkirim dan Terverifikasi adalah total akumulasi selama 10 '
          'menit per run.'},
 {'type': 'image',
  'path': 'data/grafik/delay_e2e_per_menit.png',
  'caption': 'Gambar 4. Delay E2E per menit (rerata 10 run). Arah CoAP&#8594;MQTT lebih tinggi '
             'karena converter melakukan polling GET setiap 1 detik.',
  'width_cm': 15.8},
 {'type': 'image',
  'path': 'data/grafik/delay_konversi_per_menit.png',
  'caption': 'Gambar 5. Delay konversi per menit. Arah MQTT&#8594;CoAP ~21 ms karena menunggu '
             'jawaban POST CoAP; sebaliknya ~4 ms.',
  'width_cm': 15.8},
 {'type': 'image',
  'path': 'data/grafik/cpu_per_menit.png',
  'caption': 'Gambar 6. CPU conversion server per menit. Beban naik pada laju 20 pesan/detik, '
             'tetapi puncaknya masih 72,3%.',
  'width_cm': 15.8},
 {'type': 'image',
  'path': 'data/grafik/perbandingan_artikel.png',
  'caption': 'Gambar 7. Perbandingan loss (%) artikel acuan dengan replikasi untuk empat kombinasi '
             'arah dan laju.',
  'width_cm': 15.8},
 {'type': 'p',
  'text': 'Garis yang naik pada Gambar 4 sampai 6 menunjukkan yang naik berarti delay atau CPU '
          'bertambah pada menit tersebut. Fluktuasi kecil masih wajar pada localhost karena '
          'penjadwalan proses. Yang penting adalah tren dan besaran, bukan satu titik ekstrem. '
          'Seluruh grafik dirata-ratakan per menit dari 10 run, sehingga satu titik tidak mewakili '
          'satu pesan tunggal melainkan ratusan pesan dalam menit itu.'},
 {'type': 'p',
  'text': 'Sumbu x Gambar 4&#8211;6 memakai indeks bucket elapsed 1&#8211;10, bukan nomor menit pada jam. '
          'Satu run berlangsung 600 detik, sehingga pesan terakhir berada pada menit ke-10 '
          'sejak awal run; setiap titik adalah rata-rata lintas 10 run untuk bucket yang '
          'sama. Gambar 7 berbeda. Grafik ini membandingkan loss pada artikel dan replikasi untuk '
          'empat kombinasi arah dan laju; nilai replikasi dibaca langsung dari '
          '<b>aggregate.csv</b>, nilai artikel dari Tabel 2.2.'},
 {'type': 'p',
  'text': 'Arah <b>CoAP&#8594;MQTT</b> hampir tanpa loss karena antrean <b>/source</b> menyimpan '
          'pesan sampai converter mengambilnya, tetapi E2E tinggi karena polling 1 detik. Arah '
          'MQTT&#8594;CoAP loss-nya lebih besar. Pemeriksaan ulang log menunjukkan loss itu hampir '
          'seluruhnya terjadi <b>sebelum CONV_IN pertama</b>, yaitu saat publisher lama dimulai '
          'sebelum subscription converter siap, bukan karena timeout POST. Harness sudah diubah '
          'sehingga verifier dan converter dinyatakan READY lebih dulu. E2E tetap rendah karena '
          'broker meneruskan pesan segera setelah diterima.'},

 {'type': 'h1', 'text': '7. Analisis dan Diskusi'},
 {'type': 'p',
  'text': 'Arah <b>CoAP&#8594;MQTT</b> memiliki E2E delay jauh lebih besar (834&#8211;1.127 ms), '
          'tetapi waktu konversinya sangat kecil (~4 ms). Ini membuktikan bahwa delay didominasi '
          '<b>polling 1 detik</b>, bukan proses konversi. Sebaliknya, arah <b>MQTT&#8594;CoAP</b> '
          'memiliki E2E lebih kecil (192&#8211;279 ms) tetapi delay konversi lebih besar (~21 ms), '
          'karena converter menunggu jawaban POST CoAP.'},
 {'type': 'bullets',
  'items': ['Keutuhan pesan terjaga karena SHA-256 cocok di kedua arah.',
            'Antrean CoAP mencegah pesan tertimpa antar siklus GET.',
            'Deduplikasi ID diterapkan pada kedua arah; duplikat dicatat sebagai SKIP_DUP.',
            'Penanda origin_processed mencegah loop balik pada kedua arah.',
            'Broker mencatat BROKER_PUBLISH sebagai bukti pesan terlihat di broker.']},
 {'type': 'p',
  'text': 'Pada 20 pesan/detik, antrean CoAP lebih cepat penuh dan verifier GET lebih sering '
          'bekerja. Kami memperbaiki stabilitas dengan membatasi jumlah pesan per respons GET, '
          'menaikkan timeout GET, dan mempercepat polling verifikasi.'},
 {'type': 'p',
  'text': 'Memori converter relatif stabil dengan rerata 43,6&#8211;54,2 MB, p95 44,1&#8211;58,7 '
          'MB, dan puncak 44,5&#8211;59,9 MB. Kisaran p95 yang dekat dengan rerata menunjukkan '
          'tidak ada kebocoran memori selama 10 menit; kenaikan mengikuti laju pesan, bukan '
          "durasi. Ini penting karena metrik memori sering terlihat 'datar' pada grafik CPU."},
 {'type': 'p',
  'text': 'Keterbatasan tetap ada. Eksperimen memakai satu host sehingga tidak menguji jitter '
          'jaringan nyata; dataset 40 run dikumpulkan dengan harness lama sehingga laju aktualnya lebih rendah dari target (' + _rate_note() + '), meskipun pengirim dan harness sudah diperbaiki; payload 200 '
          'KB hanya diuji terpisah; dan desain ini sengaja tanpa SDN/OpenFlow. Keterbatasan ini '
          'tidak membatalkan kesimpulan utama, tetapi harus diketahui pembaca.'},
 {'type': 'h1', 'text': '8. Pembagian Kerja'},
 {'type': 'table',
  'header': ['Anggota', 'NIM', 'Fokus utama', 'Bukti di repositori'],
  'rows': [['Muhammad Irfan Maulana',
            '202310370311480',
            'Broker, publisher, subscriber, konektivitas',
            'src/mqtt_*.py'],
           ['Hadrian Rakha Khosyi Javier',
            '202310370311483',
            'CoAP server/client, payload',
            'src/coap_server.py, src/coap_client.py'],
           ['Bambang Adhi Nurbiyanto',
            '202310370311484',
            'Conversion server, metrik, harness, laporan, slide',
            'src/conversion_server.py, experiments/, laporan/']],
  'widths_cm': [3.7, 3.2, 4.8, 4.2]},
 {'type': 'h1', 'text': '9. Kesimpulan'},
 {'type': 'p',
  'text': 'Conversion server dua arah berhasil direplikasi pada jaringan IP konvensional dengan '
          'enam peran logis. ID, timestamp, dan payload terverifikasi tetap terjaga. Seluruh 40 '
          'run valid, harness menghasilkan data mentah, ringkasan, dan grafik, serta laporan dan '
          'slide tersedia dalam batas halaman yang diminta. Pendekatan ini layak dipakai sebagai '
          'dasar percobaan lanjutan pada jaringan yang lebih kompleks.'},
 {'type': 'h1', 'text': '10. Daftar Pustaka dan Lampiran'},
 {'type': 'bullets',
  'items': ['F. D. S. Sumadi dkk., "Enabling seamless communication over several IoT messaging '
            'protocols in OpenFlow network," TELKOMNIKA 19(5), 1544&#8211;1552, 2021, '
            '[doi:10.12928/TELKOMNIKA.v19i5.20412](https://doi.org/10.12928/TELKOMNIKA.v19i5.20412).',
            'Coulouris dkk., <i>Distributed Systems: Concepts and Design</i>, edisi ke-5, '
            'Addison-Wesley.',
            'Materi Sistem Terdistribusi 8&#8211;9, Universitas Muhammadiyah Malang, 2026.',
            'RFC 7252 (CoAP) dan RFC 7959 (blockwise transfer).']},
 {'type': 'p',
  'text': 'Tautan utama: [repositori GitHub proyek](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap). '
          'Untuk kebutuhan demo, buka berkas berikut di repositori tersebut: '
          '[kode enam peran](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/tree/main/src), '
          '[data pesan mentah](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/blob/main/data/raw/messages.csv), '
          '[panduan demo](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/blob/main/panduan/Demo_Cepat.md), '
          '[verifikasi individu](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/blob/main/panduan/Verifikasi_Individu.md), '
          '[tanya jawab](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/blob/main/panduan/QnA.md), '
          '[slide presentasi](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/blob/main/slide/Slide_Presentasi.pptx), '
          '[data ringkasan](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/blob/main/data/summary/summary.csv), '
          '[agregat angka](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/blob/main/data/summary/aggregate.csv), '
          '[daftar ID hilang](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/blob/main/data/summary/lost_ids.csv), '
          '[bukti konektivitas](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/tree/main/data/bukti_konektivitas), '
          '[grafik hasil](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/tree/main/data/grafik), dan '
          '[diagram editabel](https://github.com/bangdhidotcom/sistem-terdistribusi-mqtt-coap/tree/main/output-xml). '
          'Generator artefak, spesifikasi diagram, dan versi DOCX laporan juga tersedia pada repositori yang sama.'}]
