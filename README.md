# INHARA CAMP

Aplikasi administrasi penyewaan perlengkapan camping berbasis Streamlit dan SQLite.
Fitur yang tersedia: ringkasan, data alat dan unit, kategori, identitas penyewa,
penyewaan, transaksi, pengembalian, login multi-peran dengan riwayat aktivitas, serta
manajemen pengguna dan audit untuk Kepala serta Dasbor Owner baca-saja.

## Menjalankan di Windows

1. Pasang Python 3.10 atau lebih baru.
2. Jalankan `run.bat`. Skrip membuat virtual environment dan memasang dependensi
   saat pertama kali dijalankan.
3. Buka alamat yang ditampilkan di terminal (biasanya `http://localhost:8501`).

Menjalankan manual:

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Pengujian otomatis:

```powershell
.venv\Scripts\python.exe -m unittest -v
```

Di macOS/Linux, gunakan `.venv/bin/python -m unittest -v`.

Database `inhara_camp.db` dibuat otomatis di folder proyek. Lokasi database dapat
diubah dengan variabel lingkungan `INHARA_DB_PATH`.

## Login dan pengguna

- Saat pertama dijalankan belum ada akun. Akun pertama yang didaftarkan melalui
  tab **Daftar** otomatis menjadi **Kepala**.
- Setelah itu, pendaftaran publik ditutup. Kepala membuat akun **Petugas** atau
  **Owner** melalui halaman **Pengguna & audit**.
- Password disimpan sebagai hash **PBKDF2-HMAC-SHA256** (600.000 iterasi, salt
  acak per akun). Password asli tidak pernah disimpan.
- Setelah 5 kali gagal login untuk username yang sama dalam 15 menit, percobaan
  berikutnya ditolak sementara.
- Setiap aktivitas masuk, keluar, dan login gagal dicatat di tabel
  `login_history` (username, waktu, alasan, alamat IP, dan perangkat).

### Peran dan akses menu

| Menu / tindakan       | Kepala | Petugas | Owner |
| --------------------- | :----: | :-----: | :---: |
| Ringkasan             |   Ya   |   Ya    |   -   |
| Inventaris/barang masuk | Ya   |   Ya    |   -   |
| Ubah alat/kategori/penyewa | Ya |   -     |   -   |
| Transaksi/pembayaran/pengembalian | Ya | Ya | - |
| Laporan operasional   |   Ya   |   Ya    |   -   |
| Batalkan transaksi    |   Ya   |   -     |   -   |
| Pengguna & audit      |   Ya   |   -     |   -   |
| Riwayat login         | Semua akun | Akun sendiri | - |
| Dasbor Owner/CSV      |   -    |   -     |  Ya   |
| Ganti sandi sendiri   |   Ya   |   Ya    |  Ya   |

- **Kepala** mengelola data master dan akun, meninjau audit, serta menjalankan
  seluruh proses operasional. Sistem mempertahankan setidaknya satu Kepala aktif.
- **Petugas** menangani barang masuk, transaksi, pembayaran, pengembalian, dan
  laporan, tetapi tidak mengubah data master atau mengelola akun.
- **Owner** hanya membaca Dasbor Owner dan mengunduh rekap CSV; akses operasional
  diperiksa di backend, bukan hanya dengan menyembunyikan menu.
- Kepala melihat riwayat login semua akun; Petugas hanya melihat riwayat akunnya
  melalui halaman Laporan.

## Dokumentasi

| Dokumen | Isi |
| --- | --- |
| [docs/01_erd_dan_kamus_data.md](docs/01_erd_dan_kamus_data.md) | ERD dan kamus data |
| [docs/02_rancangan_akses_dan_dasbor.md](docs/02_rancangan_akses_dan_dasbor.md) | Matriks akses dan rancangan Dasbor Owner |
| [docs/03_hasil_pengujian.md](docs/03_hasil_pengujian.md) | Skenario black-box dan hasil pengujian otomatis |
| [docs/04_panduan_pengguna.md](docs/04_panduan_pengguna.md) | Panduan penggunaan dan bukti visual per role |

Tangkapan layar dan diagram ERD tersedia di `docs/screenshot/` dan `docs/`.

## Jalankan dengan Docker

Pasang Docker Desktop, lalu dari folder proyek jalankan:

```powershell
docker compose up --build
```

Buka `http://localhost:8501`. Database disimpan dalam volume Docker
`inhara_data` agar tetap ada setelah container dimulai ulang. Hentikan dengan
`Ctrl+C`; gunakan `docker compose down` untuk menurunkan container tanpa
menghapus datanya.

## Publikasikan ke internet

Aplikasi dapat dipublikasikan sebagai aplikasi Streamlit dengan memilih `app.py`
sebagai entry point dan memasang dependensi dari `requirements.txt`. Untuk
penggunaan operasional, pastikan penyimpanan SQLite persisten dan aksesnya
dibatasi. Karena login memakai session per browser, gunakan HTTPS agar password
tidak terkirim dalam teks biasa.

## Catatan

- Stok dan tarif sewa contoh adalah data simulasi, bukan data faktual perusahaan.
- Database lama dimigrasikan saat aplikasi dijalankan: `admin` menjadi `kepala`,
  sedangkan `kasir`/`staf` menjadi `petugas`. Jika belum ada Kepala, akun paling
  awal dipromosikan agar manajemen sistem tetap dapat diakses.
- Untuk mengulang data awal, tutup aplikasi lalu hapus file `inhara_camp.db` dan
  jalankan kembali aplikasi.
- Database lokal diabaikan Git; gunakan data simulasi dan jangan commit database
  berisi data penyewa atau transaksi nyata.
