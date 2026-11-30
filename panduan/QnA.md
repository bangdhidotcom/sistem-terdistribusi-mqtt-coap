# QnA — Pertanyaan yang Mungkin Muncul Saat Presentasi

## Umum
**Q: Mengapa tidak memakai SDN/OpenFlow/RYU/Mininet seperti artikel?**
A: Spesifikasi tugas secara eksplisit melarangnya dan meminta jaringan IP konvensional. Enam peran logis tetap dipertahankan, tetapi dijalankan sebagai proses Python terpisah pada localhost.

**Q: Apakah ini benar-benar MQTT dan CoAP?**
A: Ya. MQTT memakai packet CONNECT/SUBSCRIBE/PUBLISH 3.1.1 pada broker mandiri; klien memakai paho-mqtt. CoAP memakai aiocoap dengan POST/GET serta blockwise sesuai RFC 7959.

## Desain
**Q: Bagaimana ID dan payload dijamin sama setelah konversi?**
A: Setiap pesan membawa `id` UUID, `seq`, `sent_ts`, payload base64, dan `payload_sha256`. Penerima menghitung ulang SHA-256 dan membandingkannya; hanya pesan valid yang dicatat sebagai `DELIVER`.

**Q: Bagaimana mencegah loop konversi balik?**
A: Conversion server menandai `meta.origin_processed=true` sebelum meneruskan pesan. Pesan dengan penanda ini dilewati (`SKIP_LOOP`). Dedup berbasis `id` juga mencegah pemrosesan ulang (`SKIP_DUP`).

**Q: Mengapa CoAP server menyimpan antrean, bukan satu pesan terakhir?**
A: Polling conversion server setiap 1 detik akan menimpa pesan jika hanya menyimpan satu pesan terakhir. Antrean memastikan semua pesan yang terkirim dapat diambil.

## Eksperimen
**Q: Mengapa payload kampanye 4 KB, bukan 200 KB?**
A: 200 KB diuji berhasil dengan blockwise, tetapi throughput turun ke sekitar 1 pesan/detik. Spesifikasi mengizinkan ukuran aman dengan penjelasan, sehingga kampanye laju 10/20 memakai 4 KB. Hasil 200 KB tetap disimpan sebagai uji tambahan.

**Q: Apakah laju 20 msg/s benar-benar tercapai?**
A: Target dan konfigurasi harness adalah 10/20 msg/s. Dataset 40 run yang dilaporkan dikumpulkan dengan harness lama yang belum menjamin ready-order dan masih menunggu response sebelum sleep; laju aktualnya 7,77–18,48 msg/s. Pengirim sekarang memakai deadline absolut dan CoAP POST ber-pipeline, sehingga laju aktual diukur ulang dan dicantumkan di `data/summary/aggregate.csv`. Bukti verifikasi ada di `data/bukti_konektivitas/verifikasi_perbaikan/`.

**Q: Kolom `payload_sha256` di `messages.csv` kok kosong?**
A: Sekarang sudah diisi. Event runtime menyertakan `payload_sha256`, dan untuk log lama `summarize.py` mengambil hash dari file payload yang sama (`data/payload_4096.bin`), sehingga 290.107 dari 290.107 baris memiliki nilai. Verifikasi integritas tetap terjadi saat runtime: `src/mqtt_subscriber.py` dan `src/coap_client.py` menghitung ulang SHA-256 dan menulis `verified:true` ke log. Daftar ID yang tidak terverifikasi ada di `data/summary/lost_ids.csv`.

**Q: Bagaimana delay konversi dihitung?**
A: `(conv_send_ts − conv_recv_ts) × 1000` ms. Spesifikasi menuliskan selisih terbalik; laporan mencatat penyesuaian ini agar bernilai positif.

**Q: Bagaimana persentase sukses/loss di Tabel 6.1 dihitung?**
A: Sesuai definisi tugas, `sukses = total diterima / total terkirim × 100` dan `loss = 100 − sukses`, dihitung dari akumulasi 10 run per kombinasi. Nilainya: C2M/10 = 100,00/0,00; C2M/20 = 99,99/0,01; M2C/10 = 99,71/0,29; M2C/20 = 99,67/0,33. Angka overall 99,815% = 289.571/290.107.

**Q: Mengapa angka artikel acuan berbeda jauh?**
A: Artikel memakai OpenFlow dan definisi timestamp yang tampak tidak konsisten (delay puluhan detik pada satu arah, namun loss tinggi pada arah lain). Replikasi ini tidak meniru angka tersebut, melainkan membandingkan secara kualitatif.

## Luaran
**Q: Di mana diagram editabelnya?**
A: `output-xml/*.xml` berisi `<w:drawing>` dengan `wps:wsp`/`wpg:wgp` native Word (tanpa `r:embed`). `output/*.png` adalah render 200 dpi dari display list yang sama. DOCX laporan utama kini menyisipkan tujuh shape editabel tersebut (0 gambar raster, 0 media); PDF tetap memakai preview PNG karena sifatnya fixed-layout. Kumpulan diagram editabel mandiri tersedia di `laporan/Diagram_Editabel_Word.docx`. Audit kesamaan teks PDF–DOCX mengecualikan label di dalam shape agar tidak terhitung dua kali.

**Q: Bagaimana jika live demo kurang dari 5 menit?**
A: Ikuti `panduan/Demo_Cepat.md` yang sudah dipublikasikan di repo: enam terminal dan perintahnya dijelaskan langkah demi langkah, lengkap dengan port 1884/5684 dan ekspektasi baris log. Jika demo gagal, buka `data/raw/messages.csv`, `data/summary/aggregate.csv`, dan `data/bukti_konektivitas/` sebagai cadangan.

**Q: File apa yang diunggah ke LMS?**
A: Satu laporan PDF saja. Bagian 10 (Daftar Pustaka dan Lampiran) mencantumkan satu tautan repo GitHub sebagai tautan utama, lalu mengarahkan ke kode enam peran, data pesan mentah, `aggregate.csv`, panduan demo, verifikasi individu, QnA, slide, bukti konektivitas, grafik, diagram editabel, dan generator artefak. Semua tautan berwarna biru; DOCX memuat hyperlink yang sama agar isinya identik dengan PDF.
