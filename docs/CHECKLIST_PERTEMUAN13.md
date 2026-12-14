# Checklist Lembar Kerja Praktikum Pertemuan 13

**Proyek:** Sistem Informasi Presensi dan Pengelolaan Nilai Mahasiswa – Kelompok 4

Checklist ini mengikuti enam langkah dan bukti yang tercantum pada lembar kerja praktikum dosen.

| No. | Langkah pada lembar kerja | File/perintah yang disiapkan | Bukti yang harus diambil kelompok |
|---:|---|---|---|
| 1 | Skema dan data awal dibuat dari ERD | `docs/ERD_kelompok4.png`, `database/01_schema_dan_data.sql` | Screenshot daftar tujuh tabel dan isi tabel contoh di phpMyAdmin/MySQL Workbench |
| 2 | User MySQL khusus aplikasi dibuat | `database/02_user_aplikasi.sql` | Screenshot perintah `CREATE USER`, `GRANT`, dan hasil `SHOW GRANTS` (sembunyikan password) |
| 3 | Koneksi memakai `.env` | `.env.example`, `app/db.py`, `.gitignore` | Screenshot `.env` lokal tanpa menampilkan password dan bukti aplikasi tersambung; jangan kirim `.env` ke Git |
| 4 | Endpoint GET dan POST berjalan | `app/main.py`, `postman/PjBL_Kelompok4.postman_collection.json` | Screenshot request GET berhasil dan POST berhasil di Postman |
| 5 | Satu proses transaksi berjalan | Endpoint presensi batch dan `database/03_uji_transaksi_presensi.sql` | Screenshot transaksi berhasil, transaksi gagal, HTTP 409, dan query yang membuktikan data pertama ikut rollback |
| 6 | Kode tersimpan di Git | Repository proyek | Tautan repository GitHub dan riwayat commit |

## Urutan praktik yang disarankan

1. Jalankan `database/01_schema_dan_data.sql` menggunakan akun administrator MySQL.
2. Ganti password placeholder dan jalankan `database/02_user_aplikasi.sql` menggunakan akun administrator.
3. Salin `.env.example` menjadi `.env`; isi password user aplikasi.
4. Instal requirements dan jalankan `uvicorn app.main:app --reload` dari folder root repository.
5. Buka `http://127.0.0.1:8000/docs` untuk memastikan dokumentasi API muncul.
6. Impor collection Postman dan jalankan request sesuai urutan.
7. Ambil screenshot bukti pada setiap langkah; jangan membuat screenshot seolah-olah pengujian sudah dilakukan jika belum dijalankan.
8. Commit dan push kode ke repository Git.

## Catatan keselamatan

- Jangan memakai akun `root` dari aplikasi.
- Jangan menaruh password di source code, README, screenshot, atau Git.
- Jangan commit file `.env`.
- Gunakan data dummy sampai dosen/kelompok menetapkan prosedur penggunaan data asli.
