# Hasil Pengujian

## Skenario black-box

Jalankan skenario manual dengan database simulasi dan akun untuk tiap role.
Kolom hasil aktual dan status harus diperbarui setelah setiap pengujian
dijalankan; screenshot halaman saja bukan bukti bahwa seluruh operasinya lulus.

| No. | Role | Kondisi awal dan langkah | Hasil yang diharapkan | Hasil aktual | Status / bukti |
|---:|---|---|---|---|---|
| 1 | Kepala/Petugas/Owner | Login dengan kredensial valid | Berhasil masuk dan hanya menu role yang diizinkan tampil | Belum diuji ulang setelah revisi role | Pending |
| 2 | Kepala/Petugas/Owner | Login dengan password salah | Login ditolak dan sesi tidak dibuat | Belum diuji ulang setelah revisi role | Pending |
| 3 | Petugas | Buka Ringkasan, Inventaris, Transaksi, dan Laporan | Fitur operasional tampil; data master tidak dapat diubah | Belum diuji ulang setelah revisi role | Pending |
| 4 | Petugas | Catat barang masuk dengan jumlah valid | Stok dan unit bertambah; nota penerimaan tersimpan | Belum diuji ulang melalui UI | Pending |
| 5 | Petugas | Coba mengubah alat/kategori/penyewa atau membatalkan transaksi | Aksi ditolak; data tidak berubah | Belum diuji ulang melalui UI | Pending |
| 6 | Kepala | Tambah/ubah data alat, kategori, dan identitas penyewa | Perubahan tersimpan dan tercatat pada audit trail | Belum diuji ulang melalui UI | Pending |
| 7 | Kepala | Buat akun Petugas/Owner dan nonaktifkan akun uji | Akun dan perubahan status tersimpan; Kepala aktif terakhir tidak dapat dinonaktifkan | Belum diuji ulang melalui UI | Pending |
| 8 | Petugas/Kepala | Buat penyewaan dan catat pembayaran | Transaksi tersimpan; pembayaran terkait dengan transaksi | Belum diuji ulang melalui UI | Pending |
| 9 | Petugas/Kepala | Catat pengembalian, termasuk pengembalian terlambat | Status selesai; unit kembali tersedia dan denda dihitung | Belum diuji ulang melalui UI | Pending |
| 10 | Kepala | Batalkan transaksi mendatang tanpa alasan, lalu dengan alasan | Tanpa alasan ditolak; dengan alasan dibatalkan, unit dilepas, dan jejak pembatalan disimpan | Belum diuji ulang melalui UI | Pending |
| 11 | Kepala/Petugas | Cari/filter laporan dan unduh CSV | Hasil mengikuti filter dan CSV dapat dibuka | Belum diuji ulang melalui UI | Pending |
| 12 | Owner | Ubah periode Dasbor Owner dan unduh rekap | KPI, pembanding, ranking, prioritas, dan CSV sesuai periode; tidak ada akses operasional | Belum diuji ulang melalui UI/live | Pending |

## Uji otomatis

Jalankan pengujian dengan Python 3.10 atau lebih baru setelah memasang paket
aplikasi:

```shell
python -m unittest -v
```

Pada 15 Desember 2026, **7 pengujian otomatis lulus** pada Python 3.12. Tes
mencakup pembatasan role, migrasi role lama, pencatatan barang masuk, pembatalan
transaksi dengan alasan, pembayaran/pengembalian, serta render halaman role
Kepala, Petugas, dan Owner melalui Streamlit AppTest, juga penutupan pendaftaran
publik setelah Kepala pertama dibuat. Tes otomatis menggunakan database sementara
dan tidak membaca atau mengubah database lokal.

## Pengujian yang masih perlu dilakukan

- Jalankan ulang semua skenario black-box pada aplikasi live setelah perubahan
  role dan database di-deploy.
- Verifikasi hasil unduh CSV, audit trail UI, serta penolakan akses melalui UI
  sebagai Petugas dan Owner.
- Simpan bukti screenshot untuk transaksi/pembayaran, pembatalan, audit, dan
  unduhan CSV. Tangkapan layar per role yang ada saat ini hanya membuktikan
  halaman tersebut tampil.
